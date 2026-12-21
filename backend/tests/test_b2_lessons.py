# ruff: noqa: F811  (fixtures are imported)
"""B2 lessons against the database.

Done when: a teacher writes a lesson on the Rosenshine or a free template, tags it to standards
and competencies, publishes immutable versions and plans them for a class; the template is never
required unless the school asks; colleagues see and copy published lessons only when sharing is
on; pupils see the pupil text and pinned resources of lessons released to their class, never
teacher notes or check questions, and not lessons in a subject they are exempt from; B9 gets the
lesson text and B3 the taught standards.
"""

import json
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest

import tests.test_learner_profile_service as base
from app.modules.lessons.service import Forbidden, NotFound, Refused
from app.modules.library.service import Upload
from app.modules.tenancy.scopes import Level
from tests.b2_support import B2, b2  # noqa: F401
from tests.test_learner_profile_service import _set, world  # noqa: F401

NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)
TODAY = date(2026, 9, 7)


def _ar(text: str) -> dict[str, str]:
    return {"ar": text}


def _full_sections(resource_id: uuid.UUID | None = None) -> list[dict[str, Any]]:
    return [
        {"code": "independent_practice", "pupil_text": _ar("حل التمارين ١-٥"),
         "resource_ids": [str(resource_id)] if resource_id else []},
        {"code": "review", "teacher_notes": _ar("أسئلة سريعة عن الدرس السابق")},
        {"code": "small_steps", "teacher_notes": _ar("خطوة ١ ثم خطوة ٢"), "minutes": 10},
        {"code": "worked_example", "pupil_text": _ar("مثال محلول: ٣/٤ + ١/٤ = ١")},
        {"code": "check_everyone", "teacher_notes": _ar("سبورات صغيرة"),
         "checks": [_ar("ما ناتج ١/٢ + ١/٢؟")]},
    ]


def _lesson(b: B2, key: str = "l-1", subject: str = "arabic",
            sections: list[dict[str, Any]] | None = None,
            tags: bool = True) -> uuid.UUID:
    w = b.w
    row, _ = b.lessons.create(w.teacher, base.SCHOOL, subject=subject, grade=5,
                              title="جمع الكسور", language="ar", client_key=key, now=NOW)
    b.lessons.save_draft(w.teacher, row.id, title="جمع الكسور", language="ar",
                         sections=_full_sections() if sections is None else sections, now=NOW,
                         standard_ids=w.standards[:1] if tags else [],
                         cross_tag_codes=["numeracy"])
    return row.id


def test_write_publish_and_version_a_lesson(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    lid = _lesson(b2)
    _, draft = svc.view(w.teacher, lid)
    assert draft.status == "draft" and draft.template == "rosenshine-v1"
    assert [s["code"] for s in draft.sections] == [  # template order
        "review", "small_steps", "worked_example", "check_everyone", "independent_practice"]
    v1 = svc.publish(w.teacher, lid, NOW)
    assert v1.status == "published" and v1.number == 1
    assert svc.publish(w.teacher, lid, NOW).id == v1.id  # idempotent
    assert ("b2.lesson_version", v1.id) in b2.tags.tags
    with pytest.raises(Refused):  # a published version is never edited
        svc.save_draft(w.teacher, lid, title="x", language="ar", sections=[], now=NOW)
    d2 = svc.start_new_version(w.teacher, lid, NOW)
    assert d2.number == 2 and svc.start_new_version(w.teacher, lid, NOW).id == d2.id
    assert svc.standard_ids(d2.id) == w.standards[:1]  # tags carried over
    svc.save_draft(w.teacher, lid, title="جمع الكسور ٢", language="ar",
                   sections=_full_sections(), now=NOW, standard_ids=w.standards[:2])
    svc.publish(w.teacher, lid, NOW)
    row, v = svc.view(b2.colleague, lid)
    assert v.number == 2 and row.published_version == 2
    assert [x.number for x in svc.versions(w.teacher, lid)] == [1, 2]


def test_the_template_is_offered_never_forced(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    thin = [{"code": "small_steps", "teacher_notes": _ar("فقط هذا")}]
    lid = _lesson(b2, "t-1", sections=thin)
    svc.publish(w.teacher, lid, NOW)  # default: core parts are suggestions
    _set(w, "lessons.core_sections_required", Level.SCHOOL, base.SCHOOL, True)
    lid2 = _lesson(b2, "t-2", sections=thin)
    with pytest.raises(Refused, match="your school asks"):
        svc.publish(w.teacher, lid2, NOW)
    # A free plan is always allowed (LIC-5: schools keep their methods).
    row, _ = svc.create(w.teacher, base.SCHOOL, subject="arabic", grade=5, title="خطتي",
                        language="ar", client_key="t-3", now=NOW, template="free-v1")
    svc.save_draft(w.teacher, row.id, title="خطتي", language="ar",
                   sections=[{"code": "plan", "teacher_notes": _ar("طريقتي")}], now=NOW,
                   standard_ids=w.standards[:1])
    assert svc.publish(w.teacher, row.id, NOW).template == "free-v1"
    with pytest.raises(Refused):  # Rosenshine parts do not belong in a free plan
        svc.save_draft(w.teacher, row.id, title="x", language="ar",
                       sections=[{"code": "review", "teacher_notes": _ar("x")}], now=NOW)


def test_standards_are_required_where_official_standards_exist(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    lid = _lesson(b2, "s-1", tags=False)
    with pytest.raises(Refused, match="Qatar standard"):
        svc.publish(w.teacher, lid, NOW)
    # Qatar history awaits official standards: publish untagged, labelled.
    isl = _lesson(b2, "s-2", subject="qatar_history", tags=False)
    v = svc.publish(w.teacher, isl, NOW)
    row, _ = svc.view(w.teacher, isl)
    assert svc.version_json(row, v)["standards_status"] == "awaiting_official"
    with pytest.raises(Refused):
        svc.save_draft(w.teacher, lid, title="x", language="ar", sections=[], now=NOW,
                       standard_ids=[uuid.uuid4()])


def test_bilingual_lessons_need_both_languages(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    row, _ = svc.create(w.teacher, base.SCHOOL, subject="arabic", grade=5, title="Both",
                        language="both", client_key="bi-1", now=NOW)
    svc.save_draft(w.teacher, row.id, title="Both", language="both", now=NOW,
                   sections=[{"code": "review", "teacher_notes": {"ar": "مراجعة"}}],
                   standard_ids=w.standards[:1])
    with pytest.raises(Refused, match="every language"):
        svc.publish(w.teacher, row.id, NOW)


def test_drafts_are_private_and_sharing_is_a_setting(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    lid = _lesson(b2, "p-1")
    with pytest.raises(NotFound):
        svc.view(b2.colleague, lid)  # a draft is private
    svc.publish(w.teacher, lid, NOW)
    assert svc.view(b2.colleague, lid)[1].number == 1
    with pytest.raises(Forbidden):
        svc.save_draft(b2.colleague, lid, title="x", language="ar", sections=[], now=NOW)
    copy, cv = svc.copy(b2.colleague, lid, client_key="c-1", now=NOW)
    assert copy.owner_id == b2.colleague and cv.status == "draft" and cv.drafted_by == "copy"
    assert svc.copy(b2.colleague, lid, client_key="c-1", now=NOW)[0].id == copy.id
    _set(w, "lessons.share_in_school", Level.SCHOOL, base.SCHOOL, False)
    with pytest.raises(NotFound):
        svc.view(b2.colleague, lid)
    assert svc.view(b2.leader, lid)[1].number == 1  # leaders always see published lessons
    with pytest.raises(NotFound):
        svc.view(w.outsider, lid)  # another school


def test_plans_and_what_pupils_see(b2: B2) -> None:
    svc, lib, w = b2.lessons, b2.library, b2.w
    folder = lib.create_folder(w.teacher, base.SCHOOL, scope="personal", name="Mine",
                               client_key="f-1")
    res = lib.add_resource(w.teacher, folder.id, kind="file", title="ورقة", language="ar",
                           client_key="r-1", now=NOW,
                           file=Upload("w.pdf", "application/pdf", b"%PDF v1"))
    lid = _lesson(b2, "pl-1", sections=_full_sections(res.id))
    with pytest.raises(Refused):  # plan only published lessons
        svc.plan(w.teacher, base.CLASS, lid, planned_for=TODAY, client_key="p-1", now=NOW)
    svc.publish(w.teacher, lid, NOW)
    lib.add_version(w.teacher, res.id, client_key="r-v2", now=NOW,
                    file=Upload("w.pdf", "application/pdf", b"%PDF v2"))
    p = svc.plan(w.teacher, base.CLASS, lid, planned_for=TODAY, client_key="p-1", now=NOW)
    assert svc.plan(w.teacher, base.CLASS, lid, planned_for=TODAY, client_key="p-1",
                    now=NOW).id == p.id
    with pytest.raises(Forbidden):  # not this class's teacher
        svc.plan(b2.colleague, base.CLASS, lid, planned_for=TODAY, client_key="p-2", now=NOW)
    me = w.pupils[0]
    listed = svc.pupil_lessons(me, base.CLASS, TODAY)
    assert [x["id"] for x in listed] == [str(p.id)]
    view = svc.pupil_lesson(me, base.CLASS, p.id, TODAY)
    dumped = json.dumps(view, ensure_ascii=False)
    assert "سبورات" not in dumped and "ما ناتج" not in dumped  # no notes, no checks
    assert "مثال محلول" in dumped
    assert {s["code"] for s in view["sections"]} == {"worked_example", "independent_practice"}
    opened = svc.pupil_open_resource(me, base.CLASS, p.id, res.id, TODAY)
    assert opened["version"] == 1  # pinned at publish, not the later version
    with pytest.raises(NotFound):
        svc.pupil_lesson(w.pupils[1], base.CLASS, uuid.uuid4(), TODAY)
    svc.update_plan(w.teacher, base.CLASS, p.id, now=NOW, released_to_pupils=False)
    assert svc.pupil_lessons(me, base.CLASS, TODAY) == []
    svc.update_plan(w.teacher, base.CLASS, p.id, now=NOW, released_to_pupils=True,
                    status="taught")
    _set(w, "lessons.pupils_see_lessons", Level.CLASS, base.CLASS, False)
    assert svc.pupil_lessons(me, base.CLASS, TODAY) == []


def test_exempt_pupils_do_not_see_that_subjects_lessons(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    lid = _lesson(b2, "ex-1", subject="qatar_history", tags=False)
    svc.publish(w.teacher, lid, NOW)
    svc.plan(w.teacher, base.CLASS, lid, planned_for=TODAY, client_key="ex-p", now=NOW)
    me, other = w.pupils[0], w.pupils[1]
    b2.exemptions.record(w.admin, me, subject="qatar_history", academic_year="2026-2027",
                         client_key="e-1", ministry_reference="MOEHE/2026/123")
    assert svc.pupil_lessons(me, base.CLASS, TODAY) == []
    assert len(svc.pupil_lessons(other, base.CLASS, TODAY)) == 1


def test_lesson_text_for_b9_and_taught_standards_for_b3(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    lid = _lesson(b2, "b9-1")
    svc.publish(w.teacher, lid, NOW)
    assert svc.lesson_text(base.CLASS, lid) is None  # not released yet
    p = svc.plan(w.teacher, base.CLASS, lid, planned_for=TODAY, client_key="b9-p", now=NOW)
    text = svc.lesson_text(base.CLASS, lid)
    assert text is not None and text.version == 1 and text.language == "ar"
    assert [s.section_id for s in text.sections] == ["worked_example", "independent_practice"]
    assert all("سبورات" not in s.body for s in text.sections)
    assert text.standard_ids == w.standards[:1] and text.standard_codes
    taught = svc.taught_standards(base.CLASS, TODAY - timedelta(days=7), TODAY)
    assert [(t.standard_id, t.taught_on, t.plan_id) for t in taught] == [
        (w.standards[0], TODAY, p.id)]
    svc.update_plan(w.teacher, base.CLASS, p.id, now=NOW, status="skipped")
    assert svc.taught_standards(base.CLASS, TODAY, TODAY) == []


def test_starter_builds_an_editable_draft_from_standards(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    body = svc.starter(w.standards[:2], language="ar")
    assert body["drafted_by"] == "starter" and body["template"] == "rosenshine-v1"
    assert body["standard_ids"] == [str(s) for s in w.standards[:2]]
    notes = body["sections"][0]["teacher_notes"]["ar"]
    assert "W9.G05.01.01" in notes and "W9.G05.01.02" in notes
    row, v = svc.create(w.teacher, base.SCHOOL, subject="arabic", grade=5, title="x",
                        language="ar", client_key="st-1", now=NOW, draft=body,
                        drafted_by="starter")
    assert v.drafted_by == "starter" and v.status == "draft" and v.title == body["title"]
    assert svc.standard_ids(v.id) == w.standards[:2]
    with pytest.raises(Refused):
        svc.starter([uuid.uuid4()])


def test_the_studio_picker_lists_a_subjects_standards_for_school_staff(b2: B2) -> None:
    """Item 30: the lesson studio picks standards by subject and grade, with ids to tag."""
    w = b2.w
    rows = b2.lessons.pickable_standards(w.teacher, base.SCHOOL, "arabic", 5)
    assert rows and {r["subject"] for r in rows} == {"arabic"}
    assert {r["grade"] for r in rows} == {5}
    assert all(uuid.UUID(r["id"]) and r["provenance"] for r in rows)
    assert b2.lessons.pickable_standards(w.teacher, base.SCHOOL, "no_such", 5) == []
    with pytest.raises((Forbidden, NotFound)):
        b2.lessons.pickable_standards(w.outsider, base.SCHOOL, "arabic", 5)
