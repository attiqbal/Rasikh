"""Read-only views of the loop's results for reports (WS5). Other modules read the loop through
these functions, never its tables (CLAUDE.md: each module owns its tables).

Everything here is per school (`organisation_id`, read through `scoped()`). Callers decide what
may be reported: rows carry their tier, the `reportable` flag and the provenance of every input,
and reports call `evidence.require_reported` before a row feeds a report (red-team C1).
"""

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.learning_loop import bands
from app.modules.learning_loop.models import (
    Answer,
    AnswerDetail,
    Attainment,
    FocusStandard,
    Form,
    Period,
    Sitting,
    TrackChange,
    Window,
)
from app.modules.tenancy.query import scoped

SCHOOL_TZ = ZoneInfo("Asia/Qatar")
CHECK_KINDS = ("diagnostic", "recheck", "check_in")


@dataclass(frozen=True)
class CheckSitting:
    """One pupil's sitting of a check (diagnostic, re-check or check-in) in a window."""

    sitting_id: UUID
    pupil_id: UUID
    class_id: UUID
    window_id: UUID
    kind: str
    tier: str
    status: str
    supervised: bool
    window_locked: bool
    started_at: datetime
    ended_at: datetime | None
    integrity: dict[str, Any]
    form_provenance: str
    profile_key: str
    item_times_ms: tuple[int, ...]  # answer times that were recorded, for median time per item


@dataclass(frozen=True)
class StandardRow:
    """A per-standard result of one check sitting, as WS4 stored it."""

    sitting_id: UUID
    pupil_id: UUID
    standard_id: UUID
    tier: str
    reportable: bool
    n: int
    correct: int
    excluded: int  # rapid guesses, not scored
    share: float | None
    lower: float | None
    upper: float | None
    band: int | None
    band_best: int | None
    band_worst: int | None
    below_minimum: bool
    low_n: bool
    method_version: str
    profile_key: str
    profile_provenance: str
    settings_fingerprint: str


@dataclass(frozen=True)
class PeriodInfo:
    school_year: int
    seq: int
    name_en: str
    name_ar: str
    starts_on: date
    ends_on: date


def periods(db: Session, organisation_id: UUID, school_year: int) -> list[PeriodInfo]:
    rows = db.scalars(scoped(select(Period).where(Period.school_year == school_year),
                             Period.organisation_id, {organisation_id}).order_by(Period.seq))
    return [PeriodInfo(r.school_year, r.seq, r.name_en, r.name_ar, r.starts_on, r.ends_on)
            for r in rows]


def _bounds(starts_on: date, ends_on: date) -> tuple[datetime, datetime]:
    """A period's dates as school-local instants: from the start of its first day to the end of
    its last."""
    return (datetime.combine(starts_on, time.min, SCHOOL_TZ),
            datetime.combine(ends_on, time.max, SCHOOL_TZ))


def check_sittings(db: Session, organisation_id: UUID, subject: str, starts_on: date,
                   ends_on: date, kinds: Collection[str] = CHECK_KINDS) -> list[CheckSitting]:
    """Check sittings in windows of `subject` that opened within the period, in a stable order
    (pupil, then start time)."""
    lo, hi = _bounds(starts_on, ends_on)
    stmt = scoped(
        select(Sitting, Window, Form)
        .join(Window, Window.id == Sitting.window_id)
        .join(Form, Form.id == Sitting.form_id)
        .where(Window.subject == subject, Window.opens_at >= lo, Window.opens_at <= hi,
               Window.deleted_at.is_(None), Sitting.kind.in_(list(kinds))),
        Sitting.organisation_id, {organisation_id})
    rows = db.execute(stmt.order_by(Sitting.pupil_id, Sitting.started_at, Sitting.id)).all()
    ids = [s.id for s, _, _ in rows]
    times: dict[UUID, list[int]] = {}
    if ids:
        trows = db.execute(
            select(Answer.sitting_id, AnswerDetail.time_ms)
            .join(AnswerDetail, (AnswerDetail.answer_id == Answer.id)
                  & (AnswerDetail.answer_source == "loop"))
            .where(Answer.sitting_id.in_(ids), AnswerDetail.time_ms.is_not(None))).all()
        for sid, ms in trows:
            if ms is not None:
                times.setdefault(sid, []).append(int(ms))
    return [CheckSitting(
        s.id, s.pupil_id, s.class_id, w.id, s.kind, s.tier, s.status, w.supervised, w.locked,
        s.started_at, s.ended_at, dict(s.integrity or {}), f.provenance, w.measurement_profile,
        tuple(sorted(times.get(s.id, ())))) for s, w, f in rows]


def standard_rows(db: Session, organisation_id: UUID,
                  sitting_ids: Collection[UUID]) -> list[StandardRow]:
    if not sitting_ids:
        return []
    stmt = scoped(select(Attainment).where(Attainment.sitting_id.in_(list(sitting_ids))),
                  Attainment.organisation_id, {organisation_id})
    out = []
    for r in db.scalars(stmt.order_by(Attainment.pupil_id, Attainment.standard_id)):
        prov = bands.PROFILES[r.profile_key].provenance.value if r.profile_key in bands.PROFILES \
            else "placeholder"
        out.append(StandardRow(
            r.sitting_id, r.pupil_id, r.standard_id, r.tier, r.reportable, r.n, r.correct,
            r.excluded, r.share, r.lower, r.upper, r.band, r.band_best, r.band_worst,
            r.below_minimum, r.low_n, r.method_version, r.profile_key, prov,
            r.settings_fingerprint))
    return out


def practice_days(db: Session, organisation_id: UUID, pupil_ids: Collection[UUID],
                  since: datetime) -> dict[UUID, list[date]]:
    """For each pupil, the school-local days with a practice session since `since`. A support
    signal for the school's own team only: practice is never reported evidence."""
    if not pupil_ids:
        return {}
    stmt = scoped(select(Sitting.pupil_id, Sitting.started_at)
                  .where(Sitting.pupil_id.in_(list(pupil_ids)), Sitting.kind == "practice",
                         Sitting.started_at >= since),
                  Sitting.organisation_id, {organisation_id})
    out: dict[UUID, set[date]] = {p: set() for p in pupil_ids}
    for pid, at in db.execute(stmt).all():
        out[pid].add(at.astimezone(SCHOOL_TZ).date())
    return {p: sorted(days) for p, days in out.items()}


@dataclass(frozen=True)
class FocusInfo:
    pupil_id: UUID
    standard_id: UUID
    status: str  # active, met, removed
    set_by: str
    from_sitting_id: UUID | None


def focus(db: Session, organisation_id: UUID, pupil_ids: Collection[UUID]) -> list[FocusInfo]:
    """Focus standards (active and met) of these pupils: the catch-up part of the loop."""
    if not pupil_ids:
        return []
    stmt = scoped(select(FocusStandard).where(FocusStandard.pupil_id.in_(list(pupil_ids)),
                                              FocusStandard.status.in_(("active", "met"))),
                  FocusStandard.organisation_id, {organisation_id})
    return [FocusInfo(f.pupil_id, f.standard_id, f.status, f.set_by, f.from_sitting_id)
            for f in db.scalars(stmt.order_by(FocusStandard.pupil_id, FocusStandard.position))]


def current_tracks(db: Session, organisation_id: UUID, pupil_ids: Sequence[UUID],
                   subject: str) -> dict[UUID, str]:
    """Each pupil's latest track in `subject` (pupils with none are left out)."""
    if not pupil_ids:
        return {}
    stmt = scoped(select(TrackChange).where(TrackChange.pupil_id.in_(list(pupil_ids)),
                                            TrackChange.subject == subject),
                  TrackChange.organisation_id, {organisation_id})
    out: dict[UUID, str] = {}
    for t in db.scalars(stmt.order_by(TrackChange.set_at, TrackChange.id)):
        out[t.pupil_id] = t.track
    return out


@dataclass(frozen=True)
class SittingOwner:
    sitting_id: UUID
    organisation_id: UUID
    class_id: UUID
    pupil_id: UUID
    kind: str


def sitting_owner(db: Session, sitting_id: UUID) -> SittingOwner | None:
    s = db.get(Sitting, sitting_id)
    return SittingOwner(s.id, s.organisation_id, s.class_id, s.pupil_id, s.kind) if s else None
