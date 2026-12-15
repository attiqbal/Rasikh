"""load-v1: homework load and due times, deterministic code.

- Homework is never due inside quiet hours (school-local, `wellbeing.quiet_hours_*`), so no pupil
  is pushed to work late at night or before school.
- A pupil's homework minutes due on one school day are added up across all their classes from
  the teachers' estimates; `assignments.homework_daily_minutes` caps the total.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from app.modules.learning_loop.wellbeing import SCHOOL_TZ

METHOD_VERSION = "load-v1"


def local_day(at: datetime) -> date:
    return at.astimezone(SCHOOL_TZ).date()


def in_quiet_hours(at: datetime, start_hour: int, end_hour: int) -> bool:
    """True when the school-local time is at or after `start_hour` or before `end_hour`. A due
    time exactly at the start hour (for example 20:00) counts as quiet."""
    local = at.astimezone(SCHOOL_TZ)
    minutes = local.hour * 60 + local.minute
    return minutes >= start_hour * 60 or minutes < end_hour * 60


@dataclass(frozen=True)
class DueHomework:
    pupil_id: UUID
    due_on: date
    minutes: int


def over_cap(existing: Iterable[DueHomework], pupils: Iterable[UUID], due_on: date,
             minutes: int, cap: int) -> dict[UUID, int]:
    """Pupils whose homework due on `due_on` would pass `cap` with `minutes` more, with the
    total they would have."""
    totals: Mapping[UUID, int] = defaultdict(int)
    for h in existing:
        if h.due_on == due_on:
            totals[h.pupil_id] += h.minutes  # type: ignore[index]
    out = {}
    for p in pupils:
        total = totals.get(p, 0) + minutes
        if total > cap:
            out[p] = total
    return out
