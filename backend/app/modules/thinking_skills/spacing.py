"""spacing-v1: spaced recall of standards a pupil has secured.

Retrieval at growing gaps is one of the best-evidenced ways to make learning last (Dunlosky et
al., 2013). A standard joins the pupil's recall schedule on the first school day they answer at
least MIN_DAY_ANSWERS questions on it with at least PASS_SHARE right. It then comes back after
INTERVALS days. A pass on or after the due day moves it one step further out; a weak day at any
time sends it back to the first step. A pass before the due day earns no step: cramming is not
spacing.

Deterministic and versioned (invariant 3). Built from the pupil's own answers only; a study aid,
never reported. Days are school-local (Asia/Qatar).
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.modules.learning_loop.wellbeing import SCHOOL_TZ

METHOD_VERSION = "spacing-v1"
INTERVALS = (1, 3, 7, 14, 30, 60)
MIN_DAY_ANSWERS = 2
PASS_SHARE = 0.75


class Answered(Protocol):
    @property
    def standard_id(self) -> UUID: ...
    @property
    def is_correct(self) -> bool: ...
    @property
    def at(self) -> datetime: ...
    @property
    def rapid_guess(self) -> bool: ...


@dataclass(frozen=True)
class RecallState:
    standard_id: UUID
    step: int  # index into INTERVALS
    due_on: date
    last_day: date
    method_version: str = METHOD_VERSION


def local_day(at: datetime) -> date:
    return at.astimezone(SCHOOL_TZ).date()


def schedule(rows: Iterable[Answered]) -> dict[UUID, RecallState]:
    days: dict[UUID, dict[date, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rows:
        if r.rapid_guess:
            continue
        d = days[r.standard_id][local_day(r.at)]
        d[0] += 1
        d[1] += int(r.is_correct)
    out: dict[UUID, RecallState] = {}
    for sid, by_day in days.items():
        state: RecallState | None = None
        for day in sorted(by_day):
            n, ok = by_day[day]
            if n < MIN_DAY_ANSWERS:
                continue
            passed = ok / n >= PASS_SHARE
            if state is None:
                if passed:
                    state = RecallState(sid, 0, day + timedelta(days=INTERVALS[0]), day)
                continue
            if not passed:
                state = RecallState(sid, 0, day + timedelta(days=INTERVALS[0]), day)
            elif day >= state.due_on:
                step = min(state.step + 1, len(INTERVALS) - 1)
                state = RecallState(sid, step, day + timedelta(days=INTERVALS[step]), day)
        if state is not None:
            out[sid] = state
    return out


def due(states: Iterable[RecallState], today: date, limit: int) -> list[RecallState]:
    """The standards due for recall today, most overdue first, at most `limit`."""
    ready = [s for s in states if s.due_on <= today]
    ready.sort(key=lambda s: (s.due_on, str(s.standard_id)))
    return ready[:max(0, limit)]
