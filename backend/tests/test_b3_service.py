# ruff: noqa: F811  (the `world` fixture is imported from the WS9 tests)
"""B3 assignments, gradebook and retrieval against the database, on the WS9 test world (real WS3
schools, classes, generated pupils, parent links and setting storage; WS4 practice; WS2
placeholder standards), with B0's contract fakes.

Done when: a teacher sets tagged work with a rubric, pupils hand in text and files, feedback with
next steps is released, marks reach the gradebook with an audit trail and teacher evidence, the
pupil sees points only after acting on the next steps, homework respects quiet hours and the
daily cap, groups and the knowledge map come from marks, the weekly retrieval quiz builds itself
and runs as practice, and PDPPL erase removes a pupil's rows and files.
"""

import json
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.assignments.ports import SchoolsB3Directory, SqlB3Standards
from app.modules.assignments.privacy import erase_feedback, erase_submissions
from app.modules.assignments.service import AssignmentsService
from app.modules.contracts import testing as fakes
from app.modules.contracts.ai_access import AiFeature
from app.modules.contracts.evidence import EvidenceSource
from app.modules.contracts.privacy import classification_of, entry_for
from app.modules.gradebook.models import AuditRow, Entry
from app.modules.gradebook.privacy import erase_audit, erase_groups
from app.modules.gradebook.service import GradebookService
from app.modules.learning_loop.service import Forbidden, NotFound, Refused
from app.modules.retrieval.service import RetrievalService
from app.modules.standards.models import CompetencyTag, StandardTag
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level
from tests.test_learner_profile_service import World, _set, world  # noqa: F401

NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)  # Monday 10:00 in Doha
DUE = NOW + timedelta(days=2)  # Wednesday 10:00 in Doha


@dataclass
class B3:
    w: World
    asg: AssignmentsService
    gb: GradebookService
    ret: RetrievalService
    files: fakes.FakeFileStore
    tags: Any
    evidence: list[Any]
    sent: list[fakes.SentNotification]
    seen: list[fakes.LoggedAccess]


@pytest.fixture
def b3(world: World, session: Session) -> Iterator[B3]:  # noqa: F811
    d = SchoolsB3Directory(world.schools)
    st = SqlB3Standards(SqlStandardsService(session))
    gb = GradebookService(session, d, world.loop, st)
    asg = AssignmentsService(session, d, st, world.loop, gb)
    ret = RetrievalService(session, d, st, world.loop, gb, asg)
    with fakes.fake_file_store() as fs, fakes.fake_tag_store() as tags, \
            fakes.fake_evidence_sink() as ev, fakes.fake_notifier() as sent, \
            fakes.fake_access_log() as seen:
        yield B3(world, asg, gb, ret, fs, tags, ev, sent, seen)


def _rubric(b: B3, key: str = "r-1") -> uuid.UUID:
    s1, s2 = b.w.standards[0], b.w.standards[1]
    r = b.asg.create_rubric(b.w.teacher, base.SCHOOL, title="Writing", client_key=key, criteria=[
        {"code": "ideas", "ar": "الأفكار", "en": "Ideas", "standard_id": str(s1),
         "levels": [{"points": 0, "en": "Not yet"}, {"points": 2, "en": "Some"},
                    {"points": 4, "en": "Clear"}]},
        {"code": "spelling", "ar": "الإملاء", "standard_id": str(s2),
         "levels": [{"points": 0, "ar": "لم يتحقق"}, {"points": 2, "ar": "متحقق"}]}])
    b.asg.publish_rubric(b.w.teacher, base.SCHOOL, r.id, NOW)
    return r.id


def _homework(b: B3, key: str = "hw-1", **kw: Any) -> uuid.UUID:
    args: dict[str, Any] = dict(kind="homework", title="Describe your home",
                                instructions="Write five sentences.",
                                standard_ids=b.w.standards[:2], opens_at=NOW, due_at=DUE,
                                estimated_minutes=20, client_key=key,
                                response_types=["text", "file"])
    args.update(kw)
    a = b.asg.create(b.w.teacher, base.CLASS, **args)
    b.asg.publish(b.w.teacher, a.id, NOW)
    return a.id


def _hand_in(b: B3, pupil: uuid.UUID, a: uuid.UUID, at: datetime = NOW) -> None:
    b.asg.save_draft(pupil, a, text="بيتي كبير وجميل.", now=at)
    b.asg.submit(pupil, a, at)


STEPS = [{"text": "Add one sentence about your street."}, {"text": "Check your hamza."}]


def test_rubrics_are_school_owned_and_published_versions_never_change(b3: B3) -> None:
    rid = _rubric(b3)
    r2 = b3.asg.revise_rubric(b3.w.teacher, base.SCHOOL, rid, title="Writing v2",
                              criteria=[{"code": "ideas", "en": "Ideas",
                                         "levels": [{"points": 0, "en": "a"},
                                                    {"points": 3, "en": "b"}]}],
                              client_key="r-2")
    first = next(r for r in b3.asg.rubrics(b3.w.teacher, base.SCHOOL) if r.id == rid)
    assert (r2.version, r2.family_id, r2.status) == (2, first.family_id, "draft")
    assert first.title == "Writing" and first.max_points == 6
    with pytest.raises(Forbidden):
        b3.asg.rubrics(b3.w.outsider, base.SCHOOL)  # another school's admin
    with pytest.raises(Refused):
        b3.asg.create_rubric(b3.w.teacher, base.SCHOOL, title="x", client_key="r-3",
                             criteria=[{"code": "a", "en": "a", "standard_id": str(uuid.uuid4()),
                                        "levels": [{"points": 0, "en": "a"},
                                                   {"points": 1, "en": "b"}]}])


def test_assignments_are_tagged_checked_published_and_notified(b3: B3) -> None:
    w = b3.w
    with pytest.raises(Refused):  # homework due at 21:00 Doha is in quiet hours
        b3.asg.create(w.teacher, base.CLASS, kind="homework", title="t", instructions="i",
                      standard_ids=w.standards[:1], opens_at=NOW,
                      due_at=datetime(2026, 9, 8, 18, 0, tzinfo=UTC), estimated_minutes=10,
                      client_key="q-1")
    with pytest.raises(Refused):  # untagged work
        b3.asg.create(w.teacher, base.CLASS, kind="classwork", title="t", instructions="i",
                      standard_ids=[], opens_at=NOW, due_at=DUE, estimated_minutes=10,
                      client_key="q-2")
    with pytest.raises(Refused):  # supervised homework is a contradiction
        b3.asg.create(w.teacher, base.CLASS, kind="homework", title="t", instructions="i",
                      standard_ids=w.standards[:1], opens_at=NOW, due_at=DUE,
                      estimated_minutes=10, client_key="q-3", supervised=True)
    rid = _rubric(b3)
    with pytest.raises(Refused):  # the rubric marks standard 2, the work is tagged to 1 only
        b3.asg.create(w.teacher, base.CLASS, kind="classwork", title="t", instructions="i",
                      standard_ids=w.standards[:1], opens_at=NOW, due_at=DUE,
                      estimated_minutes=10, client_key="q-4", rubric_id=rid)
    a = b3.asg.create(w.teacher, base.CLASS, kind="homework", title="Describe your home",
                      instructions="Write.", standard_ids=w.standards[:2], opens_at=NOW,
                      due_at=DUE, estimated_minutes=20, client_key="hw-x", rubric_id=rid,
                      task_tags=["pisa_style"])
    assert a.max_points == 6 and a.status == "draft" and a.subject == "arabic"
    assert b3.asg.my_assignments(w.pupils[0], base.CLASS, NOW) == []  # drafts are hidden
    b3.asg.publish(w.teacher, a.id, NOW)
    assert b3.asg.publish(w.teacher, a.id, NOW).assignment.status == "published"  # idempotent
    assert [t.standard_code for t in b3.tags.tags_for("b3.assignment", a.id)] == [
        "W9.G05.01.01", "W9.G05.01.02"]
    assert len({s.recipient for s in b3.sent if s.template_key == "b3.assignment_set"}) == \
        base.PUPILS
    mine = b3.asg.my_assignments(w.pupils[0], base.CLASS, NOW)
    assert [m["id"] for m in mine] == [str(a.id)] and mine[0]["accepting"]
    with pytest.raises(Forbidden):
        b3.asg.class_assignments(w.outsider, base.CLASS)
    task = b3.asg.task_for_pupil(a.id, w.pupils[0], NOW)
    assert task is not None and task.open and not task.supervised and task.hints == ()
    assert b3.asg.task_for_pupil(a.id, uuid.uuid4(), NOW) is None
    assert b3.asg.assignment_class(a.id) == base.CLASS


def test_hand_in_feedback_next_steps_and_marks(b3: B3, session: Session) -> None:
    w = b3.w
    rid = _rubric(b3)
    a = _homework(b3, rubric_id=rid)
    me = w.pupils[0]
    with pytest.raises(Refused):
        b3.asg.submit(me, a, NOW)  # nothing written yet
    _hand_in(b3, me, a)
    assert b3.asg.submit(me, a, NOW).status == "submitted"  # idempotent
    with pytest.raises(Refused):  # one level for every criterion
        b3.asg.give_feedback(w.teacher, a, me, next_steps=STEPS, levels={"ideas": 2}, now=NOW)
    with pytest.raises(Refused):  # feedback needs next steps
        b3.asg.give_feedback(w.teacher, a, me, next_steps=[], levels={"ideas": 2,
                                                                      "spelling": 2}, now=NOW)
    with pytest.raises(Refused):  # pupil 1 has not handed in
        b3.asg.give_feedback(w.teacher, a, w.pupils[1], next_steps=STEPS,
                             levels={"ideas": 2, "spelling": 2}, now=NOW)
    f = b3.asg.give_feedback(w.teacher, a, me, next_steps=STEPS, comment="Good start.",
                             levels={"ideas": 2, "spelling": 2}, now=NOW)
    assert (f.points, f.max_points, f.method_version) == (4, 6, "mark-v1")
    assert b3.asg.my_feedback(me, a) == []  # not released yet
    b3.asg.release(w.teacher, f.id, NOW + timedelta(hours=1))
    # The gradebook has the mark, with an audit row and per-standard points.
    grid = b3.gb.grid(w.teacher, base.CLASS, b3.asg)
    row = next(r for r in grid["rows"] if r["pupil_id"] == str(me))
    assert row["marks"][str(a)]["points"] == 4
    assert row["standards"][str(w.standards[0])]["percent"] == 50
    assert row["standards"][str(w.standards[0])]["below_bar"] is True
    assert "rank" not in json.dumps(grid)
    assert b3.seen and b3.seen[-1].what == "b3.gradebook"
    # Teacher evidence per standard, never practice.
    assert {(e.standard_code, e.score, e.source) for e in b3.evidence} == {
        ("W9.G05.01.01", 0.5, EvidenceSource.TEACHER),
        ("W9.G05.01.02", 1.0, EvidenceSource.TEACHER)}
    assert any(s.template_key == "b3.feedback_ready" for s in b3.sent)
    # Points stay hidden until the pupil has answered every next step.
    seen = b3.asg.my_feedback(me, a)[0]
    assert seen["points"] is None and seen["points_hidden"] and seen["comment"] == "Good start."
    b3.asg.respond(me, f.id, 0, "I added a sentence about the mosque.")
    assert b3.asg.respond(me, f.id, 0, "again").response.startswith("I added")  # idempotent
    assert b3.asg.my_feedback(me, a)[0]["points"] is None
    b3.asg.respond(me, f.id, 1, "Fixed.")
    assert b3.asg.my_feedback(me, a)[0]["points"] == 4
    # Parents see their own child's feedback with points; nobody else's.
    assert b3.asg.child_feedback(w.parent, a, me)[0]["points"] == 4
    # The parent's list of what was said; the pupil and the teacher see what it was marked on.
    [said] = b3.asg.child_class_feedback(w.parent, base.CLASS, me)
    assert said["assignment_id"] == str(a) and said["title"] and said["released_at"]
    with pytest.raises(Forbidden):
        b3.asg.child_class_feedback(w.parent, base.CLASS, w.pupils[1])
    mine = next(x for x in b3.asg.my_assignments(me, base.CLASS, NOW) if x["id"] == str(a))
    marked_on = b3.asg.submissions(w.teacher, a)["assignment"]["criteria"]
    assert mine["criteria"] == marked_on and len(marked_on) == 2
    with pytest.raises(Forbidden):
        b3.asg.child_feedback(w.parent, a, w.pupils[1])
    with pytest.raises(NotFound):
        b3.asg.respond(w.pupils[1], f.id, 0, "not mine")
    # A second round after the pupil works again.
    b3.asg.save_draft(me, a, text="بيتي كبير وجميل وقريب من المسجد.", now=NOW + timedelta(hours=2))
    b3.asg.submit(me, a, NOW + timedelta(hours=2))
    f2 = b3.asg.give_feedback(w.teacher, a, me, next_steps=STEPS[:1],
                              levels={"ideas": 4, "spelling": 2}, release=True,
                              now=NOW + timedelta(hours=3))
    assert f2.round == 2
    assert [r["action"] for r in b3.gb.history(w.teacher, base.CLASS, uuid.UUID(
        row["marks"][str(a)]["id"]))] == ["create", "change"]


def test_marks_changes_need_reasons_and_the_audit_is_never_edited(b3: B3,
                                                                    session: Session) -> None:
    w = b3.w
    a = _homework(b3, max_points=10)
    _hand_in(b3, w.pupils[0], a)
    b3.asg.give_feedback(w.teacher, a, w.pupils[0], next_steps=STEPS[:1], points=7,
                         release=True, now=NOW)
    info = next(i for i in b3.asg.for_class(base.CLASS) if i.id == a)
    with pytest.raises(Refused):
        b3.gb.change_points(w.teacher, info, w.pupils[0], 8, reason=" ", now=NOW)
    e = b3.gb.change_points(w.teacher, info, w.pupils[0], 8, reason="added up wrongly",
                            now=NOW)
    assert e.points == 8
    missing = b3.gb.set_status(w.teacher, info, w.pupils[1], "missing", reason=None, now=NOW)
    assert missing.status == "missing" and missing.points is None
    hist = b3.gb.history(w.teacher, base.CLASS, e.id)
    assert [h["reason"] for h in hist] == [None, "added up wrongly"]
    with pytest.raises(DBAPIError):
        with session.begin_nested():
            session.execute(text("UPDATE gradebook_audit SET reason = 'x'"))
    # Pupils see their own marks unless the class turns that off; never other pupils'.
    assert [m["points"] for m in b3.gb.my_marks(w.pupils[0], base.CLASS, b3.asg)] == [8]
    _set(w, "gradebook.pupils_see_marks", Level.CLASS, base.CLASS, False)
    with pytest.raises(Forbidden):
        b3.gb.my_marks(w.pupils[0], base.CLASS, b3.asg)
    with pytest.raises(Forbidden):
        b3.gb.grid(w.outsider, base.CLASS, b3.asg)


def test_work_marked_in_class_without_a_hand_in(b3: B3) -> None:
    w = b3.w
    a = b3.asg.create(w.teacher, base.CLASS, kind="classwork", title="Oral reading check",
                      instructions="Read aloud.", standard_ids=w.standards[:1], opens_at=NOW,
                      due_at=NOW + timedelta(hours=1), estimated_minutes=10, client_key="cw-1",
                      max_points=5, response_types=[], supervised=True)
    b3.asg.publish(w.teacher, a.id, NOW)
    with pytest.raises(Refused):
        b3.asg.submit(w.pupils[0], a.id, NOW)
    b3.asg.give_feedback(w.teacher, a.id, w.pupils[0], next_steps=STEPS[:1], points=5,
                         release=True, now=NOW)
    assert b3.evidence[-1].source == EvidenceSource.SUPERVISED and b3.evidence[-1].score == 1.0


def test_late_work_is_marked_late_by_server_time_and_closes_at_the_limit(b3: B3) -> None:
    w = b3.w
    a = _homework(b3, late_until=DUE + timedelta(days=1))
    _hand_in(b3, w.pupils[0], a, DUE + timedelta(hours=1))
    mine = b3.asg.my_assignments(w.pupils[0], base.CLASS, DUE + timedelta(hours=1))[0]
    assert mine["submission"]["late"] is True
    with pytest.raises(Refused):
        b3.asg.save_draft(w.pupils[1], a, text="x", now=DUE + timedelta(days=2))
    _set(w, "assignments.accept_late", Level.CLASS, base.CLASS, False)
    with pytest.raises(Refused):
        b3.asg.save_draft(w.pupils[2], a, text="x", now=DUE + timedelta(hours=1))


def test_files_go_to_the_store_and_follow_the_settings(b3: B3) -> None:
    w = b3.w
    a = _homework(b3)
    user = w.schools.db.scalar(text("select user_id from schools_pupils where id = :p"),
                               {"p": w.pupils[0]})
    with pytest.raises(Refused):
        b3.asg.attach_file(w.pupils[0], user, a, filename="x.exe",
                           content_type="application/x-msdownload", data=b"MZ", now=NOW)
    s = b3.asg.attach_file(w.pupils[0], user, a, filename="page.jpg", content_type="image/jpeg",
                           data=b"\xff\xd8photo", now=NOW)
    fid = uuid.UUID(s.file_ids[0])
    assert b3.files.files[fid].purpose == "b3.submission"
    assert b3.files.files[fid].pupil_id == w.pupils[0]
    url = b3.asg.file_link(w.teacher, actor_is_pupil=None, assignment_id=a,
                           pupil_id=w.pupils[0], file_id=fid)
    assert url.startswith("https://files.test/")
    with pytest.raises(Forbidden):
        b3.asg.file_link(user, actor_is_pupil=w.pupils[1], assignment_id=a,
                         pupil_id=w.pupils[0], file_id=fid)
    # Handwriting reading needs the AI gate; until B9 binds a reader it is not available.
    b3.asg.submit(w.pupils[0], a, NOW)
    with fakes.fake_ai_access(allow=False):
        with pytest.raises(Refused):
            b3.asg.read_handwriting(w.teacher, a, w.pupils[0], fid, NOW)
    with fakes.fake_ai_access(allow=True) as gate:
        with pytest.raises(Refused, match="not available"):
            b3.asg.read_handwriting(w.teacher, a, w.pupils[0], fid, NOW)
        assert gate.asked[-1] == (base.CLASS, w.pupils[0], AiFeature.HANDWRITING_READ)
    _set(w, "assignments.pupil_file_uploads", Level.SCHOOL, base.SCHOOL, False)
    with pytest.raises(Refused):
        b3.asg.attach_file(w.pupils[1], user, a, filename="p.jpg", content_type="image/jpeg",
                           data=b"x", now=NOW)


def test_homework_daily_cap_counts_every_class_of_the_pupil(b3: B3) -> None:
    w = b3.w
    aa = w.schools.actor(w.schools.db.get(base.User, w.admin))
    other = w.schools.create_class(aa, base.SCHOOL, "5A-maths", 5, "2026-2027")
    w.schools.directory  # noqa: B018  (memberships are read through the directory)
    teacher_user = w.schools.db.get(base.User, w.teacher)
    w.schools.assign_teacher(aa, other.id, teacher_user.email)
    # Put the first three pupils on the second class's roster too.
    w.schools.db.execute(text(
        "insert into schools_roster (organisation_id, class_id, pupil_id) "
        "select organisation_id, :c, id from schools_pupils where id = any(:p)"),
        {"c": other.id, "p": w.pupils[:3]})
    first = b3.asg.create(w.teacher, other.id, kind="homework", title="Maths", instructions="i",
                          standard_ids=w.standards[:1], opens_at=NOW, due_at=DUE,
                          estimated_minutes=50, client_key="m-1")
    b3.asg.publish(w.teacher, first.id, NOW)
    second = b3.asg.create(w.teacher, base.CLASS, kind="homework", title="Arabic",
                           instructions="i", standard_ids=w.standards[:1], opens_at=NOW,
                           due_at=DUE, estimated_minutes=20, client_key="a-1")
    with pytest.raises(Refused, match="3 pupils"):
        b3.asg.publish(w.teacher, second.id, NOW)
    _set(w, "assignments.homework_over_limit", Level.SCHOOL, base.SCHOOL, "warn")
    out = b3.asg.publish(w.teacher, second.id, NOW)
    assert set(out.over_limit) == set(w.pupils[:3]) and set(out.over_limit.values()) == {70}


def test_groups_and_knowledge_map_come_from_marks(b3: B3, session: Session) -> None:
    w = b3.w
    a = _homework(b3, max_points=10, standard_ids=w.standards[:1])
    for i, p in enumerate(w.pupils[:4]):
        _hand_in(b3, p, a)
        b3.asg.give_feedback(w.teacher, a, p, next_steps=STEPS[:1], points=(3, 6, 9, 10)[i],
                             release=True, now=NOW)
    sug = b3.gb.suggest_groups(w.teacher, base.CLASS, b3.asg)
    s0 = sug["standards"][0]
    assert sug["bar_percent"] == 80 and sug["enrichment_bar_percent"] == 90
    assert set(s0["catch_up"]) == {str(p) for p in w.pupils[:2]}
    assert set(s0["enrichment"]) == {str(p) for p in w.pupils[2:4]}
    g = b3.gb.create_group(w.teacher, base.CLASS, kind="catch_up", standard_id=w.standards[0],
                           pupil_ids=w.pupils[:2], client_key="g-1")
    assert b3.gb.create_group(w.teacher, base.CLASS, kind="catch_up",
                              standard_id=w.standards[0], pupil_ids=w.pupils[:2],
                              client_key="g-1").id == g.id
    with pytest.raises(Refused):
        b3.gb.create_group(w.teacher, base.CLASS, kind="catch_up", standard_id=w.standards[0],
                           pupil_ids=[uuid.uuid4()], client_key="g-2")
    _set(w, "gradebook.mastery_bar_percent", Level.CLASS, base.CLASS, 60)
    assert set(b3.gb.suggest_groups(w.teacher, base.CLASS, b3.asg)["standards"][0][
        "catch_up"]) == {str(w.pupils[0])}
    m = b3.gb.my_map(w.pupils[1], base.CLASS, b3.asg)
    assert m["standards"] == [{"standard_id": str(w.standards[0]), "subject": "arabic",
                               "state": "secure"}]  # 60% meets the class's new 60% bar
    assert b3.gb.my_map(w.pupils[5], base.CLASS, b3.asg)["standards"][0]["state"] == "not_yet"
    assert "percent" not in json.dumps(m)
    tag = CompetencyTag(code="critical_thinking", name_ar="التفكير الناقد",
                        name_en="Critical thinking")
    session.add(tag)
    session.flush()
    session.add(StandardTag(standard_id=w.standards[0], tag_id=tag.id))
    session.flush()
    comp = b3.gb.competency_progress(w.teacher, base.CLASS, b3.asg)
    assert comp["competencies"] == [{"code": "critical_thinking", "name_en": "Critical thinking",
                                     "name_ar": "التفكير الناقد", "pupils_with_evidence": 4,
                                     "at_or_above_bar": 3}]
    assert comp["pisa_style_tasks"] == 0 and "predict" not in json.dumps(comp)
    # Erasing a pupil takes them out of groups and removes their gradebook rows.
    assert erase_groups(session, w.pupils[0]) == 1
    assert b3.gb.groups(w.teacher, base.CLASS)[0].pupil_ids == [str(w.pupils[1])]


def test_weekly_retrieval_builds_itself_and_runs_as_practice(b3: B3) -> None:
    w = b3.w
    a = _homework(b3, standard_ids=w.standards[:2])
    later = NOW + timedelta(days=7)  # next week: the homework was due 1 week before
    week = b3.ret.week(w.teacher, base.CLASS, later)
    assert week["enabled"] and len(week["sets"]) == 1
    rs = week["sets"][0]
    assert rs["status"] == "proposed" and rs["method_version"] == "retrieval-v1"
    assert set(rs["standard_ids"]) == {str(s) for s in w.standards[:2]}
    assert all(r["weeks_ago"] == 1 for r in rs["reasons"].values())
    again = b3.ret.week(w.teacher, base.CLASS, later + timedelta(hours=2))
    assert [s["id"] for s in again["sets"]] == [rs["id"]]  # stored once per week
    published = b3.ret.publish(w.teacher, uuid.UUID(rs["id"]), later)
    assert published.loop_assignment_id is not None
    work = w.loop.assignments_for_pupil(w.pupils[0], base.CLASS, later)
    assert [x["kind"] for x in work] == ["practice"]
    assert b3.gb.grid(w.teacher, base.CLASS, b3.asg)["rows"][0]["marks"] == {}
    with pytest.raises(Forbidden):
        b3.ret.week(w.outsider, base.CLASS, later)
    _set(w, "retrieval.weekly_sets", Level.CLASS, base.CLASS, False)
    assert b3.ret.week(w.teacher, base.CLASS, later)["enabled"] is False
    del a


def test_retrieval_auto_publish(b3: B3) -> None:
    w = b3.w
    _homework(b3, standard_ids=w.standards[:1])
    _set(w, "retrieval.auto_publish", Level.CLASS, base.CLASS, True)
    week = b3.ret.week(w.teacher, base.CLASS, NOW + timedelta(days=7))
    assert week["sets"][0]["status"] == "published"


def test_voice_feedback_and_pdppl_erase_remove_rows_and_files(b3: B3, session: Session) -> None:
    w = b3.w
    a = _homework(b3, max_points=10)
    me = w.pupils[0]
    user = session.scalar(text("select user_id from schools_pupils where id = :p"), {"p": me})
    s = b3.asg.attach_file(me, user, a, filename="p.png", content_type="image/png",
                           data=b"\x89PNG\r\n\x1a\npng", now=NOW)
    b3.asg.save_draft(me, a, text="x", now=NOW)
    b3.asg.submit(me, a, NOW)
    f = b3.asg.give_feedback(w.teacher, a, me, next_steps=STEPS[:1], points=6, now=NOW)
    f = b3.asg.attach_voice(w.teacher, f.id, content_type="audio/mpeg", data=b"mp3")
    with pytest.raises(NotFound):
        b3.asg.voice_link(user, f.id, pupil_id=me)  # not released yet
    b3.asg.release(w.teacher, f.id, NOW)
    assert b3.asg.voice_link(user, f.id, pupil_id=me).startswith("https://files.test/")
    assert len(b3.files.files) == 2
    # Every B3 table is classified; pupil tables are registered for export and erase.
    for t in ("assignments_submissions", "assignments_feedback", "gradebook_entries",
              "gradebook_audit", "gradebook_groups", "assignments_next_step_responses"):
        assert entry_for(t) is not None and classification_of(t) is not None
    assert classification_of("retrieval_sets") is not None
    assert erase_audit(session, me) == 1
    session.execute(text("delete from gradebook_entries where pupil_id = :p"), {"p": me})
    assert erase_feedback(session, me) == 1
    assert erase_submissions(session, me) == 1
    assert b3.files.files == {} and uuid.UUID(s.file_ids[0]) not in b3.files.blobs
    assert session.scalar(select(Entry).where(Entry.pupil_id == me)) is None
    assert session.scalar(select(AuditRow)) is None


def test_role_checks(b3: B3) -> None:
    w = b3.w
    assert Role.TEACHER  # teacher is class-scoped in the WS9 world
    with pytest.raises(Forbidden):
        b3.asg.create(w.parent, base.CLASS, kind="classwork", title="t", instructions="i",
                      standard_ids=w.standards[:1], opens_at=NOW, due_at=DUE,
                      estimated_minutes=5, client_key="p-1")
    with pytest.raises(NotFound):
        b3.asg.my_assignments(w.pupils[0], uuid.uuid4(), NOW)


def test_ink_answers_required_inputs_and_teacher_pen_marks(b3: B3, session: Session) -> None:
    w = b3.w
    me = w.pupils[0]
    user = session.scalar(text("select user_id from schools_pupils where id = :p"), {"p": me})
    with pytest.raises(Refused):  # the required input must be allowed
        b3.asg.create(w.teacher, base.CLASS, kind="classwork", title="t", instructions="i",
                      standard_ids=w.standards[:1], opens_at=NOW, due_at=DUE,
                      estimated_minutes=5, client_key="i-0", response_types=["text"],
                      required_input="ink")
    a = b3.asg.create(w.teacher, base.CLASS, kind="classwork", title="Write the letter ب",
                      instructions="Write it three times.", standard_ids=w.standards[:1],
                      opens_at=NOW, due_at=DUE, estimated_minutes=5, client_key="i-1",
                      response_types=["text", "ink"], required_input="ink", max_points=3)
    b3.asg.publish(w.teacher, a.id, NOW)
    b3.asg.save_draft(me, a.id, text="ب ب ب", now=NOW)
    with pytest.raises(Refused, match="ink"):  # typed is not enough for this task
        b3.asg.submit(me, a.id, NOW)
    s = b3.asg.save_ink(me, user, a.id, data=b'{"strokes":[]}', confirmed_text="ب ب ب",
                        now=NOW)
    first = uuid.UUID(s.ink_ids[0])
    s = b3.asg.save_ink(me, user, a.id, data=b'{"strokes":[1]}', confirmed_text=None,
                        replaces=first, now=NOW)
    assert len(s.ink_ids) == 1 and s.ink_ids[0] != str(first) and s.text == "ب ب ب"
    assert b3.files.files[uuid.UUID(s.ink_ids[0])].version == 2
    b3.asg.submit(me, a.id, NOW)
    f = b3.asg.give_feedback(w.teacher, a.id, me, next_steps=STEPS[:1], points=2, now=NOW)
    f = b3.asg.attach_ink(w.teacher, f.id, data=b'{"strokes":["circle"]}')
    assert b3.asg.submissions(w.teacher, a.id)["pupils"][0]["submission"]["ink_ids"]
    b3.asg.release(w.teacher, f.id, NOW)
    assert b3.asg.my_feedback(me, a.id)[0]["has_ink"] is True
    assert b3.asg.voice_link(user, f.id, pupil_id=me, media="ink").startswith("https://")
    erase_feedback(session, me)
    erase_submissions(session, me)
    assert not [x for x in b3.files.files.values() if x.pupil_id == me]
