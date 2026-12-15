"""The breach register and its 72-hour clock (PDPPL Art. 14; NCSA breach notification
guideline; DATA-3). The runbook is docs/compliance/BREACH_RUNBOOK.md.

Rasikh is the processor for schools' pupil data: it tells each affected school (the controller)
without delay, and helps the school notify NCSA and families within 72 hours of becoming aware
when serious harm is likely. `overdue()` lists breaches whose deadline is near or past and that
are still missing a decision or a notice; the nightly job prints the count.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.admin_audit import service as audit
from app.modules.privacy.models import Breach

NOTICE_HOURS = 72
WARN_HOURS = 48


def open_breach(db: Session, *, actor_id: uuid.UUID, discovered_at: datetime, summary: str,
                data_categories: str, organisations: list[uuid.UUID], severity: str,
                people_affected: int | None = None) -> Breach:
    b = Breach(discovered_at=discovered_at, recorded_by=actor_id, summary=summary.strip(),
               data_categories=data_categories, organisations=[str(o) for o in organisations],
               severity=severity, people_affected=people_affected, status="open")
    db.add(b)
    db.flush()
    audit.record(db, actor_id, "privacy_breach_opened", "privacy_breach", str(b.id),
                 {"severity": severity})
    return b


def deadline(b: Breach) -> datetime:
    return b.discovered_at + timedelta(hours=NOTICE_HOURS)


def assess(db: Session, breach_id: uuid.UUID, *, actor_id: uuid.UUID,
           serious_harm_likely: bool, assessment: str) -> Breach:
    b = _get(db, breach_id)
    b.serious_harm_likely = serious_harm_likely
    b.assessment = assessment.strip()
    audit.record(db, actor_id, "privacy_breach_assessed", "privacy_breach", str(b.id),
                 {"serious_harm_likely": serious_harm_likely})
    db.flush()
    return b


def mark(db: Session, breach_id: uuid.UUID, *, actor_id: uuid.UUID, step: str,
         at: datetime | None = None, reference: str | None = None) -> Breach:
    """step: controllers_told, ncsa_notified, people_notified, contained, closed."""
    b = _get(db, breach_id)
    when = at or datetime.now(UTC)
    if step == "controllers_told":
        b.controllers_told_at = when
    elif step == "ncsa_notified":
        b.ncsa_notified_at, b.ncsa_reference = when, reference
    elif step == "people_notified":
        b.people_notified_at = when
    elif step == "contained":
        b.status = "contained"
    elif step == "closed":
        if b.serious_harm_likely is None:
            raise ValueError("assess the breach before closing it")
        b.status, b.closed_at = "closed", when
    else:
        raise ValueError(f"unknown step {step}")
    audit.record(db, actor_id, f"privacy_breach_{step}", "privacy_breach", str(b.id), None)
    db.flush()
    return b


def overdue(db: Session, at: datetime) -> list[dict[str, Any]]:
    """Open breaches within WARN_HOURS of discovery or past it that still lack a decision, the
    schools' notice, or (where serious harm is likely) the NCSA and family notices."""
    out = []
    for b in db.scalars(select(Breach).where(Breach.status != "closed")):
        missing = []
        if b.serious_harm_likely is None:
            missing.append("assessment")
        if b.controllers_told_at is None:
            missing.append("controllers_told")
        if b.serious_harm_likely:
            if b.ncsa_notified_at is None:
                missing.append("ncsa_notified")
            if b.people_notified_at is None:
                missing.append("people_notified")
        if missing and at >= b.discovered_at + timedelta(hours=WARN_HOURS):
            out.append({"breach": str(b.id), "deadline": deadline(b).isoformat(),
                        "past_deadline": at > deadline(b), "missing": missing})
    return out


def _get(db: Session, breach_id: uuid.UUID) -> Breach:
    b = db.get(Breach, breach_id)
    if b is None:
        raise ValueError("no such breach")
    return b
