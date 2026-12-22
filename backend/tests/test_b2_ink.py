# ruff: noqa: F811  (fixtures are imported)
"""Handwriting in lessons (r0027): pupils' worksheet ink saved on the server, KG-3 letter
formation, and the teacher's live slide annotation. Every read is authorised by ownership, a
teacher's look at a child's handwriting is logged, nothing here is marked, and erase removes
the strokes."""

import uuid
from typing import Any

import pytest

import tests.test_learner_profile_service as base
from app.modules.contracts.privacy import entry_for
from app.modules.lessons.ink import LessonInkService
from app.modules.lessons.models import PupilInk
from app.modules.lessons.service import Forbidden, NotFound, Refused
from app.modules.tenancy.scopes import Level
from tests.b2_support import B2, b2  # noqa: F401
from tests.test_b2_lessons import NOW, TODAY, _lesson
from tests.test_learner_profile_service import _set, world  # noqa: F401


def _ink(n: int = 2, erased: list[str] | None = None) -> dict[str, Any]:
    strokes = [{"id": f"s{i}", "tool": "pen", "colour": "ink", "width": 3, "input": "pen",
                "start": i * 100, "pts": [[10 + i, 10, 0.5, 0], [20 + i, 30, 0.5, 40]]}
               for i in range(n)]
    return {"format": "rasikh.ink/v1", "id": "doc", "width": 600, "height": 400, "dir": "rtl",
            "lang": "ar", "background": "lines", "strokes": strokes, "erased": erased or [],
            "createdAt": "2026-09-07T07:00:00Z", "updatedAt": "2026-09-07T07:00:00Z"}


def _plan(b: B2) -> uuid.UUID:
    lid = _lesson(b, "ink-1")
    b.lessons.publish(b.w.teacher, lid, NOW)
    return b.lessons.plan(b.w.teacher, base.CLASS, lid, planned_for=TODAY, client_key="ip-1",
                          now=NOW).id


def test_a_pupils_worksheet_ink_is_saved_replaced_and_seen_by_their_teacher(b2: B2) -> None:
    ink, w = LessonInkService(b2.lessons), b2.w
    plan = _plan(b2)
    me, other = w.pupils[0], w.pupils[1]
    saved = ink.save_worksheet(me, me, base.CLASS, plan, "independent_practice", _ink(2),
                               today=TODAY, now=NOW)
    assert saved["strokes"] == 2
    files_after_first = len(b2.files.files)
    again = ink.save_worksheet(me, me, base.CLASS, plan, "independent_practice",
                               _ink(3, erased=["s0"]), today=TODAY, now=NOW)
    assert again["strokes"] == 2  # three strokes, one rubbed out
    assert len(b2.files.files) == files_after_first  # the old page is not kept
    page = ink.my_worksheet(me, base.CLASS, plan, "independent_practice", TODAY)
    assert len(page["ink"]["strokes"]) == 3
    with pytest.raises(NotFound):  # another pupil cannot read it
        ink.my_worksheet(other, base.CLASS, plan, "independent_practice", TODAY)
    with pytest.raises(NotFound):  # sections must be in the lesson (teacher-only ones are not)
        ink.save_worksheet(me, me, base.CLASS, plan, "nope", _ink(), today=TODAY, now=NOW)
    with pytest.raises(Refused):
        ink.save_worksheet(me, me, base.CLASS, plan, "review", {"format": "x"}, today=TODAY,
                           now=NOW)
    listed = ink.class_worksheets(w.teacher, base.CLASS, plan)
    assert [(r["pupil_id"], r["ref"]) for r in listed] == [(str(me), "independent_practice")]
    seen = ink.pupil_worksheet(w.teacher, base.CLASS, plan, me, "independent_practice")
    assert seen["strokes"] == 2 and "mark" not in seen and "score" not in seen
    assert b2.access_log[-1].what == "b2.pupil_ink" and b2.access_log[-1].pupil_ids == (me,)
    with pytest.raises(Forbidden):
        ink.class_worksheets(b2.colleague, base.CLASS, plan)


def test_letter_formation_is_for_young_classes_and_keeps_the_latest_try(b2: B2) -> None:
    ink, w = LessonInkService(b2.lessons), b2.w
    me = w.pupils[0]
    # The test class is Grade 5; the default stops at Grade 3.
    assert ink.letters_open(me, base.CLASS) is False
    with pytest.raises(NotFound):
        ink.save_letter(me, me, base.CLASS, "ar-02", _ink(), NOW)
    _set(w, "lessons.letter_formation_max_grade", Level.CLASS, base.CLASS, 5)
    assert ink.letters_open(me, base.CLASS) is True
    ink.save_letter(me, me, base.CLASS, "ar-02", _ink(1), NOW)
    out = ink.save_letter(me, me, base.CLASS, "ar-02", _ink(2), NOW)
    assert out["tries"] == 2 and out["strokes"] == 2
    with pytest.raises(NotFound):
        ink.save_letter(me, me, base.CLASS, "ar-29", _ink(), NOW)  # 28 letters
    with pytest.raises(Refused):
        ink.save_letter(me, me, base.CLASS, "en-b", _ink(0), NOW)
    assert [r["ref"] for r in ink.my_letters(me, base.CLASS)] == ["ar-02"]
    assert ink.class_letters(w.teacher, base.CLASS)[0]["tries"] == 2
    ink.pupil_letter(w.teacher, base.CLASS, me, "ar-02")
    assert b2.access_log[-1].what == "b2.pupil_ink"
    with pytest.raises(Forbidden):
        ink.save_letter(uuid.uuid4(), me, base.CLASS, "ar-02", _ink(), NOW)


def test_live_annotation_reaches_pupils_by_sequence(b2: B2) -> None:
    ink, w = LessonInkService(b2.lessons), b2.w
    plan = _plan(b2)
    me = w.pupils[0]
    start = ink.my_live(me, base.CLASS, plan, since=None, today=TODAY)
    assert start["section"] is None and start["ink"] is None
    shown = ink.present(w.teacher, base.CLASS, plan, "worked_example")
    assert ink.present(w.teacher, base.CLASS, plan, "worked_example")["seq"] == shown["seq"]
    marked = ink.annotate(w.teacher, base.CLASS, plan, "worked_example", _ink(1), NOW)
    assert marked["seq"] == shown["seq"] + 1
    seen = ink.my_live(me, base.CLASS, plan, since=shown["seq"], today=TODAY)
    assert seen["changed"] and seen["section"] == "worked_example"
    assert len(seen["ink"]["strokes"]) == 1
    same = ink.my_live(me, base.CLASS, plan, since=marked["seq"], today=TODAY)
    assert same == {"seq": marked["seq"], "changed": False, "section": "worked_example"}
    with pytest.raises(Forbidden):  # pupils never write on the teacher's screen
        ink.annotate(me, base.CLASS, plan, "worked_example", _ink(), NOW)
    ink.present(w.teacher, base.CLASS, plan, None)
    assert ink.my_live(me, base.CLASS, plan, since=None, today=TODAY)["section"] is None
    back = ink.live(w.teacher, base.CLASS, plan, since=None, section="worked_example")
    assert back["ink"] is not None  # the marks are kept with the plan


def test_erase_removes_a_pupils_handwriting(b2: B2) -> None:
    ink, w = LessonInkService(b2.lessons), b2.w
    plan = _plan(b2)
    me = w.pupils[0]
    ink.save_worksheet(me, me, base.CLASS, plan, "independent_practice", _ink(), today=TODAY,
                       now=NOW)
    hook = entry_for("lessons_pupil_ink")
    assert hook is not None and hook.export_fn is not None and hook.erase_fn is not None
    assert hook.export_fn(b2.db, me)[0]["kind"] == "worksheet"
    assert hook.erase_fn(b2.db, me) == 1
    assert b2.db.query(PupilInk).filter_by(pupil_id=me).count() == 0
