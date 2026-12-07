"""Growth-based comparison within the school: how much a pupil improved, set beside classmates who
started at the same level. Method `similar-start-v1`; deterministic and versioned.

Inputs are check results only (supervised school or national checks from WS4), never practice.
A pupil's level in a check is the mean share correct over the standards it measured.

Rules (red-team fixes included):
- Only pupils in the same comparison pool (class, or class and grade, in one school), on the same
  Arabic track, who sat the same first and latest checks, are compared.
- The minimum group size applies to the group actually compared. The "middle of the group" and
  a percentile need a pool of at least `min_group`; the similar-start comparison needs at least
  `min_group` pupils who started in the same band. A smaller group gets no comparison: the pupil
  sees progress against their own start instead.
- A low starter who grows fast shows as growing well; a plain ranking would hide that.
- No growth percentiles: they wait for a calibrated scale (ability-rasch-v1).
- Results are by pupil id; nothing here sorts or ranks pupils, and no view shows a list of them.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from statistics import median
from uuid import UUID

from app.modules.learning_loop.bands import BandProfile

METHOD_VERSION = "similar-start-v1"


@dataclass(frozen=True)
class CheckLevel:
    """A pupil's level in one finished check."""

    pupil_id: UUID
    sitting_id: UUID
    window_id: UUID | None
    ended_at: datetime
    level: float  # mean share correct over the standards measured
    standards: int


@dataclass(frozen=True)
class Growth:
    pupil_id: UUID
    level_start: float | None
    level_now: float | None
    band_start: int | None
    band_now: int | None
    growth: float | None  # level_now - level_start; None with only one check
    checks: int
    # Comparison with the pool that sat the same latest check (None when the pool is too small)
    pool_size: int
    middle_now: float | None
    percentile_now: int | None  # current level only; never shown to pupils unless a setting
    # Comparison with pupils who started in the same band and sat the same checks
    similar_start_size: int
    similar_start_middle_growth: float | None
    compared_with: str  # "similar_start" or "own_start" (group too small, or one check)
    method_version: str = METHOD_VERSION


@dataclass
class _Acc:
    pupil: UUID
    window: UUID | None
    ended: datetime
    shares: list[float]


def levels(rows: Iterable[tuple[UUID, UUID, UUID | None, datetime, float | None, int]]
           ) -> dict[UUID, list[CheckLevel]]:
    """Group (pupil, sitting, window, ended_at, share, n) rows into one level per sitting, per
    pupil, oldest first. Standards with no scored answers are left out."""
    acc: dict[UUID, _Acc] = {}
    for pupil, sitting, window, ended, share, n in rows:
        if share is None or n <= 0:
            continue
        acc.setdefault(sitting, _Acc(pupil, window, ended, [])).shares.append(share)
    out: dict[UUID, list[CheckLevel]] = {}
    for sitting, a in acc.items():
        out.setdefault(a.pupil, []).append(CheckLevel(
            a.pupil, sitting, a.window, a.ended, sum(a.shares) / len(a.shares), len(a.shares)))
    for ls in out.values():
        ls.sort(key=lambda c: (c.ended_at, str(c.sitting_id)))
    return out


def _percentile(value: float, group: list[float]) -> int:
    below = sum(1 for v in group if v < value)
    same = sum(1 for v in group if v == value)
    return round(100 * (below + 0.5 * same) / len(group))


def compare(pool: Mapping[UUID, list[CheckLevel]], profile: BandProfile, min_group: int
            ) -> dict[UUID, Growth]:
    """Growth and comparisons for every pupil in `pool` (already limited to one school, one
    track and the comparison scope)."""
    latest_window: dict[UUID | None, list[float]] = {}
    pair: dict[tuple[UUID | None, UUID | None, int], list[float]] = {}
    for checks in pool.values():
        if not checks:
            continue
        first, last = checks[0], checks[-1]
        latest_window.setdefault(last.window_id, []).append(last.level)
        if len(checks) >= 2:
            key = (first.window_id, last.window_id, profile.band(first.level))
            pair.setdefault(key, []).append(last.level - first.level)
    out: dict[UUID, Growth] = {}
    for pupil, checks in pool.items():
        if not checks:
            out[pupil] = Growth(pupil, None, None, None, None, None, 0, 0, None, None, 0, None,
                                "own_start")
            continue
        first, last = checks[0], checks[-1]
        same_check = latest_window.get(last.window_id, [])
        big_pool = len(same_check) >= min_group
        growth = last.level - first.level if len(checks) >= 2 else None
        similar: list[float] = []
        if growth is not None:
            similar = pair.get((first.window_id, last.window_id, profile.band(first.level)), [])
        big_similar = len(similar) >= min_group
        out[pupil] = Growth(
            pupil, first.level, last.level, profile.band(first.level), profile.band(last.level),
            growth, len(checks), len(same_check),
            float(median(same_check)) if big_pool else None,
            _percentile(last.level, same_check) if big_pool else None,
            len(similar), float(median(similar)) if big_similar else None,
            "similar_start" if big_similar else "own_start")
    return out
