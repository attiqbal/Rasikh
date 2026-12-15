"""Erasing pupils' data on time (run by the nightly privacy job, app/privacy/job.py).

- A pupil who left the school: erased once the school's `privacy.pupil_retention_days_after_
  leaving` has passed (default 90 days; Rasikh is not the school's record of the pupil).
- Consent withdrawn: erased at the next run.
- A real pupil whose parent never consented: erased 30 days after being added.
- Join requests that were refused, collected or expired: removed after 30 days (they hold a
  child's name).

Erasing a pupil deletes their sign-in account; rows keyed to it (roster, memberships, parent
links) go with it. The consent record is kept as evidence (no personal data in it beyond ids).
Every step is safe to repeat and returns counts only (invariant 8).
"""

from datetime import datetime, timedelta

from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session

from app.modules.admin_audit import service as audit
from app.modules.identity.models import User
from app.modules.schools import models
from app.modules.schools.settings import RETENTION_DAYS
from app.modules.schools.store import DbSettingStore, chain_for
from app.modules.tenancy.scopes import Level

PENDING_CONSENT_DAYS = 30
JOIN_REQUEST_KEEP_DAYS = 30


def _erase(db: Session, pupil: models.Pupil, why: str) -> None:
    db.execute(update(models.JoinRequest).where(models.JoinRequest.pupil_id == pupil.id)
               .values(pupil_id=None))
    db.execute(update(models.ExpectedPupil).where(models.ExpectedPupil.claimed_by == pupil.id)
               .values(claimed_by=None))
    audit.record(db, None, "pupil_erased", "schools_pupil", str(pupil.id), {"why": why})
    # B0: every table registered with contracts.privacy (rows without ON DELETE CASCADE that
    # would otherwise block the delete, and files in the bucket) goes first.
    from app.modules.privacy.engine import erase_pupil_data

    erase_pupil_data(db, pupil.id, reason=why)
    db.execute(delete(User).where(User.id == pupil.user_id))  # cascades to the pupil row


def purge_pupils(db: Session, at: datetime) -> dict[str, int]:
    store = DbSettingStore(db)
    days_for: dict[object, int] = {}
    out = {"left": 0, "consent_withdrawn": 0, "consent_never_given": 0, "join_requests": 0}
    candidates = db.scalars(select(models.Pupil).where(or_(
        models.Pupil.left_at.is_not(None),
        (models.Pupil.consent_status == "pending")
        & (models.Pupil.created_at < at - timedelta(days=PENDING_CONSENT_DAYS))))).all()
    for pupil in candidates:
        if pupil.consent_status == "withdrawn":
            _erase(db, pupil, "consent_withdrawn")
            out["consent_withdrawn"] += 1
        elif pupil.left_at is not None:
            org = pupil.organisation_id
            if org not in days_for:
                value = store.resolve(RETENTION_DAYS.key, chain_for(db, Level.SCHOOL, org)).value
                days_for[org] = int(value)
            if pupil.left_at < at - timedelta(days=days_for[org]):
                _erase(db, pupil, "left")
                out["left"] += 1
        else:
            _erase(db, pupil, "consent_never_given")
            out["consent_never_given"] += 1
    gone = db.execute(delete(models.JoinRequest).where(
        models.JoinRequest.created_at < at - timedelta(days=JOIN_REQUEST_KEEP_DAYS),
        or_(models.JoinRequest.status != "pending", models.JoinRequest.expires_at < at)))
    out["join_requests"] = int(getattr(gone, "rowcount", 0) or 0)
    db.flush()
    return out
