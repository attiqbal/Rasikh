"""readiness-v1: Grade 11-12 readiness guidance from supervised checks. Deterministic, versioned
(invariants 1 and 3), no AI, no prediction.

For each standard of the pupil's grades and track in one subject, the latest supervised check
result decides its status:
- secure: enough answers, not below the minimum, and better than the band profile's focus band
- working_towards: below the minimum, or in a focus band
- too_few_answers: checked, but with fewer answers than the attainment method needs
- not_checked: no supervised check has covered it

The subject's guidance describes the standards checked, never the pupil:
- not_enough_evidence: fewer than `min_checked_percent` of the standards have a clear result
- secure_so_far: every clearly checked standard is secure
- mostly_secure: at most a quarter of the clearly checked standards are being worked on
- needs_support: more than that

There is no percentage, score or estimate of a certificate result anywhere in the output, and
the guidance is never compared with a university bar.
"""

import hashlib
import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from app.modules.learning_loop import bands, evidence

METHOD_VERSION = "readiness-v1"
MOSTLY_SECURE_SHARE = (1, 4)  # at most 1 in 4 clearly checked standards being worked on


class Status(StrEnum):
    SECURE = "secure"
    WORKING_TOWARDS = "working_towards"
    TOO_FEW_ANSWERS = "too_few_answers"
    NOT_CHECKED = "not_checked"


class Guidance(StrEnum):
    NOT_ENOUGH_EVIDENCE = "not_enough_evidence"
    SECURE_SO_FAR = "secure_so_far"
    MOSTLY_SECURE = "mostly_secure"
    NEEDS_SUPPORT = "needs_support"


@dataclass(frozen=True)
class ScopeStandard:
    id: UUID
    code: str
    grade: int
    weight: float | None = None


@dataclass(frozen=True)
class Checked:
    """One per-standard result of a finished supervised check (from WS4's check results)."""

    standard_id: UUID
    sitting_id: UUID
    ended_at: datetime
    tier: str
    band: int | None
    below_minimum: bool
    low_n: bool
    profile_key: str


@dataclass(frozen=True)
class StandardStatus:
    standard_id: UUID
    code: str
    grade: int
    status: Status
    band: int | None
    checked_at: datetime | None


@dataclass(frozen=True)
class SubjectReadiness:
    subject: str
    grades: tuple[int, ...]
    stream: str | None
    standards: tuple[StandardStatus, ...]
    counts: dict[str, int]
    guidance: Guidance
    next_steps: tuple[dict[str, Any], ...]
    profile_keys: tuple[str, ...]
    evidence_key: str
    method_version: str = METHOD_VERSION


def _status(r: Checked, profile: bands.BandProfile) -> Status:
    if r.low_n or r.band is None:
        return Status.TOO_FEW_ANSWERS
    if r.below_minimum or r.band >= profile.focus_from_band:
        return Status.WORKING_TOWARDS
    return Status.SECURE


def guidance(counts: dict[str, int], total: int, min_checked_percent: int) -> Guidance:
    secure, working = counts[Status.SECURE], counts[Status.WORKING_TOWARDS]
    clear = secure + working
    if total == 0 or clear * 100 < min_checked_percent * total:
        return Guidance.NOT_ENOUGH_EVIDENCE
    if working == 0:
        return Guidance.SECURE_SO_FAR
    num, den = MOSTLY_SECURE_SHARE
    if working * den <= clear * num:
        return Guidance.MOSTLY_SECURE
    return Guidance.NEEDS_SUPPORT


def assess(subject: str, grades: Sequence[int], stream: str | None,
           scope: Iterable[ScopeStandard], results: Iterable[Checked],
           profile: bands.BandProfile, *, min_checked_percent: int,
           next_step_count: int = 3) -> SubjectReadiness:
    """readiness-v1 for one pupil in one subject. `results` must come from supervised checks;
    a practice result raises (`evidence.require_reported`)."""
    in_scope = sorted(scope, key=lambda s: (s.grade, s.code))
    ids = {s.id for s in in_scope}
    latest: dict[UUID, Checked] = {}
    for r in sorted(results, key=lambda r: (r.ended_at, str(r.sitting_id))):
        evidence.require_reported(evidence.Tier(r.tier), "readiness guidance")
        if r.standard_id in ids:
            latest[r.standard_id] = r
    rows: list[StandardStatus] = []
    for s in in_scope:
        last = latest.get(s.id)
        if last is None:
            rows.append(StandardStatus(s.id, s.code, s.grade, Status.NOT_CHECKED, None, None))
        else:
            rows.append(StandardStatus(s.id, s.code, s.grade, _status(last, profile),
                                       last.band, last.ended_at))
    counts = {st.value: 0 for st in Status}
    for row in rows:
        counts[row.status.value] += 1
    weight = {s.id: s.weight or 0.0 for s in in_scope}
    working = sorted((r for r in rows if r.status is Status.WORKING_TOWARDS),
                     key=lambda r: (-(r.band or 0), -weight[r.standard_id], r.grade, r.code))
    unchecked = sorted((r for r in rows if r.status in (Status.NOT_CHECKED,
                                                         Status.TOO_FEW_ANSWERS)),
                       key=lambda r: (-weight[r.standard_id], r.grade, r.code))
    steps = [{"standard_id": str(r.standard_id), "code": r.code, "grade": r.grade,
              "why": "working_towards" if r.status is Status.WORKING_TOWARDS else "plan_a_check"}
             for r in [*working, *unchecked][:next_step_count]]
    used = sorted((str(r.standard_id), str(r.sitting_id), r.band, r.low_n, r.below_minimum,
                   r.profile_key) for r in latest.values())
    key = hashlib.sha256(json.dumps(
        [subject, list(grades), stream, sorted(str(i) for i in ids), used, profile.key,
         min_checked_percent, next_step_count], default=str).encode()).hexdigest()
    return SubjectReadiness(
        subject=subject, grades=tuple(grades), stream=stream, standards=tuple(rows),
        counts=counts, guidance=guidance(counts, len(rows), min_checked_percent),
        next_steps=tuple(steps),
        profile_keys=tuple(sorted({r.profile_key for r in latest.values()})),
        evidence_key=key)
