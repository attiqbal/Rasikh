# ruff: noqa: F811  (the `world` fixture is imported from the WS9 tests)
"""WS12 thinking skills against the database, on the WS9 test world (real WS3 schools, classes,
generated pupils, parent links and setting storage; WS4 practice; WS2 placeholder standards).

Done when: a pupil can plan and review practice with tapped choices; typed notes only where
allowed and never below grade 7; calibration and spaced recall come from the pupil's own answers;
teachers see their class, parents see choices only when switched on, nobody else sees anything;
routines are planned and closed idempotently; no scores or ranks anywhere.
"""

import json
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.identity.models import User
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.learning_loop.service import Forbidden, NotFound, Refused
from app.modules.policy.resolve import ChangeRefused
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.scopes import Level
from app.modules.thinking_skills.service import ThinkingService
from tests.test_learner_profile_service import World, _set, world  # noqa: F401

NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)  # Monday 10:00 in Doha


def _actor(w: World, user_id: uuid.UUID):  # type: ignore[no-untyped-def]
    user = w.schools.db.get(User, user_id)
    assert user is not None
    return w.schools.actor(user)


def _svc(w: World, session: Session) -> ThinkingService:
    return ThinkingService(session, SchoolsProfileDirectory(w.schools), w.loop,
                           SqlStandardsService(session))


def _practise(w: World, pupil: uuid.UUID, sid: uuid.UUID, pattern: str, at: datetime,
              confidence: str | None = None) -> None:
    pa = w.loop.assign_practice(w.teacher, base.CLASS, [sid], opens_at=at - timedelta(hours=1),
                                closes_at=at + timedelta(days=3),
                                client_key=f"tp-{sid.hex[:12]}-{at:%m%d%H%M}",
                                now=at - timedelta(hours=1))
    s = w.loop.start(pupil, pa.id, at, client_key=f"ts-{pupil.hex[:8]}-{at:%m%d%H%M}")
    for i, (it, c) in enumerate(zip(s.items, pattern, strict=False)):
        w.loop.answer(pupil, s.id, uuid.UUID(it["q"]), "A" if c == "r" else "C", revision=1,
                      now=at + timedelta(minutes=1 + i), time_ms=30_000, confidence=confidence)
    w.loop.submit(pupil, s.id, at + timedelta(minutes=15))


def test_a_pupil_plans_and_reviews_with_taps_and_the_teacher_sees_the_class(
        world: World, session: Session) -> None:  # noqa: F811
    w, svc, me = world, _svc(world, session), world.pupils[0]
    p = svc.prompts(me, base.CLASS, NOW)
    assert p["mode"] == "weekly" and p["offer_plan"] and p["review_plan_id"] is None
    assert p["notes_allowed"] is False  # grade 5, notes off by default
    assert {g["code"] for g in p["goals"]} and all(g["ar"] and g["en"] for g in p["goals"])
    plan = svc.plan(me, base.CLASS, goal="check_carefully", strategy="read_twice",
                    client_key="plan-1")
    assert plan.method_version == "reflect-v1" and plan.framework_version
    assert svc.plan(me, base.CLASS, goal="check_carefully", strategy="read_twice",
                    client_key="plan-1").id == plan.id  # idempotent
    p = svc.prompts(me, base.CLASS, NOW + timedelta(minutes=30))
    assert not p["offer_plan"] and p["review_plan_id"] == str(plan.id)
    rv = svc.review(me, base.CLASS, plan.id, outcome="worked", next_step="same",
                    client_key="rev-1")
    assert rv.plan_id == plan.id
    with pytest.raises(Refused):
        svc.review(me, base.CLASS, plan.id, outcome="partly", next_step=None,
                   client_key="rev-2")  # one review per plan
    with pytest.raises(Refused):
        svc.plan(me, base.CLASS, goal="be_smarter", strategy="read_twice", client_key="x-1")
    # Another pupil cannot review my plan.
    with pytest.raises(NotFound):
        svc.review(w.pupils[1], base.CLASS, plan.id, outcome="worked", next_step=None,
                   client_key="rev-3")
    view = svc.class_reflections(w.teacher, base.CLASS, NOW + timedelta(hours=1))
    assert view["strategies"] == {"read_twice": 1}
    assert view["strategy_outcomes"] == {"read_twice": {"worked": 1}}
    assert view["pupils"] is not None and list(view["pupils"]) == [str(me)]
    assert "rank" not in json.dumps(view) and "score" not in json.dumps(view)
    _set(w, "thinking.teacher_sees_reflections", Level.SCHOOL, base.SCHOOL, False)
    assert svc.class_reflections(w.teacher, base.CLASS, NOW)["pupils"] is None
    with pytest.raises(Forbidden):
        svc.class_reflections(w.outsider, base.CLASS, NOW)  # another school's admin


def test_typed_notes_need_the_setting_and_an_old_enough_grade(world: World,
                                                              session: Session) -> None:  # noqa: F811
    w, svc, me = world, _svc(world, session), world.pupils[0]
    with pytest.raises(Refused):
        svc.plan(me, base.CLASS, goal="fewer_hints", strategy="key_words", client_key="n-1",
                 note="I will try")
    _set(w, "thinking.reflection_notes", Level.SCHOOL, base.SCHOOL, True)
    with pytest.raises(Refused):  # on, but grade 5 is below the minimum grade (8)
        svc.plan(me, base.CLASS, goal="fewer_hints", strategy="key_words", client_key="n-2",
                 note="I will try")
    with pytest.raises(ChangeRefused):  # a school can never offer notes below grade 7
        _set(w, "thinking.reflection_notes_min_grade", Level.SCHOOL, base.SCHOOL, 5)


def test_reflections_can_be_switched_off_and_parents_see_choices_only_when_allowed(
        world: World, session: Session) -> None:  # noqa: F811
    w, svc, child = world, _svc(world, session), world.pupils[0]
    plan = svc.plan(child, base.CLASS, goal="stay_calm", strategy="draw_it", client_key="k-1")
    with pytest.raises(Forbidden):
        svc.child_reflections(w.parent, base.CLASS, child)  # off by default
    _set(w, "thinking.parents_see_reflections", Level.SCHOOL, base.SCHOOL, True)
    seen = svc.child_reflections(w.parent, base.CLASS, child)
    assert [r["id"] for r in seen] == [str(plan.id)] and "note" not in seen[0]
    with pytest.raises(Forbidden):
        svc.child_reflections(w.parent, base.CLASS, w.pupils[1])  # not their child
    _set(w, "thinking.reflection_prompts", Level.CLASS, base.CLASS, "off")
    assert svc.prompts(child, base.CLASS, NOW)["offer_plan"] is False
    with pytest.raises(Refused):
        svc.plan(child, base.CLASS, goal="stay_calm", strategy="draw_it", client_key="k-2")


def test_calibration_and_recall_come_from_the_pupils_own_answers(world: World,
                                                                 session: Session) -> None:  # noqa: F811
    w, svc, me = world, _svc(world, session), world.pupils[2]
    s0 = w.standards[0]
    day0 = datetime(2026, 9, 6, 6, 0, tzinfo=UTC)
    _practise(w, me, s0, "rrrrrr", day0, confidence="sure")
    _practise(w, me, w.standards[1], "wwwwww", day0 + timedelta(hours=1), confidence="sure")
    _practise(w, me, w.standards[2], "rrrrrr", day0 + timedelta(hours=2), confidence="guess")
    mine = svc.my_thinking(me, base.CLASS, day0 + timedelta(days=1, hours=3))
    cal = mine["calibration"]
    assert cal["method_version"] == "calibration-v1" and cal["study_aid"]
    assert cal["counts"]["sure"]["answers"] >= 10
    assert cal["text"]["ar"] and cal["text"]["en"] and "{" not in cal["text"]["en"]
    due = mine["recall"]["due"]
    assert {d["standard_id"] for d in due} == {str(s0), str(w.standards[2])}
    assert all(d["interval_days"] == 1 and d["code"] for d in due)
    assert mine["recall"]["method_version"] == "spacing-v1"
    # Another pupil's page shows none of this pupil's work.
    other = svc.my_thinking(w.pupils[3], base.CLASS, day0 + timedelta(days=1, hours=3))
    assert other["recall"]["due"] == [] and other["calibration"]["message"] == "not_enough"
    # Settings switch them off.
    _set(w, "thinking.calibration_feedback", Level.CLASS, base.CLASS, False)
    _set(w, "thinking.recall_warmup", Level.CLASS, base.CLASS, False)
    assert svc.my_thinking(me, base.CLASS, NOW) == {"calibration": None, "recall": None}
    with pytest.raises(Forbidden):
        svc.my_thinking(w.outsider, base.CLASS, NOW)


def test_teachers_plan_and_close_routines_for_their_grade(world: World,
                                                          session: Session) -> None:  # noqa: F811
    w, svc = world, _svc(world, session)
    sug = svc.suggest_routines(w.teacher, base.CLASS, None)
    assert sug["band"] == "4-6" and sug["routines"] and sug["moves"]
    row = svc.plan_routine(w.teacher, base.CLASS, routine="enquiry_circle",
                           planned_for=date(2026, 9, 8), client_key="r-1",
                           standard_id=w.standards[0])
    assert row.moves == ["question_it", "give_evidence", "other_view"]
    assert svc.plan_routine(w.teacher, base.CLASS, routine="enquiry_circle",
                            planned_for=date(2026, 9, 8), client_key="r-1").id == row.id
    with pytest.raises(Refused):
        svc.plan_routine(w.teacher, base.CLASS, routine="brain_gym",
                         planned_for=date(2026, 9, 8), client_key="r-2")
    done = svc.close_routine(w.teacher, base.CLASS, row.id, status="done", now=NOW,
                             teacher_note="Good reasons from most of the class.")
    again = svc.close_routine(w.teacher, base.CLASS, row.id, status="done", now=NOW,
                              teacher_note="Good reasons from most of the class.")
    assert done.status == again.status == "done"
    with pytest.raises(Refused):
        svc.close_routine(w.teacher, base.CLASS, row.id, status="skipped", now=NOW)
    assert [r["routine"] for r in svc.class_routines(w.teacher, base.CLASS)] == [
        "enquiry_circle"]
    with pytest.raises(Forbidden):
        svc.plan_routine(w.outsider, base.CLASS, routine="odd_one_out",
                         planned_for=date(2026, 9, 8), client_key="r-3")
    with pytest.raises(Forbidden):
        svc.class_routines(w.pupils[0], base.CLASS)
    # WS3's rule: a teacher sees only their assigned classes, not every class in the school.
    other = w.schools.create_class(_actor(w, w.admin), base.SCHOOL, "5B", 5, "2026-2027")
    with pytest.raises(Forbidden):
        svc.class_routines(w.teacher, other.id)
    assert svc.class_routines(w.admin, other.id) == []
    _set(w, "thinking.routines", Level.SCHOOL, base.SCHOOL, False)
    with pytest.raises(Refused):
        svc.plan_routine(w.teacher, base.CLASS, routine="odd_one_out",
                         planned_for=date(2026, 9, 9), client_key="r-4")
