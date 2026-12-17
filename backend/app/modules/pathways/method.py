"""The pathway rules: deterministic and versioned (invariants 1 and 3). No database, no AI.

mastery-progress-v1 (per pupil and standard, from the continuous assessment record)
- Only reported evidence (teacher, supervised, oral, project) can make a standard secure.
  Practice shows on the step as "practice says" and steers what to do next, never the state.
- Secure: at least `min_reported` reported results, and the mean of the latest `recent` of them
  reaches `secure_share`. A teacher may also confirm a standard secure.
- Slipping: it was secure once, but the latest reported results fell below the bar. Mastery is
  kept by showing it again, not banked for ever.
- Developing: some evidence, not yet secure. Not started: no evidence at all.

pathway-v1 (per pupil and route)
- The route is the class's standards for the subject and grade, ordered so prerequisites come
  first (then by the order in the official document).
- Each step is secure, slipping, working, ready (no evidence yet, every prerequisite on the route
  secure), later (a prerequisite is not secure yet) or skipped (a teacher took it off this
  pupil's route). "Later" never blocks: a pupil or teacher can still open it.
- Next steps: steps a teacher pinned, then slipping, working and ready steps, in route order, up
  to `next_steps`. Progress through the route is by mastery, not by the calendar.
- Catch-up steps: a prerequisite from an earlier grade with evidence that it is not secure is
  put before the step that needs it, for this pupil only.

activity-v1 (what each step asks the pupil to do next)
- learn: not started and ready; relearn: recent results under half; practise: developing;
  show: practice is strong but not enough reported evidence, so ask for a check; refresh:
  slipping; stretch: secure; later: prerequisites first.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from app.modules.contracts.evidence import EvidenceEvent, is_reported_evidence

MASTERY_METHOD = "mastery-progress-v1"
PATHWAY_METHOD = "pathway-v1"
ACTIVITY_METHOD = "activity-v1"

STRUGGLING = 0.5  # recent results under half right: go back to the teaching
RECENT_ANY = 5  # how many recent results (any source) show struggling


@dataclass(frozen=True)
class Rules:
    secure_share: float = 0.8
    min_reported: int = 2
    recent: int = 3
    next_steps: int = 3


class State(StrEnum):
    SECURE = "secure"
    SLIPPING = "slipping"
    DEVELOPING = "developing"
    NOT_STARTED = "not_started"


class Status(StrEnum):
    SECURE = "secure"
    SLIPPING = "slipping"
    WORKING = "working"
    READY = "ready"
    LATER = "later"
    SKIPPED = "skipped"


class Activity(StrEnum):
    LEARN = "learn"
    RELEARN = "relearn"
    PRACTISE = "practise"
    SHOW = "show"
    REFRESH = "refresh"
    STRETCH = "stretch"
    LATER = "later"


@dataclass(frozen=True)
class Mastery:
    state: State
    reported_n: int
    reported_recent: float | None  # mean of the latest `recent` reported scores
    practice_n: int
    practice_recent: float | None  # mean of the latest `recent` practice scores
    recent_any: float | None  # mean of the latest RECENT_ANY scores of any source
    last_at: datetime | None
    confirmed: bool = False  # a teacher confirmed it secure
    method: str = MASTERY_METHOD


def _mean(xs: Sequence[float]) -> float | None:
    return round(sum(xs) / len(xs), 4) if xs else None


def mastery(events: Sequence[EvidenceEvent], rules: Rules, *, confirmed: bool = False) -> Mastery:
    evs = sorted(events, key=lambda e: e.at)
    reported = [e.score for e in evs if is_reported_evidence(e.source)]
    practice = [e.score for e in evs if not is_reported_evidence(e.source)]

    def secure_on(scores: Sequence[float]) -> bool:
        recent = _mean(scores[-rules.recent:])
        return len(scores) >= rules.min_reported and recent is not None \
            and recent >= rules.secure_share

    rep_recent = _mean(reported[-rules.recent:])
    if confirmed or secure_on(reported):
        state = State.SECURE
    elif any(secure_on(reported[:k]) for k in range(rules.min_reported, len(reported))):
        state = State.SLIPPING
    elif evs:
        state = State.DEVELOPING
    else:
        state = State.NOT_STARTED
    return Mastery(state, len(reported), rep_recent, len(practice),
                   _mean(practice[-rules.recent:]), _mean([e.score for e in evs][-RECENT_ANY:]),
                   evs[-1].at if evs else None, confirmed)


def route(standards: Sequence[UUID], prerequisites: Mapping[UUID, Sequence[UUID]]
          ) -> list[UUID]:
    """Prerequisites first (only those on the route), otherwise the given order. A cycle in the
    data is broken by the given order, so a bad prerequisite link can never hide a standard."""
    pos = {s: i for i, s in enumerate(standards)}
    needs = {s: {p for p in prerequisites.get(s, ()) if p in pos and p != s} for s in standards}
    done: list[UUID] = []
    placed: set[UUID] = set()
    while len(done) < len(standards):
        free = [s for s in standards if s not in placed and needs[s] <= placed]
        nxt = min(free, key=pos.__getitem__) if free else \
            min((s for s in standards if s not in placed), key=pos.__getitem__)
        done.append(nxt)
        placed.add(nxt)
    return done


def activity(m: Mastery, status: Status, rules: Rules) -> Activity:
    if status is Status.LATER:
        return Activity.LATER
    if m.state is State.SECURE:
        return Activity.STRETCH
    if m.state is State.SLIPPING:
        return Activity.REFRESH
    if m.state is State.NOT_STARTED:
        return Activity.LEARN
    if m.recent_any is not None and m.recent_any < STRUGGLING:
        return Activity.RELEARN
    if m.practice_recent is not None and m.practice_recent >= rules.secure_share:
        return Activity.SHOW
    return Activity.PRACTISE


@dataclass(frozen=True)
class Step:
    standard_id: UUID
    status: Status
    mastery: Mastery
    activity: Activity
    waiting_on: tuple[UUID, ...] = ()  # prerequisites on the route that are not secure yet
    pinned: bool = False
    catch_up_for: UUID | None = None  # an earlier-grade prerequisite put before this standard


@dataclass(frozen=True)
class Pathway:
    steps: list[Step]
    next_steps: list[UUID]
    secure: int
    total: int  # steps on the route, without skipped and catch-up steps
    method: str = PATHWAY_METHOD
    rules: Rules = field(default_factory=Rules)


def pathway(order: Sequence[UUID], prerequisites: Mapping[UUID, Sequence[UUID]],
            masteries: Mapping[UUID, Mastery], rules: Rules, *,
            pinned: set[UUID] | frozenset[UUID] = frozenset(),
            skipped: set[UUID] | frozenset[UUID] = frozenset()) -> Pathway:
    on_route = set(order)
    empty = mastery([], rules)

    def m_of(s: UUID) -> Mastery:
        return masteries.get(s, empty)

    def secure(s: UUID) -> bool:
        return m_of(s).state is State.SECURE

    steps: list[Step] = []
    for s in order:
        m = m_of(s)
        # Catch-up: earlier-grade prerequisites this pupil has shown are not secure yet.
        for p in prerequisites.get(s, ()):
            pm = m_of(p)
            if p in on_route or p == s or pm.state not in (State.DEVELOPING, State.SLIPPING):
                continue
            if any(x.standard_id == p for x in steps):
                continue
            st = Status.SLIPPING if pm.state is State.SLIPPING else Status.WORKING
            steps.append(Step(p, st, pm, activity(pm, st, rules), catch_up_for=s))
        waiting = tuple(p for p in prerequisites.get(s, ()) if p in on_route and not secure(p))
        if s in skipped:
            status = Status.SKIPPED
        elif m.state is State.SECURE:
            status = Status.SECURE
        elif m.state is State.SLIPPING:
            status = Status.SLIPPING
        elif m.state is State.DEVELOPING:
            status = Status.WORKING
        elif waiting and s not in pinned:
            status = Status.LATER
        else:
            status = Status.READY
        steps.append(Step(s, status, m, activity(m, status, rules), waiting, s in pinned))

    def rank(st: Step) -> int | None:
        if st.status in (Status.SECURE, Status.SKIPPED, Status.LATER):
            return 0 if st.pinned and st.status is Status.LATER else None
        if st.pinned:
            return 0
        if st.catch_up_for is not None:
            return 1
        return {Status.SLIPPING: 2, Status.WORKING: 3, Status.READY: 4}[st.status]

    ranked = [(r, i, st.standard_id) for i, st in enumerate(steps)
              if (r := rank(st)) is not None]
    nxt = [sid for _, _, sid in sorted(ranked)][:rules.next_steps]
    route_steps = [st for st in steps if st.catch_up_for is None and st.status is not
                   Status.SKIPPED]
    return Pathway(steps, nxt, sum(1 for st in route_steps if st.status is Status.SECURE),
                   len(route_steps), rules=rules)
