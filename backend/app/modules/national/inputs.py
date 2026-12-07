"""What leaves a school for the national view, and nothing more.

A school sends one `SchoolInput` per period: its reference data (region, curriculum, school type,
voucher), the measurement it used, and aggregate figures from its WS5 snapshot cells with
`tier_scope = 'national'`, the results of locked, supervised national check-ins only. Per-pupil
rows (`reports_snapshot_pupils`), support plans, welfare and wellbeing data are never read here;
`tests/test_national_rules.py` fails if this package names them.
"""

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.reports.models import Snapshot, SnapshotCell

INTEGRITY_KEYS = ("unsupervised_sittings", "not_finished", "flagged_sittings", "retakes",
                  "left_class", "rapid_guesses_not_scored")


@dataclass(frozen=True)
class GroupFigure:
    """One aggregate from a school: all grades (`grade` None, the school cell) or one grade,
    all tracks (`track` None) or one, all standards pooled (`standard_id` None) or one."""

    grade: int | None
    track: str | None
    standard_id: UUID | None
    roster: int
    sat: int
    pupils: int  # pupils with a result
    mean_share: float | None
    lower: float | None
    upper: float | None
    below_minimum: int
    below_lower: float | None
    below_upper: float | None
    integrity: Mapping[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class SchoolInput:
    organisation_id: UUID
    snapshot_id: UUID | None  # None for generated schools
    region_id: UUID | None
    curriculum_type: str | None
    school_type: str | None
    voucher: bool | None
    profile_keys: tuple[str, ...]
    locally_configured: tuple[str, ...]
    figures: tuple[GroupFigure, ...]


@dataclass(frozen=True)
class Period:
    school_year: int
    seq: int
    name_en: str
    name_ar: str


def integrity_counts(raw: Mapping[str, Any]) -> dict[str, int]:
    """The integrity counts that travel with a figure (design: "integrity data travels with
    every figure"). Timing medians cannot be pooled, so they stay in the school."""
    out = {k: int(raw.get(k) or 0) for k in INTEGRITY_KEYS}
    out["excluded_by_school"] = sum(int(v) for v in (raw.get("excluded_by_school") or {}).values())
    return out


def _figure(c: Any) -> GroupFigure:
    return GroupFigure(
        grade=c.grade, track=c.track, standard_id=c.standard_id, roster=c.roster, sat=c.sat,
        pupils=c.pupils_with_result, mean_share=c.mean_share, lower=c.lower, upper=c.upper,
        below_minimum=c.below_minimum, below_lower=c.below_lower, below_upper=c.below_upper,
        integrity=integrity_counts(c.integrity) if c.track is None and c.standard_id is None
        else {})


def snapshot_inputs(db: Session, organisation_ids: Iterable[UUID], *, subject: str,
                    school_year: int, period_seq: int
                    ) -> tuple[list[SchoolInput], Counter[str], Period | None]:
    """Each school's latest reported snapshot for the period, national-scope cells only.

    Returns the inputs, why schools were left out (counts only), and the period's names."""
    left_out: Counter[str] = Counter()
    inputs: list[SchoolInput] = []
    period: Period | None = None
    for org in sorted(set(organisation_ids), key=str):
        snap = db.scalar(select(Snapshot).where(
            Snapshot.organisation_id == org, Snapshot.subject == subject,
            Snapshot.school_year == school_year, Snapshot.period_seq == period_seq,
            Snapshot.evidence == "reported").order_by(Snapshot.version.desc()).limit(1))
        if snap is None:
            left_out["no_reported_snapshot"] += 1
            continue
        period = period or Period(school_year, period_seq, snap.period_name_en,
                                  snap.period_name_ar)
        # Aggregates only, and only the national tier. Class cells stay in the school too:
        # nobody above a school sees a class or a teacher.
        cells = db.execute(select(
            SnapshotCell.grade, SnapshotCell.track, SnapshotCell.standard_id, SnapshotCell.roster,
            SnapshotCell.sat, SnapshotCell.pupils_with_result, SnapshotCell.mean_share,
            SnapshotCell.lower, SnapshotCell.upper, SnapshotCell.below_minimum,
            SnapshotCell.below_lower, SnapshotCell.below_upper, SnapshotCell.integrity,
        ).where(SnapshotCell.snapshot_id == snap.id, SnapshotCell.tier_scope == "national",
                SnapshotCell.level.in_(("school", "grade")),
                SnapshotCell.organisation_id == org)).all()
        figures = tuple(_figure(c) for c in cells)
        school = next((f for f in figures if f.grade is None), None)
        if school is None or school.pupils == 0:
            left_out["no_national_check"] += 1
            continue
        ref = snap.school or {}
        region = ref.get("region_id")
        inputs.append(SchoolInput(
            organisation_id=org, snapshot_id=snap.id,
            region_id=UUID(region) if region else None,
            curriculum_type=ref.get("curriculum_type"), school_type=ref.get("school_type"),
            voucher=ref.get("voucher"), profile_keys=tuple(snap.profile_keys or ()),
            locally_configured=tuple(snap.locally_configured or ()), figures=figures))
    return inputs, left_out, period
