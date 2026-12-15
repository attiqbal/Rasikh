"""privacy: job log (C2, kept 3 years), permits (C1, kept while valid plus 5 years), breach
register (C3, kept 5 years). None of them holds a pupil's name or words."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk


class PrivacyJob(Base):
    """One export or erase of a person's data: what ran, for whom (ids only), and the counts."""

    __tablename__ = "privacy_jobs"
    __table_args__ = (
        CheckConstraint("kind in ('export','erase')", name="kind"),
        CheckConstraint("subject_kind in ('pupil','user')", name="subject_kind"),
        CheckConstraint("status in ('done','failed')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    kind: Mapped[str] = mapped_column(String(8))
    subject_kind: Mapped[str] = mapped_column(String(8))
    subject_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)  # no FK: outlives it
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)  # None = the nightly job
    reason: Mapped[str] = mapped_column(String(40))  # "parent_request", "consent_withdrawn"
    status: Mapped[str] = mapped_column(String(8))
    counts: Mapped[dict[str, Any]] = mapped_column(JSONB)  # rows per table
    at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class SpecialNaturePermit(Base):
    """The competent department's (NCSA) permission to process special-nature personal data,
    children's data included (PDPPL Art. 16). No real pupil is enrolled in a school that no
    valid permit covers. A permit covers the whole platform (no authority, no organisation),
    one authority's schools, or one school."""

    __tablename__ = "privacy_permits"
    __table_args__ = (
        CheckConstraint("not (authority_id is not null and organisation_id is not null)",
                        name="one_scope"),
        CheckConstraint("expires_on is null or expires_on > granted_on", name="dates"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    authority_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("schools_authorities.id"), index=True)
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    reference: Mapped[str] = mapped_column(String(80))  # the NCSA reference number
    holder: Mapped[str] = mapped_column(String(200))  # the controller named on the permit
    categories: Mapped[str] = mapped_column(String(200))  # e.g. "children's data"
    granted_on: Mapped[date] = mapped_column(Date)
    expires_on: Mapped[date | None] = mapped_column(Date)
    document_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("files_objects.id", ondelete="SET NULL"))
    recorded_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    recorded_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_reason: Mapped[str | None] = mapped_column(Text)


class Breach(Base):
    """The breach register (PDPPL Art. 14; NCSA breach notification guideline). Every suspected
    breach is logged, even when no notice is due, with the decision and its reason."""

    __tablename__ = "privacy_breaches"
    __table_args__ = (
        CheckConstraint("severity in ('low','medium','high')", name="severity"),
        CheckConstraint("status in ('open','contained','closed')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recorded_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    summary: Mapped[str] = mapped_column(Text)  # what happened, no personal data
    data_categories: Mapped[str] = mapped_column(String(200))
    organisations: Mapped[list[Any]] = mapped_column(JSONB)  # affected school ids
    people_affected: Mapped[int | None] = mapped_column()
    severity: Mapped[str] = mapped_column(String(8))
    serious_harm_likely: Mapped[bool | None] = mapped_column()  # None = not yet assessed
    assessment: Mapped[str | None] = mapped_column(Text)  # why notice is or is not due
    containment: Mapped[str | None] = mapped_column(Text)
    controllers_told_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ncsa_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ncsa_reference: Mapped[str | None] = mapped_column(String(80))
    people_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(10), default="open")
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lessons: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
