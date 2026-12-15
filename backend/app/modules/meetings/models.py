"""meetings tables (migration r0021, shared with `continuity`). School-owned rows carry
`organisation_id` and are read through `tenancy.query.scoped()`.

No table holds a provider secret: a connection names its secret by reference (credentials.py).
Provider participant names are kept only for rows the roster could not match, and are cleared
when the teacher confirms attendance.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

USERS = "identity_users.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"
PROVIDERS = "provider in ('zoom','teams','meet','manual')"
LABEL_MAX = 80
RETENTION_DAYS = 90
UNMATCHED_DAYS = 14



class Connection(Base):
    """A school's link to one video provider. Only school admins create or revoke it, and only
    after recording the provider's processor terms (PDPPL processor duties, acceptance line
    DATA-5) and where the provider keeps meeting data (cross-border transfer, PDPPL Article 15)."""

    __tablename__ = "meetings_connections"
    __table_args__ = (
        UniqueConstraint("organisation_id", "provider", name="uq_meetings_connections_org"),
        CheckConstraint(PROVIDERS, name="provider"),
        CheckConstraint("status in ('active','revoked')", name="status"),
        CheckConstraint("provider = 'manual' or credential_ref is not null", name="credential"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    provider: Mapped[str] = mapped_column(String(12))
    credential_ref: Mapped[str | None] = mapped_column(String(48))
    processor_terms: Mapped[str] = mapped_column(String(300))  # the DPA's title or link, version
    terms_recorded_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    terms_recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    data_region: Mapped[str] = mapped_column(String(60))  # where the provider stores meeting data
    status: Mapped[str] = mapped_column(String(8), default="active", server_default="active")
    connected_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class HostAccount(Base):
    """The provider account a teacher hosts from, when it is not their Rasikh email."""

    __tablename__ = "meetings_host_accounts"
    __table_args__ = (
        UniqueConstraint("organisation_id", "person_id", "provider",
                         name="uq_meetings_host_accounts_person"),
        CheckConstraint(PROVIDERS, name="provider"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    person_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    provider: Mapped[str] = mapped_column(String(12))
    host_account: Mapped[str] = mapped_column(String(200))


class Meeting(Base):
    """A live lesson for one class at one provider."""

    __tablename__ = "meetings_meetings"
    __table_args__ = (
        UniqueConstraint("class_id", "client_key", name="uq_meetings_meetings_key"),
        CheckConstraint(PROVIDERS, name="provider"),
        CheckConstraint("status in ('scheduled','cancelled')", name="status"),
        CheckConstraint("ends_at > starts_at", name="times"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    provider: Mapped[str] = mapped_column(String(12))
    connection_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("meetings_connections.id"))
    external_id: Mapped[str] = mapped_column(String(500))
    join_url: Mapped[str] = mapped_column(String(500))
    title: Mapped[str] = mapped_column(String(200))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    record_to_cloud: Mapped[bool] = mapped_column(Boolean, default=False,
                                                  server_default="false")
    status: Mapped[str] = mapped_column(String(10), default="scheduled",
                                        server_default="scheduled")
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JoinClick(Base):
    """A pupil opened the lesson through Rasikh. Server time only (invariant 5)."""

    __tablename__ = "meetings_join_clicks"
    __table_args__ = (
        UniqueConstraint("meeting_id", "pupil_id", name="uq_meetings_join_clicks_pupil"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    meeting_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("meetings_meetings.id"),
                                                  index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    first_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    clicks: Mapped[int] = mapped_column(SmallInteger, default=1)


class AttendanceLine(Base):
    """One line of a meeting's attendance: proposed by reconciliation, final when a teacher
    confirms it. Unmatched provider participants keep a short label until confirmation."""

    __tablename__ = "meetings_attendance"
    __table_args__ = (
        UniqueConstraint("meeting_id", "pupil_id", name="uq_meetings_attendance_pupil"),
        CheckConstraint("status in ('proposed','confirmed')", name="status"),
        CheckConstraint("pupil_id is not null or unmatched_label is not null "
                        "or status = 'confirmed'", name="who"),
        CheckConstraint("minutes >= 0", name="minutes"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    meeting_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("meetings_meetings.id"),
                                                  index=True)
    pupil_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    unmatched_label: Mapped[str | None] = mapped_column(String(LABEL_MAX))
    minutes: Mapped[int] = mapped_column(Integer, default=0)
    sources: Mapped[list[str]] = mapped_column(JSONB)
    present: Mapped[bool] = mapped_column(Boolean)
    status: Mapped[str] = mapped_column(String(10), default="proposed",
                                        server_default="proposed")
    method_version: Mapped[str] = mapped_column(String(16))
    decided_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# NCSA classification and retention per table (DATA-1, DATA-6), then PDPPL export and erase.
classify("meetings_connections", Classification.C3,
         "kept while connected; a revoked row is kept 1 year for audit (holds a secret's name, "
         "never the secret)")
classify("meetings_host_accounts", Classification.C2,
         "kept while the teacher works at the school; deleted with their membership")
classify("meetings_meetings", Classification.C1, "kept with the class; no pupil data")
classify("meetings_join_clicks", Classification.C3,
         f"deleted {RETENTION_DAYS} days after the lesson; erased with the pupil")
classify("meetings_attendance", Classification.C3,
         "confirmed lines kept as the school's record until the pupil leaves, then erased; "
         f"unmatched provider names cleared on confirmation or after {UNMATCHED_DAYS} days")
# PDPPL export and erase (B0 privacy hook): plain rows keyed by the pupil.
register_personal_data("meetings_join_clicks", "pupil_id")
register_personal_data("meetings_attendance", "pupil_id")
