"""Plan step: from a check's results, suggest each pupil's focus standards and small groups for
the teacher, and list who needs a re-check. Deterministic and versioned; suggestions only, since
the teacher decides (principle 4). Never ranks pupils.
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from uuid import UUID

from app.modules.learning_loop.attainment import StandardResult
from app.modules.learning_loop.bands import BandProfile

PLAN_VERSION = "focus-v1"


@dataclass(frozen=True)
class Focus:
    standard_id: UUID
    reason: str  # "below_minimum", "not_yet_secure", "prerequisite"


@dataclass(frozen=True)
class Group:
    standard_id: UUID
    pupils: tuple[UUID, ...]


def focus_for(results: Sequence[StandardResult], profile: BandProfile, count: int,
              prerequisites: Mapping[UUID, Sequence[UUID]] | None = None) -> list[Focus]:
    """Up to `count` standards: those below the minimum first, then not yet secure, weakest
    first. A weak prerequisite of a chosen standard comes before it."""
    weak = [r for r in results if r.band is not None and r.band >= profile.focus_from_band]
    weak.sort(key=lambda r: (not r.below_minimum, r.share if r.share is not None else 0.0,
                             str(r.standard_id)))
    weak_ids = {r.standard_id for r in weak}
    out: list[Focus] = []
    seen: set[UUID] = set()
    for r in weak:
        for pre in (prerequisites or {}).get(r.standard_id, ()):
            if pre in weak_ids and pre not in seen:
                out.append(Focus(pre, "prerequisite"))
                seen.add(pre)
        if r.standard_id not in seen:
            out.append(Focus(r.standard_id,
                             "below_minimum" if r.below_minimum else "not_yet_secure"))
            seen.add(r.standard_id)
    return out[:count]


def suggest_groups(focus: Mapping[UUID, Sequence[Focus]], max_size: int = 6) -> list[Group]:
    """Group pupils by their first focus standard; split groups larger than `max_size` evenly.
    A pupil with no focus is in no group. Pupils are listed by id, never by result."""
    by_std: dict[UUID, list[UUID]] = defaultdict(list)
    for pupil, fs in focus.items():
        if fs:
            by_std[fs[0].standard_id].append(pupil)
    out: list[Group] = []
    for sid in sorted(by_std, key=str):
        pupils = sorted(by_std[sid], key=str)
        parts = -(-len(pupils) // max_size)
        for i in range(parts):
            out.append(Group(sid, tuple(pupils[i::parts])))
    return out


def needs_recheck(results: Sequence[StandardResult]) -> list[UUID]:
    """Standards on which this pupil is below the minimum (re-check these)."""
    return [r.standard_id for r in results if r.below_minimum]
