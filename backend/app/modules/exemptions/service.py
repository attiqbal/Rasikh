"""Exemptions service (B2): record, withdraw and read pupils' compulsory-subject exemptions.

Rules this service keeps (each has a test):
- Only the school's leaders and admins record or withdraw an exemption, for their own pupils.
- No reason is ever stored or accepted (PDPPL Article 16); only subject, school year, ministry
  reference, decision date and optionally the decision letter (B0 file store, tagged with the
  pupil so PDPPL export and erase find it).
- One active exemption per pupil, subject and school year. Recording is idempotent.
- A class's staff see which of their pupils are exempt (subject only, no reference); pupils,
  parents and authority accounts see nothing here.
"""

import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts.files import FileError, FileScope, file_store
from app.modules.contracts.privacy import log_access
from app.modules.exemptions.models import SUBJECTS, SubjectExemption
from app.modules.library.access import Access, Forbidden, NotFound, Refused
from app.modules.library.ports import Directory
from app.modules.tenancy.query import scoped

YEAR = re.compile(r"^(\d{4})-(\d{4})$")
REFERENCE = re.compile(r"^[\w\-/. ]{1,64}$", re.UNICODE)
DOCUMENT_TYPES = frozenset({"application/pdf", "image/png", "image/jpeg"})
FILE_PURPOSE = "b2.exemption_decision"

__all__ = ["ExemptionsService", "Forbidden", "NotFound", "Refused", "school_year_of"]


def school_year_of(d: date) -> str:
    """Qatar's school year starts in late August: from 1 August a date is in year Y-(Y+1)."""
    start = d.year if d.month >= 8 else d.year - 1
    return f"{start}-{start + 1}"


def _check_year(y: str) -> str:
    m = YEAR.match(y)
    if not m or int(m.group(2)) != int(m.group(1)) + 1:
        raise Refused("a school year is written like 2026-2027")
    return y


@dataclass
class ExemptionsService:
    db: Session
    directory: Directory

    @property
    def access(self) -> Access:
        return Access(self.directory)

    def _leader_for_pupil(self, actor_id: UUID, pupil_id: UUID) -> UUID:
        org = self.directory.pupil_school(pupil_id)
        if org is None or not self.access.is_staff(actor_id, org):
            raise NotFound("pupil")
        if not self.access.is_leader(actor_id, org):
            raise Forbidden("only school leaders and admins record exemptions")
        return org

    def record(self, actor_id: UUID, pupil_id: UUID, *, subject: str, academic_year: str,
               client_key: str, ministry_reference: str | None = None,
               decided_on: date | None = None, document: tuple[str, str, bytes] | None = None
               ) -> SubjectExemption:
        org = self._leader_for_pupil(actor_id, pupil_id)
        old = self.db.scalar(select(SubjectExemption).where(
            SubjectExemption.organisation_id == org, SubjectExemption.client_key == client_key))
        if old is not None:
            if old.pupil_id != pupil_id or old.subject != subject:
                raise Refused("this request key was already used")
            return old
        if subject not in SUBJECTS:
            raise Refused("exemptions cover Arabic, Islamic education and Qatar History and "
                          "Citizenship only")
        _check_year(academic_year)
        if ministry_reference is not None and not REFERENCE.match(ministry_reference):
            raise Refused("the ministry reference is up to 64 letters, digits and - / .",
                          "reference")
        active = self.db.scalar(select(SubjectExemption).where(
            SubjectExemption.pupil_id == pupil_id, SubjectExemption.subject == subject,
            SubjectExemption.academic_year == academic_year,
            SubjectExemption.status == "granted"))
        if active is not None:
            raise Refused("this pupil already has this exemption for that school year",
                          "already_exempt")
        file_id = None
        if document is not None:
            name, content_type, data = document
            if content_type not in DOCUMENT_TYPES:
                raise Refused("the decision letter is a PDF or an image")
            try:
                file_id = file_store(self.db).put(
                    organisation_id=org, owner_id=actor_id, filename=name[:255] or "decision",
                    content_type=content_type, data=data, scope=FileScope.PRIVATE,
                    purpose=FILE_PURPOSE, pupil_id=pupil_id).id
            except FileError as e:
                raise Refused(str(e)) from None
        row = SubjectExemption(organisation_id=org, pupil_id=pupil_id, subject=subject,
                               academic_year=academic_year,
                               ministry_reference=ministry_reference, decided_on=decided_on,
                               document_file_id=file_id, client_key=client_key,
                               recorded_by=actor_id)
        self.db.add(row)
        self.db.flush()
        return row

    def withdraw(self, actor_id: UUID, exemption_id: UUID, now: datetime) -> SubjectExemption:
        row = self.db.get(SubjectExemption, exemption_id)
        if row is None:
            raise NotFound("exemption")
        self._leader_for_pupil(actor_id, row.pupil_id)
        if row.status == "granted":
            row.status, row.withdrawn_by, row.withdrawn_at = "withdrawn", actor_id, now
            self.db.flush()
        return row

    def for_school(self, actor_id: UUID, organisation_id: UUID,
                   academic_year: str) -> list[SubjectExemption]:
        """Leaders' and admins' list for a school year, with references."""
        if not self.access.is_leader(actor_id, organisation_id):
            raise Forbidden("only school leaders and admins see the exemptions list")
        rows = list(self.db.scalars(scoped(
            select(SubjectExemption), SubjectExemption.organisation_id, {organisation_id})
            .where(SubjectExemption.academic_year == _check_year(academic_year))
            .order_by(SubjectExemption.subject, SubjectExemption.recorded_at)))
        log_access(self.db, viewer_id=actor_id, pupil_ids=[r.pupil_id for r in rows],
                   what="b2.exemptions.school_list", organisation_id=organisation_id)
        return rows

    def decision_url(self, actor_id: UUID, exemption_id: UUID) -> str:
        row = self.db.get(SubjectExemption, exemption_id)
        if row is None or row.document_file_id is None:
            raise NotFound("document")
        self._leader_for_pupil(actor_id, row.pupil_id)
        return file_store(self.db).get_signed_url(row.document_file_id,
                                                  organisation_id=row.organisation_id)

    # ---- for teachers and other modules ----------------------------------------------------

    def exempt_pupils(self, class_id: UUID, subject: str, academic_year: str) -> set[UUID]:
        """Internal: pupils on the class roster exempt from `subject` that school year."""
        roster = list(self.directory.pupils_in(class_id))
        if not roster:
            return set()
        return set(self.db.scalars(select(SubjectExemption.pupil_id).where(
            SubjectExemption.pupil_id.in_(roster), SubjectExemption.subject == subject,
            SubjectExemption.academic_year == academic_year,
            SubjectExemption.status == "granted")))

    def is_exempt(self, pupil_id: UUID, subject: str, academic_year: str) -> bool:
        return self.db.scalar(select(SubjectExemption.id).where(
            SubjectExemption.pupil_id == pupil_id, SubjectExemption.subject == subject,
            SubjectExemption.academic_year == academic_year,
            SubjectExemption.status == "granted")) is not None

    def class_view(self, actor_id: UUID, class_id: UUID,
                   academic_year: str) -> list[dict[str, str]]:
        """A class's staff: which of their pupils are exempt from which subject."""
        c = self.access.require_class_staff(actor_id, class_id)
        _check_year(academic_year)
        out = []
        seen: list[UUID] = []
        for subject in SUBJECTS:
            pupils = sorted(self.exempt_pupils(class_id, subject, academic_year))
            seen += pupils
            out += [{"pupil_id": str(p), "subject": subject} for p in pupils]
        log_access(self.db, viewer_id=actor_id, pupil_ids=seen,
                   what="b2.exemptions.class_view", organisation_id=c.organisation_id,
                   object_id=class_id)
        return out


def exemption_json(r: SubjectExemption) -> dict[str, Any]:
    return {"id": str(r.id), "pupil_id": str(r.pupil_id), "subject": r.subject,
            "academic_year": r.academic_year, "ministry_reference": r.ministry_reference,
            "decided_on": r.decided_on.isoformat() if r.decided_on else None,
            "has_document": r.document_file_id is not None, "status": r.status,
            "recorded_at": r.recorded_at.isoformat() if r.recorded_at else None,
            "withdrawn_at": r.withdrawn_at.isoformat() if r.withdrawn_at else None}
