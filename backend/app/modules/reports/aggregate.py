"""Period-end snapshot rules (snapshot-v1): deterministic, versioned code (invariants 1 and 3).

Which results count for a period:
- Only check sittings from the period's diagnostic and check-in windows. Re-checks are the
  support loop's own outcome and are shown there, not as period attainment.
- A sitting from an unsupervised window is practice, never evidence: counted, not used.
- A sitting the school excluded is counted with its reason, not used.
- A sitting still in progress is counted as "not finished", not used.
- A sitting flagged for implausible answer changes is counted as flagged, not used.
- If a pupil sat more than once, the first finished sitting counts and the others are counted as
  retakes, so retaking until a pupil passes cannot raise a school's figures.
- A pupil no longer on the class roster is counted as "left", not used.
- Per standard: a row is used only if WS4 marked it reportable and its standard's framework is
  official (placeholder guard). A placeholder preview also uses rows whose only fault is
  placeholder data; it is labelled as such and can never be exported.

Aggregates use each pupil's share correct, so a pupil with many answers does not outweigh one
with few. The range shown is a 95% interval of the mean of pupils' shares (normal approximation),
and for "below the minimum" a Wilson interval on the count of pupils.
"""

import math
import statistics
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from uuid import UUID

from app.modules.learning_loop import evidence
from app.modules.learning_loop.attainment import Z95, wilson
from app.modules.learning_loop.readout import CheckSitting, StandardRow

METHOD_VERSION = "snapshot-v1"
PERIOD_KINDS = ("diagnostic", "check_in")
SMALL_GROUP = 5  # fewer pupils with results than this: the cell is marked a small group


@dataclass(frozen=True)
class ClassInfo:
    class_id: UUID
    grade: int
    roster: tuple[UUID, ...]
    teacher_ids: tuple[UUID, ...] = ()


@dataclass(frozen=True)
class UsedRow:
    """A pupil's result on one standard that the snapshot uses."""

    pupil_id: UUID
    class_id: UUID
    grade: int
    track: str | None
    row: StandardRow


@dataclass
class Integrity:
    """What was left out and why, so a reader can judge how far figures can be trusted."""

    unsupervised: int = 0
    excluded_by_school: dict[str, int] = field(default_factory=dict)  # reason -> sittings
    not_finished: int = 0
    flagged: int = 0
    retakes: int = 0
    left_class: int = 0
    rapid_guesses: int = 0
    placeholder_rows: int = 0
    not_reportable_rows: int = 0
    item_times_ms: list[int] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        median = statistics.median(self.item_times_ms) if self.item_times_ms else None
        return {"unsupervised_sittings": self.unsupervised,
                "excluded_by_school": dict(sorted(self.excluded_by_school.items())),
                "not_finished": self.not_finished, "flagged_sittings": self.flagged,
                "retakes": self.retakes, "left_class": self.left_class,
                "rapid_guesses_not_scored": self.rapid_guesses,
                "placeholder_rows_left_out": self.placeholder_rows,
                "not_reportable_rows_left_out": self.not_reportable_rows,
                "median_time_per_item_ms": int(median) if median is not None else None,
                "timed_answers": len(self.item_times_ms)}


@dataclass(frozen=True)
class Selection:
    used: list[UsedRow]
    sat: dict[UUID, set[UUID]]  # class -> pupils whose sitting is used
    integrity: dict[UUID, Integrity]  # class -> integrity counts
    profiles: list[str]


def select_rows(classes: Mapping[UUID, ClassInfo], sittings: Sequence[CheckSitting],
                rows: Sequence[StandardRow], excluded: Mapping[UUID, str],
                tracks: Mapping[UUID, str], official_standard: Callable[[UUID], bool], *,
                preview: bool) -> Selection:
    """Apply the snapshot-v1 rules (module docstring) to a period's check sittings."""
    integ: dict[UUID, Integrity] = {c: Integrity() for c in classes}
    chosen: dict[UUID, CheckSitting] = {}
    for s in sittings:
        if s.kind not in PERIOD_KINDS or s.class_id not in classes:
            continue
        it = integ[s.class_id]
        if s.tier == evidence.Tier.PRACTICE.value:
            it.unsupervised += 1
            continue
        if s.sitting_id in excluded:
            reason = excluded[s.sitting_id]
            it.excluded_by_school[reason] = it.excluded_by_school.get(reason, 0) + 1
            continue
        if s.status == "in_progress":
            it.not_finished += 1
            continue
        if s.pupil_id not in classes[s.class_id].roster:
            it.left_class += 1
            continue
        if s.integrity.get("implausible_changes"):
            it.flagged += 1
            continue
        if s.pupil_id in chosen:
            it.retakes += 1
            continue
        chosen[s.pupil_id] = s  # sittings arrive in start order: the first one counts
    by_sitting = {s.sitting_id: s for s in chosen.values()}
    used: list[UsedRow] = []
    sat: dict[UUID, set[UUID]] = defaultdict(set)
    profiles: set[str] = set()
    for s in by_sitting.values():
        sat[s.class_id].add(s.pupil_id)
        integ[s.class_id].rapid_guesses += int(s.integrity.get("rapid_guesses", 0))
        integ[s.class_id].item_times_ms.extend(s.item_times_ms)
    for r in rows:
        found = by_sitting.get(r.sitting_id)
        if found is None:
            continue
        s = found
        it = integ[s.class_id]
        evidence.require_reported(evidence.Tier(r.tier), "a period result")
        placeholder = (r.profile_provenance != "official" or s.form_provenance != "official"
                       or not official_standard(r.standard_id))
        if r.band is None or r.share is None or r.lower is None or r.upper is None:
            continue  # no scored answers on this standard (all rapid guesses)
        if placeholder and not preview:
            it.placeholder_rows += 1
            continue
        if not placeholder and not r.reportable:
            it.not_reportable_rows += 1
            continue
        used.append(UsedRow(s.pupil_id, s.class_id, classes[s.class_id].grade,
                            tracks.get(s.pupil_id), r))
        profiles.add(r.profile_key)
    return Selection(used, dict(sat), integ, sorted(profiles))


@dataclass(frozen=True)
class Cell:
    level: str
    tier_scope: str
    grade: int | None
    class_id: UUID | None
    track: str | None
    standard_id: UUID | None
    roster: int
    sat: int
    pupils_with_result: int
    answers: int
    correct: int
    mean_share: float | None
    lower: float | None
    upper: float | None
    below_minimum: int
    below_lower: float | None
    below_upper: float | None
    bands: dict[str, dict[str, int]]
    small_group: bool
    integrity: dict[str, object]
    teacher_ids: tuple[UUID, ...]


def mean_range(shares: Sequence[float]) -> tuple[float | None, float | None, float | None]:
    """Mean of pupils' shares with a 95% range; no range for fewer than two pupils."""
    if not shares:
        return None, None, None
    m = statistics.fmean(shares)
    if len(shares) < 2:
        return m, None, None
    half = Z95 * statistics.stdev(shares) / math.sqrt(len(shares))
    return m, max(0.0, m - half), min(1.0, m + half)


def _cell(level: str, tier_scope: str, grade: int | None, class_id: UUID | None,
          track: str | None, standard_id: UUID | None, roster: int, sat: int,
          rows: Sequence[UsedRow], integ: Integrity | None,
          teacher_ids: tuple[UUID, ...] = ()) -> Cell:
    by_pupil: dict[UUID, list[StandardRow]] = defaultdict(list)
    for u in rows:
        by_pupil[u.pupil_id].append(u.row)
    shares = [sum(r.correct for r in rs) / sum(r.n for r in rs) for rs in by_pupil.values()]
    m, lo, hi = mean_range(shares)
    below = sum(1 for rs in by_pupil.values() if any(r.below_minimum for r in rs))
    k = len(by_pupil)
    blo, bhi = wilson(below, k) if k else (None, None)
    bands: dict[str, dict[str, int]] = {}
    if standard_id is not None:
        for rs in by_pupil.values():
            r = rs[0]
            prof = bands.setdefault(r.profile_key, {})
            prof[str(r.band)] = prof.get(str(r.band), 0) + 1
        bands = {p: dict(sorted(b.items(), key=lambda kv: int(kv[0])))
                 for p, b in sorted(bands.items())}
    return Cell(level, tier_scope, grade, class_id, track, standard_id, roster, sat, k,
                sum(u.row.n for u in rows), sum(u.row.correct for u in rows), m, lo, hi, below,
                blo, bhi, bands, k < SMALL_GROUP, integ.as_dict() if integ else {}, teacher_ids)


def _merge(parts: Iterable[Integrity]) -> Integrity:
    out = Integrity()
    for p in parts:
        out.unsupervised += p.unsupervised
        out.not_finished += p.not_finished
        out.flagged += p.flagged
        out.retakes += p.retakes
        out.left_class += p.left_class
        out.rapid_guesses += p.rapid_guesses
        out.placeholder_rows += p.placeholder_rows
        out.not_reportable_rows += p.not_reportable_rows
        out.item_times_ms.extend(p.item_times_ms)
        for k, v in p.excluded_by_school.items():
            out.excluded_by_school[k] = out.excluded_by_school.get(k, 0) + v
    return out


def school_integrity(sel: Selection) -> dict[str, object]:
    return _merge(sel.integrity.values()).as_dict()


def cells(classes: Mapping[UUID, ClassInfo], sel: Selection,
          tracks: Mapping[UUID, str]) -> list[Cell]:
    """All aggregate cells, for both tier scopes: 'reported' (every check result the school may
    report) and 'national' (results from locked national check-ins only, the WS10 input)."""
    out: list[Cell] = []
    for scope in ("reported", "national"):
        used = [u for u in sel.used if scope == "reported"
                or u.row.tier == evidence.Tier.NATIONAL_CHECK.value]
        if scope == "national":
            for u in used:
                evidence.require_national(evidence.Tier(u.row.tier), "a national cell")
        sat_scope = {c: {u.pupil_id for u in used if u.class_id == c} for c in classes} \
            if scope == "national" else {c: sel.sat.get(c, set()) for c in classes}
        # Class cells.
        for cid in sorted(classes, key=str):
            ci = classes[cid]
            rows = [u for u in used if u.class_id == cid]
            out.append(_cell("class", scope, ci.grade, cid, None, None, len(ci.roster),
                             len(sat_scope[cid]), rows, sel.integrity[cid], ci.teacher_ids))
            for sid in sorted({u.row.standard_id for u in rows}, key=str):
                out.append(_cell("class", scope, ci.grade, cid, None, sid, len(ci.roster),
                                 len(sat_scope[cid]), [u for u in rows if u.row.standard_id == sid],
                                 None, ci.teacher_ids))
        # Grade cells, all tracks and per track.
        for grade in sorted({c.grade for c in classes.values()}):
            gcs = [c for c in classes.values() if c.grade == grade]
            roster = {p for c in gcs for p in c.roster}
            sat = {p for c in gcs for p in sat_scope[c.class_id]}
            rows = [u for u in used if u.grade == grade]
            integ = _merge(sel.integrity[c.class_id] for c in gcs)
            for track in [None, *sorted({tracks[p] for p in roster if p in tracks})]:
                r_roster = roster if track is None else {p for p in roster
                                                         if tracks.get(p) == track}
                r_sat = sat & r_roster
                t_rows = rows if track is None else [u for u in rows if u.track == track]
                out.append(_cell("grade", scope, grade, None, track, None, len(r_roster),
                                 len(r_sat), t_rows, integ if track is None else None))
                for sid in sorted({u.row.standard_id for u in t_rows}, key=str):
                    out.append(_cell("grade", scope, grade, None, track, sid, len(r_roster),
                                     len(r_sat), [u for u in t_rows if u.row.standard_id == sid],
                                     None))
        # School cell.
        roster_all = {p for c in classes.values() for p in c.roster}
        sat_all = {p for c in classes for p in sat_scope[c]}
        out.append(_cell("school", scope, None, None, None, None, len(roster_all), len(sat_all),
                         used, _merge(sel.integrity.values())))
    return out
