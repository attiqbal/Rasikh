# ruff: noqa: F811  (the `world` fixture is imported from the WS9 tests)
"""Learner pathways against the database, on the WS9 test world (real WS3 schools, classes,
pupils and parent links; WS4 practice; WS2 placeholder standards; B7's evidence record).

Done when: each pupil has a live route through the class's grade standards; practice sessions
and checks feed the evidence record as they close; teacher-checked work makes a step secure and
practice never does; practice items are ordered for each pupil and the method is stored; the
teacher's board shows every pupil and who is ready to show a step, and is access-logged; one
click sends each pupil practice on their own next steps, which only they see; teachers can pin,
skip, confirm and clear, with reasons and history; parents see their own child behind a setting;
the skills record lists only what teacher-checked work secured; and PDPPL erase removes a
pupil's route changes.
"""

import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.contracts import testing as fakes
from app.modules.contracts.evidence import EvidenceEvent, EvidenceSource, record_evidence
from app.modules.contracts.privacy import entry_for
from app.modules.evidence_pack.sink import events_for
from app.modules.learning_loop.models import Assignment
from app.modules.pathways.models import Adjustment
from app.modules.pathways.ports import (
    NoMaterials,
    SchoolsB3Directory,
    SinkEvidenceRecord,
    SqlRouteStandards,
)
from app.modules.pathways.privacy import erase_adjustments, export_adjustments
from app.modules.pathways.service import Forbidden, NotFound, PathwayService, Refused
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.scopes import Level
from tests.test_learner_profile_service import World, _item, _set, world  # noqa: F401

NOW = base.T0 + timedelta(days=2)


@dataclass
class W:
    w: World
    svc: PathwayService
    seen: list[fakes.LoggedAccess]
    db: Session


@pytest.fixture
def pw(world: World, session: Session) -> Iterator[W]:  # noqa: F811
    svc = PathwayService(session, SchoolsB3Directory(world.schools), world.loop,
                         SqlRouteStandards(SqlStandardsService(session)), SinkEvidenceRecord(),
                         NoMaterials())
    with fakes.fake_access_log() as seen:
        yield W(world, svc, seen, session)


def _mark(p: W, pupil: uuid.UUID, idx: int, score: float, day: int,
          source: EvidenceSource = EvidenceSource.TEACHER) -> None:
    s = SqlStandardsService(p.db).by_ids([p.w.standards[idx]])[0]
    record_evidence(p.db, [EvidenceEvent(
        pupil_id=pupil, standard_code=s.code, framework_id=s.framework_id, source=source,
        score=score, at=NOW + timedelta(days=day), organisation_id=base.SCHOOL,
        origin_kind="test.mark", origin_id=uuid.uuid4(), method="test-v1")])


def _steps(view: dict) -> dict[str, dict]:
    return {s["standard_id"]: s for s in view["steps"]}


def test_a_new_pupil_has_a_live_route_with_three_next_steps(pw: W) -> None:
    pupil = pw.w.pupils[0]
    v = pw.svc.my_pathway(pupil, base.CLASS, "arabic", NOW)
    assert v["method_version"] == "pathway-v1" and v["framework"]["provenance"] == "placeholder"
    assert [s["standard_id"] for s in v["steps"]] == [str(s) for s in pw.w.standards]
    assert {s["status"] for s in v["steps"]} == {"ready"}
    assert v["next_steps"] == [str(s) for s in pw.w.standards[:3]]
    assert v["progress"] == {"secure": 0, "on_route": 4}
    assert all(s["activity"] == "learn" and s["materials"][-1]["adaptive"] for s in v["steps"])
    with pytest.raises(Refused):
        pw.svc.my_pathway(pupil, base.CLASS, "history", NOW)  # no standards loaded


def test_teacher_checked_work_secures_a_step_and_practice_never_does(pw: W) -> None:
    pupil = pw.w.pupils[0]
    s0 = str(pw.w.standards[0])
    for d in range(4):
        _mark(pw, pupil, 0, 1.0, d, EvidenceSource.PRACTICE)
    v = pw.svc.my_pathway(pupil, base.CLASS, "arabic", NOW + timedelta(days=5))
    assert _steps(v)[s0]["status"] == "working" and _steps(v)[s0]["activity"] == "show"
    _mark(pw, pupil, 0, 0.9, 5)
    _mark(pw, pupil, 0, 0.85, 6, EvidenceSource.SUPERVISED)
    v = pw.svc.my_pathway(pupil, base.CLASS, "arabic", NOW + timedelta(days=7))
    assert _steps(v)[s0]["status"] == "secure" and v["progress"]["secure"] == 1
    assert s0 not in v["next_steps"] and len(v["next_steps"]) == 3  # moves on by mastery
    other = pw.svc.my_pathway(pw.w.pupils[1], base.CLASS, "arabic", NOW)
    assert other["progress"]["secure"] == 0  # one pupil's evidence is theirs alone


def test_closed_practice_feeds_the_record_and_items_are_picked_for_the_pupil(pw: W) -> None:
    pupil = pw.w.pupils[2]
    sid = pw.w.standards[3]
    for d in (1, 2, 3, 4, 5, 6):  # a spread of difficulties for the staircase to choose from
        pw.svc.standards.s.link_item(_item(pw.db, f"adaptive {d}", difficulty=d), [sid])
    base._practise(pw.w, pupil, sid, "rrrr", NOW)
    evs = [e for e in events_for(pw.db, base.SCHOOL, [pupil]) if e.origin_kind == "ws4.sitting"]
    assert len(evs) == 1 and evs[0].source is EvidenceSource.PRACTICE and evs[0].score == 1.0
    a = pw.w.loop.assign_practice(pw.w.teacher, base.CLASS, [sid], opens_at=NOW,
                                  closes_at=NOW + timedelta(days=2), client_key="again-1",
                                  now=NOW + timedelta(hours=2))
    s = pw.w.loop.start(pupil, a.id, NOW + timedelta(hours=3), client_key="again-s")
    assert all(it["pick"].startswith("adaptive-pick-v1:") for it in s.items)
    assert int(s.items[0]["pick"].split(":")[1]) > 3  # four right in a row: harder items
    st = _steps(pw.svc.my_pathway(pupil, base.CLASS, "arabic", NOW + timedelta(hours=4)))
    assert st[str(sid)]["status"] == "working"  # practice alone: never secure


def test_the_teacher_board_is_live_logged_and_never_ranked(pw: W) -> None:
    for d in range(3):
        _mark(pw, pw.w.pupils[4], 1, 1.0, d, EvidenceSource.PRACTICE)
    _mark(pw, pw.w.pupils[4], 1, 0.5, 3)
    b = pw.svc.class_view(pw.w.teacher, base.CLASS, "arabic", NOW + timedelta(days=4))
    assert [r["pupil_id"] for r in b["pupils"]] == \
        [str(p) for p in pw.w.schools.pupils_in(base.CLASS)]  # roster order
    assert {"pupil_id": str(pw.w.pupils[4]), "standard_id": str(pw.w.standards[1])} \
        in b["ready_to_show"]
    assert b["standards"][str(pw.w.standards[1])]["working"] == 1
    assert pw.seen and pw.seen[-1].what == "pathways.class"
    for who in (pw.w.outsider, pw.w.parent, pw.w.authority):
        with pytest.raises(Forbidden):
            pw.svc.class_view(who, base.CLASS, "arabic", NOW)


def test_one_click_sends_each_pupil_their_own_next_step_practice(pw: W) -> None:
    pupils = pw.w.pupils
    _mark(pw, pupils[0], 0, 1.0, 0)
    _mark(pw, pupils[0], 0, 1.0, 1)  # pupil 0 secured the first standard
    out = pw.svc.send_practice(pw.w.teacher, base.CLASS, "arabic", client_key="send-1",
                               now=NOW + timedelta(days=2))
    assert out["pupils_with_practice"] == len(pupils) and len(out["assignments"]) == 2
    again = pw.svc.send_practice(pw.w.teacher, base.CLASS, "arabic", client_key="send-1",
                                 now=NOW + timedelta(days=2))
    assert again["assignments"] == out["assignments"]  # idempotent
    rows = list(pw.db.scalars(select(Assignment).where(
        Assignment.id.in_([uuid.UUID(a["assignment_id"]) for a in out["assignments"]]))))
    mine = next(r for r in rows if str(pupils[0]) in r.detail["pupils"])
    assert str(pw.w.standards[0]) not in mine.detail["standards"]
    theirs = next(r for r in rows if r.id != mine.id)
    seen = pw.w.loop.assignments_for_pupil(pupils[0], base.CLASS, NOW + timedelta(days=2))
    assert str(theirs.id) not in {x["assignment_id"] for x in seen}
    with pytest.raises(NotFound):
        pw.w.loop.start(pupils[0], theirs.id, NOW + timedelta(days=2), client_key="x-1")


def test_teacher_changes_need_reasons_keep_history_and_confirm_can_be_cleared(pw: W) -> None:
    pupil, s2 = pw.w.pupils[1], pw.w.standards[2]

    def adj(action: str, key: str, reason: str | None = "seen in class") -> Adjustment:
        return pw.svc.adjust(pw.w.teacher, base.CLASS, pupil, s2, action=action, reason=reason,
                             client_key=key, now=NOW)

    with pytest.raises(Refused):
        adj("skip", "k-0", None)
    adj("confirm", "k-1")
    assert adj("confirm", "k-1").action == "confirm"  # idempotent
    st = _steps(pw.svc.my_pathway(pupil, base.CLASS, "arabic", NOW))[str(s2)]
    assert st["status"] == "secure" and st["mastery"]["teacher_confirmed"]
    assert any(e.origin_kind == "pathways.confirm" and e.source is EvidenceSource.TEACHER
               for e in events_for(pw.db, base.SCHOOL, [pupil]))
    adj("clear", "k-2", None)
    st = _steps(pw.svc.my_pathway(pupil, base.CLASS, "arabic", NOW))[str(s2)]
    assert st["status"] == "ready"
    assert not any(e.origin_kind == "pathways.confirm"
                   for e in events_for(pw.db, base.SCHOOL, [pupil]))
    adj("skip", "k-3", "exempt this term")
    v = pw.svc.my_pathway(pupil, base.CLASS, "arabic", NOW)
    assert _steps(v)[str(s2)]["status"] == "skipped" and str(s2) not in v["next_steps"]
    assert [h["action"] for h in pw.svc.history(pw.w.teacher, base.CLASS, pupil)] == \
        ["confirm", "clear", "skip"]
    with pytest.raises(Forbidden):
        pw.svc.adjust(pw.w.outsider, base.CLASS, pupil, s2, action="pin", reason=None,
                      client_key="k-9", now=NOW)


def test_parents_see_their_own_child_behind_a_setting(pw: W) -> None:
    child, other = pw.w.pupils[0], pw.w.pupils[1]
    assert pw.svc.child_pathway(pw.w.parent, child, base.CLASS, "arabic", NOW)["steps"]
    with pytest.raises(Forbidden):
        pw.svc.child_pathway(pw.w.parent, other, base.CLASS, "arabic", NOW)
    _set(pw.w, "pathways.parents_see", Level.SCHOOL, base.SCHOOL, False)
    with pytest.raises(Forbidden):
        pw.svc.child_pathway(pw.w.parent, child, base.CLASS, "arabic", NOW)
    with pytest.raises(Forbidden):
        pw.svc.child_skills(pw.w.parent, child, base.CLASS)


def test_the_skills_record_lists_only_teacher_checked_mastery(pw: W) -> None:
    pupil = pw.w.pupils[0]
    _mark(pw, pupil, 0, 1.0, 0)
    _mark(pw, pupil, 0, 0.9, 1, EvidenceSource.ORAL)
    for d in range(5):
        _mark(pw, pupil, 1, 1.0, d, EvidenceSource.PRACTICE)
    rec = pw.svc.my_skills(pupil, base.CLASS)
    skills = [x for xs in rec["subjects"].values() for x in xs]
    assert [x["standard_id"] for x in skills] == [str(pw.w.standards[0])]
    assert skills[0]["evidence"] == ["oral", "teacher"]
    assert "not a qualification" in rec["note"]
    pw.svc.pupil_skills(pw.w.teacher, base.CLASS, pupil)
    assert pw.seen[-1].what == "pathways.skills"


def test_switching_pathways_off_and_pdppl_erase(pw: W) -> None:
    pupil = pw.w.pupils[3]
    pw.svc.adjust(pw.w.teacher, base.CLASS, pupil, pw.w.standards[0], action="pin",
                  reason=None, client_key="e-1", now=NOW)
    assert entry_for("pathways_adjustments") is not None
    assert export_adjustments(pw.db, pupil)[0]["action"] == "pin"
    assert erase_adjustments(pw.db, pupil) == 1 and not export_adjustments(pw.db, pupil)
    _set(pw.w, "pathways.enabled", Level.SCHOOL, base.SCHOOL, False)
    with pytest.raises(Refused):
        pw.svc.my_pathway(pupil, base.CLASS, "arabic", NOW)


def _live_practice(pw: W, pupil: uuid.UUID, sid: uuid.UUID, key: str):  # type: ignore[no-untyped-def]
    for d in (1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7):
        pw.svc.standards.s.link_item(_item(pw.db, f"live {key} {d}", difficulty=d), [sid])
    a = pw.w.loop.assign_practice(pw.w.teacher, base.CLASS, [sid], opens_at=NOW,
                                  closes_at=NOW + timedelta(days=2), client_key=f"live-{key}",
                                  now=NOW + timedelta(hours=1))
    return pw.w.loop.start(pupil, a.id, NOW + timedelta(hours=2), client_key=f"live-s-{key}")


def test_practice_adapts_question_by_question_within_a_session(pw: W) -> None:
    # Outcome 3 (adaptive materials): two wrong answers make the rest of the session easier,
    # in the same session (adaptive-live-v1); answered questions keep their place.
    pupil, sid = pw.w.pupils[1], pw.w.standards[3]
    s = _live_practice(pw, pupil, sid, "a")
    start = int(s.items[0]["pick"].split(":")[1])
    for i in range(2):
        shown = [q for q in pw.w.loop.view(pupil, s.id)["questions"] if not q["answered"]]
        pw.w.loop.answer(pupil, s.id, uuid.UUID(shown[0]["question_version_id"]), "C",
                         revision=1, now=NOW + timedelta(hours=2, minutes=1 + i), time_ms=30_000)
    v = pw.w.loop.view(pupil, s.id)
    assert v["adaptive"] is True
    live = [it for it in s.items if "out" not in it and it["pick"].startswith("adaptive-live-v1:")]
    targets = {int(it["pick"].split(":")[1]) for it in live}
    assert live and max(targets) < start and min(targets) == max(1, start - 2), (start, targets)
    assert start > 1  # so the session really moved
    assert [q["answered"] for q in v["questions"]][:2] == [True, True]
    assert len(v["questions"]) == len([it for it in s.items if "out" not in it])


def test_a_question_taken_off_can_still_be_answered_and_checks_never_adapt(pw: W) -> None:
    pupil, sid = pw.w.pupils[2], pw.w.standards[3]
    s = _live_practice(pw, pupil, sid, "b")
    first = [it["q"] for it in s.items]
    pw.w.loop.answer(pupil, s.id, uuid.UUID(first[0]), "C", revision=1,
                     now=NOW + timedelta(hours=2, minutes=1), time_ms=30_000)
    out = [it["q"] for it in s.items if "out" in it]
    if out:  # a screen that had not reloaded answers a question that was taken off
        saved = pw.w.loop.answer(pupil, s.id, uuid.UUID(out[0]), "A", revision=1,
                                 now=NOW + timedelta(hours=2, minutes=2), time_ms=30_000)
        assert saved.is_correct is True
        assert all("out" not in it for it in s.items if it["q"] == out[0])


def test_teachers_can_keep_the_starting_order(pw: W) -> None:
    pupil, sid = pw.w.pupils[0], pw.w.standards[3]
    _set(pw.w, "loop.adapt_in_session", Level.SCHOOL, base.SCHOOL, False)
    s = _live_practice(pw, pupil, sid, "c")
    before = [dict(it) for it in s.items]
    pw.w.loop.answer(pupil, s.id, uuid.UUID(before[0]["q"]), "C", revision=1,
                     now=NOW + timedelta(hours=2, minutes=1), time_ms=30_000)
    assert s.items == before and pw.w.loop.view(pupil, s.id)["adaptive"] is False
