"""retrieval-v1: which standards come back in a class's weekly recall quiz.

Practice testing and distributed practice are the two high-utility techniques (Dunlosky et al.,
2013). Each school week (Sunday start, Asia/Qatar), for each subject, the candidates are the
standards the class was taught one, two, four or eight weeks before. A standard taught in more
than one of those weeks counts at its most recent gap. Standards with no published practice items
are left out (there is nothing to ask). The set takes at most `size` standards, those most pupils
are still below the bar on first, then the longest gap, then by id, so the same inputs always give
the same quiz (invariant 3).
"""

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID

from app.modules.learning_loop.wellbeing import SCHOOL_TZ
from app.modules.policy.catalogue_b3 import RETRIEVAL_METHOD_VERSION as METHOD_VERSION

GAPS_WEEKS = (1, 2, 4, 8)

__all__ = ["METHOD_VERSION", "GAPS_WEEKS", "Taught", "Pick", "week_start", "choose"]


@dataclass(frozen=True)
class Taught:
    standard_id: UUID
    subject: str
    day: date  # school-local
    source: str  # "assignment" (B3) or "lesson" (B2)


@dataclass(frozen=True)
class Pick:
    standard_id: UUID
    weeks_ago: int
    source: str
    weak_share: float


def week_start(at: datetime) -> date:
    local = at.astimezone(SCHOOL_TZ).date()
    return local - timedelta(days=(local.weekday() + 1) % 7)  # Sunday


def choose(taught: Iterable[Taught], start: date, size: int,
           weak_share: dict[UUID, float],
           has_items: Callable[[UUID], bool]) -> dict[str, list[Pick]]:
    """Subject -> the standards for this week's quiz, in order."""
    best: dict[UUID, tuple[int, Taught]] = {}
    for t in taught:
        for gap in GAPS_WEEKS:
            lo = start - timedelta(days=7 * gap)
            if lo <= t.day < lo + timedelta(days=7):
                if t.standard_id not in best or gap < best[t.standard_id][0]:
                    best[t.standard_id] = (gap, t)
                break
    by_subject: dict[str, list[Pick]] = defaultdict(list)
    for sid, (gap, t) in best.items():
        if not has_items(sid):
            continue
        by_subject[t.subject].append(Pick(sid, gap, t.source, round(weak_share.get(sid, 0.0), 4)))
    out = {}
    for subject, picks in by_subject.items():
        picks.sort(key=lambda p: (-p.weak_share, -p.weeks_ago, str(p.standard_id)))
        out[subject] = picks[:max(1, size)]
    return dict(sorted(out.items()))
