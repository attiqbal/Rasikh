"""national-v1: pool school aggregates into national and regional figures, then hide small ones.

Deterministic, versioned code (invariants 1 and 3). Schools are clusters: a figure's mean is the
pupil-weighted mean of the schools' means, and its 95% range comes from how much schools differ
(the ratio estimator for cluster samples), so a figure built from a few large schools is not
treated as if every pupil were independent. The same is done for the share of pupils reaching the
expected band (not below the minimum).

Hiding (design: "privacy by aggregation"):
1. Primary: a figure with fewer pupils than `national.min_pupils`, or (above school level) fewer
   schools than `national.min_schools`, is hidden.
2. Secondary: where sibling figures add up to a published parent (regions within the nation,
   tracks within all tracks, grades within all grades, schools within their region), one hidden
   sibling could be worked out by subtraction, so the smallest published sibling is hidden too.
A hidden figure keeps only its key and the reason; no counts.
"""

import math
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from app.modules.national.inputs import GroupFigure, SchoolInput

METHOD_VERSION = "national-v1"
Z95 = 1.959964
TRACKS = ("native", "additional")

# Groupings above a school, each read from the school's reference data at snapshot time.
GROUP_BREAKDOWNS = ("region", "curriculum", "voucher", "school_type")
BREAKDOWNS = ("nation", *GROUP_BREAKDOWNS, "school")


@dataclass(frozen=True)
class Rules:
    min_pupils: int = 10
    min_schools: int = 3
    min_participation_pct: int = 80
    school_list: bool = True


@dataclass(frozen=True, order=True)
class Key:
    breakdown: str
    value: str  # "" for the nation; a region or school id; a curriculum; "true"/"false"
    grade: int  # 0 = all grades
    track: str  # "" = all tracks
    standard: str  # "" = all standards pooled; else the standard id


@dataclass
class Cell:
    key: Key
    schools: int = 0
    roster: int = 0
    sat: int = 0
    pupils: int = 0
    mean: float | None = None
    lower: float | None = None
    upper: float | None = None
    reaching: float | None = None
    reaching_lower: float | None = None
    reaching_upper: float | None = None
    participation: float | None = None
    low_participation: bool = False
    integrity: dict[str, int] = field(default_factory=dict)
    suppressed: str | None = None  # 'pupils', 'schools' or 'secondary'

    def hide(self, reason: str) -> None:
        self.suppressed = reason
        self.schools = self.roster = self.sat = self.pupils = 0
        self.mean = self.lower = self.upper = None
        self.reaching = self.reaching_lower = self.reaching_upper = None
        self.participation = None
        self.low_participation = False
        self.integrity = {}


def usable(inputs: Sequence[SchoolInput]) -> tuple[list[SchoolInput], dict[str, int], str | None]:
    """Schools whose national figures can be pooled: measured with the nation's rules.

    A school whose measurement settings were changed locally, or whose national check-in used a
    different band profile from most schools, is left out and counted, never silently mixed."""
    left: dict[str, int] = defaultdict(int)
    profiles: dict[str, int] = defaultdict(int)
    for s in inputs:
        for p in s.profile_keys:
            profiles[p] += 1
    profile = max(sorted(profiles), key=lambda p: profiles[p]) if profiles else None
    out: list[SchoolInput] = []
    for s in inputs:
        if s.locally_configured:
            left["locally_configured"] += 1
        elif profile is not None and tuple(s.profile_keys) != (profile,):
            left["different_band_profile"] += 1
        else:
            out.append(s)
    return out, dict(left), profile


def group_values(s: SchoolInput) -> dict[str, str | None]:
    return {
        "nation": "",
        "region": str(s.region_id) if s.region_id else None,
        "curriculum": s.curriculum_type,
        "voucher": None if s.voucher is None else str(bool(s.voucher)).lower(),
        "school_type": s.school_type,
        "school": str(s.organisation_id),
    }


def _key(breakdown: str, value: str, f: GroupFigure) -> Key:
    return Key(breakdown, value, f.grade or 0, f.track or "",
               str(f.standard_id) if f.standard_id else "")


def cluster_estimate(parts: Sequence[tuple[int, float]]) -> tuple[float | None, float | None,
                                                                  float | None]:
    """Pupil-weighted mean of school values with a 95% range, schools as clusters.

    `parts` is (pupils, school value). Needs two schools for a range."""
    parts = [(n, v) for n, v in parts if n > 0]
    total = sum(n for n, _ in parts)
    if total == 0:
        return None, None, None
    mean = sum(n * v for n, v in parts) / total
    k = len(parts)
    if k < 2:
        return mean, None, None
    var = k / (k - 1) * sum((n / total) ** 2 * (v - mean) ** 2 for n, v in parts)
    half = Z95 * math.sqrt(var)
    return mean, max(0.0, mean - half), min(1.0, mean + half)


def _fill(cell: Cell, figs: Sequence[GroupFigure]) -> None:
    cell.schools = len(figs)
    cell.roster = sum(f.roster for f in figs)
    cell.sat = sum(f.sat for f in figs)
    cell.pupils = sum(f.pupils for f in figs)
    with_result = [f for f in figs if f.pupils > 0 and f.mean_share is not None]
    if cell.key.breakdown == "school" and len(with_result) == 1:
        # One school: its own range from the snapshot (pupils within the school).
        f = with_result[0]
        cell.mean, cell.lower, cell.upper = f.mean_share, f.lower, f.upper
        cell.reaching = 1 - f.below_minimum / f.pupils
        cell.reaching_lower = None if f.below_upper is None else 1 - f.below_upper
        cell.reaching_upper = None if f.below_lower is None else 1 - f.below_lower
    else:
        cell.mean, cell.lower, cell.upper = cluster_estimate(
            [(f.pupils, f.mean_share or 0.0) for f in with_result])
        cell.reaching, cell.reaching_lower, cell.reaching_upper = cluster_estimate(
            [(f.pupils, 1 - f.below_minimum / f.pupils) for f in with_result])
    cell.participation = cell.sat / cell.roster if cell.roster else None
    integ: dict[str, int] = defaultdict(int)
    for f in figs:
        for k, v in f.integrity.items():
            integ[k] += v
    cell.integrity = dict(sorted(integ.items()))


def pool(inputs: Sequence[SchoolInput], rules: Rules) -> list[Cell]:
    """Every national, group and (if the school list is on) school figure for one period,
    with small figures hidden."""
    figs: dict[Key, list[GroupFigure]] = defaultdict(list)
    for s in inputs:
        values = group_values(s)
        for f in s.figures:
            for b in BREAKDOWNS:
                v = values[b]
                if v is None:
                    continue
                if b == "school" and (not rules.school_list or f.standard_id is not None):
                    continue  # school figures are pooled over standards only
                figs[_key(b, v, f)].append(f)
    cells = []
    for key in sorted(figs):
        c = Cell(key)
        _fill(c, figs[key])
        cells.append(c)
    regions = {str(s.organisation_id): str(s.region_id) for s in inputs if s.region_id}
    suppress(cells, rules, regions)
    for c in cells:
        if c.suppressed is None and c.participation is not None:
            c.low_participation = c.participation * 100 < rules.min_participation_pct
    return cells


def _primary(c: Cell, rules: Rules) -> str | None:
    if c.pupils < rules.min_pupils:
        return "pupils"
    if c.key.breakdown not in ("school",) and c.schools < rules.min_schools:
        return "schools"
    return None


def sibling_groups(cells: Iterable[Cell], school_region: Mapping[str, str]
                   ) -> list[tuple[Key, list[Key]]]:
    """(parent, siblings) pairs where the siblings' pupils add up to (or within) the parent."""
    keys = {c.key for c in cells}
    groups: dict[Key, list[Key]] = defaultdict(list)
    for k in keys:
        if k.breakdown in GROUP_BREAKDOWNS:
            groups[Key("nation", "", k.grade, k.track, k.standard)].append(k)
        if k.breakdown == "school" and k.value in school_region:
            groups[Key("region", school_region[k.value], k.grade, k.track, k.standard)].append(k)
    # Tracks within all tracks, grades within all grades (in every breakdown).
    track_groups: dict[Key, list[Key]] = defaultdict(list)
    grade_groups: dict[Key, list[Key]] = defaultdict(list)
    for k in keys:
        if k.track:
            track_groups[Key(k.breakdown, k.value, k.grade, "", k.standard)].append(k)
        if k.grade and not k.standard:
            grade_groups[Key(k.breakdown, k.value, 0, k.track, "")].append(k)
    out: list[tuple[Key, list[Key]]] = []
    for g in (groups, track_groups, grade_groups):
        out.extend((p, sorted(s)) for p, s in sorted(g.items()) if p in keys)
    return out


def suppress(cells: list[Cell], rules: Rules, school_region: Mapping[str, str]) -> None:
    by_key = {c.key: c for c in cells}
    for c in cells:
        reason = _primary(c, rules)
        if reason:
            c.hide(reason)
    groups = sibling_groups(cells, school_region)
    changed = True
    while changed:  # hiding a figure can expose another; repeat until nothing changes
        changed = False
        for parent, sibs in groups:
            if by_key[parent].suppressed is not None:
                continue
            hidden = [k for k in sibs if by_key[k].suppressed is not None]
            shown = [by_key[k] for k in sibs if by_key[k].suppressed is None]
            if len(hidden) == 1 and shown:
                smallest = min(shown, key=lambda c: (c.pupils, c.key))
                smallest.hide("secondary")
                changed = True
