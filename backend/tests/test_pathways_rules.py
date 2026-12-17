"""The pathway and adaptive-practice rules, without a database (deterministic, versioned).

Done when: practice can never make a standard secure; mastery needs enough reported results and
can slip; the route puts prerequisites first and survives a cycle; next steps are pinned, then
catch-up, slipping, working and ready steps; "later" never hides a step; and adaptive practice
climbs after two right answers, drops after one wrong one, and offers unseen items nearest the
target first.
"""

import uuid
from datetime import UTC, datetime, timedelta

from app.modules.adaptive import method as adaptive
from app.modules.contracts.evidence import EvidenceEvent, EvidenceSource
from app.modules.pathways import method as pm

T = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)
P = uuid.uuid4()
R = pm.Rules()


def ev(score: float, source: EvidenceSource = EvidenceSource.TEACHER, day: int = 0
       ) -> EvidenceEvent:
    return EvidenceEvent(pupil_id=P, standard_code="X.1", source=source, score=score,
                         at=T + timedelta(days=day))


# ---- adaptive-pick-v1 ------------------------------------------------------------------------

def test_staircase_climbs_after_two_right_and_drops_after_one_wrong() -> None:
    P_ = adaptive.Past
    assert adaptive.target_difficulty([]) == adaptive.START
    assert adaptive.target_difficulty([P_(3, True)]) == 3
    assert adaptive.target_difficulty([P_(3, True), P_(3, True)]) == 4
    assert adaptive.target_difficulty([P_(3, True), P_(3, True), P_(4, False)]) == 3
    assert adaptive.target_difficulty([P_(1, False)] * 9) == adaptive.LOWEST
    assert adaptive.target_difficulty([P_(7, True)] * 30) == adaptive.HIGHEST


def test_items_are_ordered_unseen_then_nearest_the_target_easier_first() -> None:
    items = [("d6", 6), ("d2", 2), ("d4", 4), ("seen3", 3), ("d3", 3), ("none", None)]
    order = adaptive.order_items(items, 3, {"seen3"})
    assert order[:2] == ["d3", "none"]  # on target (no difficulty counts as on target)
    assert order[2:4] == ["d2", "d4"]  # one away: the easier one first
    assert order[-1] == "seen3"  # anything seen before comes last


# ---- mastery-progress-v1 ---------------------------------------------------------------------

def test_practice_alone_never_makes_a_standard_secure() -> None:
    m = pm.mastery([ev(1.0, EvidenceSource.PRACTICE, d) for d in range(10)], R)
    assert m.state is pm.State.DEVELOPING and m.practice_recent == 1.0 and m.reported_n == 0


def test_secure_needs_enough_reported_results_at_the_bar() -> None:
    assert pm.mastery([ev(1.0)], R).state is pm.State.DEVELOPING  # one good day is not mastery
    assert pm.mastery([ev(0.9), ev(0.8, EvidenceSource.SUPERVISED, 1)], R).state \
        is pm.State.SECURE
    assert pm.mastery([ev(0.9), ev(0.6, day=1)], R).state is pm.State.DEVELOPING
    assert pm.mastery([ev(1.0)], pm.Rules(min_reported=1)).state is pm.State.SECURE
    assert pm.mastery([], R).state is pm.State.NOT_STARTED
    assert pm.mastery([], R, confirmed=True).state is pm.State.SECURE


def test_mastery_is_kept_by_showing_it_again_and_can_slip() -> None:
    evs = [ev(1.0), ev(1.0, day=1), ev(0.3, day=2), ev(0.3, day=3)]
    assert pm.mastery(evs, R).state is pm.State.SLIPPING
    assert pm.mastery([*evs, ev(1.0, day=4), ev(1.0, day=5)], R).state is pm.State.SLIPPING
    assert pm.mastery([*evs, *(ev(1.0, day=d) for d in (4, 5, 6))], R).state is pm.State.SECURE


# ---- pathway-v1 ------------------------------------------------------------------------------

def test_route_puts_prerequisites_first_and_survives_a_cycle() -> None:
    a, b, c, d = (uuid.uuid4() for _ in range(4))
    assert pm.route([a, b, c], {a: [c]}) == [b, c, a]
    assert pm.route([a, b, c], {a: [b], b: [a]}) == [c, a, b]  # bad data never hides one
    assert pm.route([a, b], {a: [d]}) == [a, b]  # off-route prerequisites do not reorder


def _m(*scores: float) -> pm.Mastery:
    return pm.mastery([ev(s, day=i) for i, s in enumerate(scores)], R)


def test_statuses_next_steps_and_later_never_blocks() -> None:
    a, b, c, d, e = (uuid.uuid4() for _ in range(5))
    p = pm.pathway([a, b, c, d, e], {c: [a], d: [b]},
                   {a: _m(1, 1), b: _m(0.5)}, R)
    st = {s.standard_id: s for s in p.steps}
    assert st[a].status is pm.Status.SECURE and st[a].activity is pm.Activity.STRETCH
    assert st[b].status is pm.Status.WORKING
    assert st[c].status is pm.Status.READY  # its prerequisite a is secure
    assert st[d].status is pm.Status.LATER and st[d].waiting_on == (b,)
    assert p.next_steps == [b, c, e]  # working before ready, route order, capped at three
    assert (p.secure, p.total) == (1, 5)
    pinned = pm.pathway([a, b, c, d, e], {c: [a], d: [b]}, {a: _m(1, 1), b: _m(0.5)}, R,
                        pinned={d}, skipped={e})
    assert pinned.next_steps[0] == d  # a teacher can always open a later step
    assert {s.standard_id: s.status for s in pinned.steps}[e] is pm.Status.SKIPPED
    assert e not in pinned.next_steps and pinned.total == 4


def test_an_earlier_grade_gap_becomes_a_catch_up_step_before_the_step_that_needs_it() -> None:
    a, b, old = (uuid.uuid4() for _ in range(3))
    p = pm.pathway([a, b], {b: [old]}, {old: _m(0.2)}, R)
    assert [s.standard_id for s in p.steps] == [a, old, b]
    catch = p.steps[1]
    assert catch.catch_up_for == b and catch.activity is pm.Activity.RELEARN
    assert p.next_steps[0] == old and p.total == 2  # catch-up steps are not on the route count
    assert pm.pathway([a, b], {b: [old]}, {}, R).steps[1].standard_id == b  # no gap, no step


def test_activities_follow_the_evidence() -> None:
    def act(m: pm.Mastery) -> pm.Activity:
        return pm.activity(m, pm.Status.WORKING, R)

    assert act(_m()) is pm.Activity.LEARN
    assert act(_m(0.2, 0.3)) is pm.Activity.RELEARN
    assert act(_m(0.6)) is pm.Activity.PRACTISE
    strong = pm.mastery([ev(0.6), *(ev(1.0, EvidenceSource.PRACTICE, d) for d in (1, 2, 3))], R)
    assert act(strong) is pm.Activity.SHOW  # practice is strong: ready to show the teacher
    assert act(_m(1, 1, 0.2, 0.2)) is pm.Activity.REFRESH
    assert pm.activity(_m(), pm.Status.LATER, R) is pm.Activity.LATER
