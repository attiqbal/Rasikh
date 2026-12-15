"""The NCSA special-nature permit gate (PDPPL Art. 16; DATA-1).

Children's data is special-nature personal data: it may be processed only after the competent
department's permission. This is a legal duty, not a setting (policy NEVER: "legal_privacy"),
so it is a hard gate in code: no real pupil can be added to a school, and no real pupil can sign
in, unless a recorded, unexpired and unrevoked permit covers the school. Generated (demo)
pupils need none. Only Rasikh staff record or revoke a permit, with an audit entry.
"""

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.admin_audit import service as audit
from app.modules.privacy.models import SpecialNaturePermit


class PermitError(ValueError):
    pass


def covering(db: Session, organisation_id: uuid.UUID, nation_id: uuid.UUID,
             region_id: uuid.UUID | None, on: date | None = None
             ) -> SpecialNaturePermit | None:
    """The valid permit that covers this school, if any (platform, its authority, or itself)."""
    day = on or datetime.now(UTC).date()
    authorities = [nation_id] + ([region_id] if region_id else [])
    return db.scalar(select(SpecialNaturePermit).where(
        SpecialNaturePermit.revoked_at.is_(None),
        SpecialNaturePermit.granted_on <= day,
        or_(SpecialNaturePermit.expires_on.is_(None), SpecialNaturePermit.expires_on >= day),
        or_(
            (SpecialNaturePermit.authority_id.is_(None))
            & (SpecialNaturePermit.organisation_id.is_(None)),
            SpecialNaturePermit.authority_id.in_(authorities),
            SpecialNaturePermit.organisation_id == organisation_id,
        )).order_by(SpecialNaturePermit.granted_on.desc()).limit(1))


def record(db: Session, *, actor_id: uuid.UUID, reference: str, holder: str, categories: str,
           granted_on: date, expires_on: date | None = None,
           authority_id: uuid.UUID | None = None, organisation_id: uuid.UUID | None = None,
           document_file_id: uuid.UUID | None = None) -> SpecialNaturePermit:
    if authority_id and organisation_id:
        raise PermitError("a permit covers the platform, one authority or one school")
    if not reference.strip() or not holder.strip():
        raise PermitError("the permit reference and holder are required")
    if expires_on is not None and expires_on <= granted_on:
        raise PermitError("the permit must expire after it is granted")
    permit = SpecialNaturePermit(
        reference=reference.strip(), holder=holder.strip(), categories=categories.strip(),
        granted_on=granted_on, expires_on=expires_on, authority_id=authority_id,
        organisation_id=organisation_id, document_file_id=document_file_id,
        recorded_by=actor_id)
    db.add(permit)
    db.flush()
    audit.record(db, actor_id, "privacy_permit_recorded", "privacy_permit", str(permit.id),
                 {"reference": permit.reference})
    return permit


def revoke(db: Session, permit_id: uuid.UUID, *, actor_id: uuid.UUID, reason: str) -> bool:
    permit = db.get(SpecialNaturePermit, permit_id)
    if permit is None:
        raise PermitError("no such permit")
    if permit.revoked_at is not None:
        return False
    permit.revoked_at = datetime.now(UTC)
    permit.revoked_reason = reason.strip()[:500] or "revoked"
    audit.record(db, actor_id, "privacy_permit_revoked", "privacy_permit", str(permit.id),
                 None)
    db.flush()
    return True
