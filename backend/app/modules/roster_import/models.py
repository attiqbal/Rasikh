"""roster_import tables (B4, migration r0017).

- `roster_import_runs`: one upload and what became of it. Counts and problem codes only (file,
  row number, code), never names or emails, so the run log can be kept as an audit record.
- `roster_import_links`: which Rasikh class, pupil, teacher or guardian a OneRoster sourcedId
  became, so importing next term's file updates rather than duplicates.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Uuid, delete, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data


class ImportRun(Base):
    __tablename__ = "roster_import_runs"
    __table_args__ = (
        CheckConstraint("status in ('previewed','applied','failed','expired')", name="status"),
        CheckConstraint("source in ('oneroster_1_2_csv')", name="source"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    started_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    source: Mapped[str] = mapped_column(String(24), default="oneroster_1_2_csv",
                                        server_default="oneroster_1_2_csv")
    school_sourced_id: Mapped[str] = mapped_column(String(255))
    default_year: Mapped[str] = mapped_column(String(9))
    file_sha256: Mapped[str] = mapped_column(String(64))
    # The uploaded zip in the file store (B0), deleted once applied; at most 7 days.
    file_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(10))
    counts: Mapped[dict[str, Any]] = mapped_column(JSONB)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    issues: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    applied_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class ImportLink(Base):
    __tablename__ = "roster_import_links"
    __table_args__ = (
        CheckConstraint("kind in ('class','pupil','teacher','guardian')", name="kind"),
    )

    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(10), primary_key=True)
    sourced_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    # schools_classes.id, schools_pupils.id, or identity_users.id for teachers and guardians.
    target_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    first_run_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("roster_import_runs.id"))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


# PDPPL export and erase (B0 contract). Only pupil links point at a pupil; runs hold counts and
# problem codes, no personal data. Teacher and guardian links point at accounts, which identity
# erases with the account (foreign keys are not used for target_id, so erase deletes them here).
def _pupil_links(db: Session, pupil_id: uuid.UUID) -> list[dict[str, Any]]:
    return [{"source": "OneRoster import", "sourced_id": r.sourced_id,
             "linked_at": r.created_at.isoformat()}
            for r in db.scalars(select(ImportLink).where(ImportLink.kind == "pupil",
                                                         ImportLink.target_id == pupil_id))]


def _erase_pupil_links(db: Session, pupil_id: uuid.UUID) -> int:
    res = db.execute(delete(ImportLink).where(ImportLink.kind == "pupil",
                                              ImportLink.target_id == pupil_id))
    return int(getattr(res, "rowcount", 0) or 0)


register_personal_data("roster_import_links", "target_id", _pupil_links, _erase_pupil_links)
classify("roster_import_runs", Classification.C1,
         "counts and problem codes only, no personal data; kept as the school's audit record "
         "(the uploaded zip itself: file store, at most 7 days, deleted when applied)")
classify("roster_import_links", Classification.C3,
         "maps a school system's ids to pupils and staff; pupil links erased with the pupil, "
         "the rest kept while the school uses Rasikh")
