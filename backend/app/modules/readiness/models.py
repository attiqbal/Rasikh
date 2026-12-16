"""readiness tables (migration r0012). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

There is deliberately no column for a percentage, a predicted score or a rank: a review stores
counts of standards by status, the guidance label and the next steps, with its method version.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, uuid_pk

USERS = "identity_users.id"
ORG = "schools_organisations.id"
PUPIL = "schools_pupils.id"


class StreamChange(Base):
    """Append-only history of a pupil's secondary track (Grade 10 onward): who recorded it,
    when and why. The school records the choice the pupil and family made; Rasikh never
    assigns one."""

    __tablename__ = "readiness_stream_history"
    __table_args__ = (
        CheckConstraint("stream in ('literary','scientific','technical')", name="stream"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    stream: Mapped[str] = mapped_column(String(12))
    reason: Mapped[str] = mapped_column(String(300))
    set_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    set_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Interest(Base):
    """A pathway the pupil said they are interested in. Only the pupil sets these."""

    __tablename__ = "readiness_interests"
    __table_args__ = (UniqueConstraint("pupil_id", "pathway_id",
                                       name="uq_readiness_interests_pupil_pathway"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    pathway_id: Mapped[str] = mapped_column(String(40))
    chosen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Review(Base):
    """One readiness-v1 result for a pupil in one subject. Stored once per distinct evidence
    (idempotent), so a past guidance can always be explained."""

    __tablename__ = "readiness_reviews"
    __table_args__ = (
        UniqueConstraint("pupil_id", "subject", "method_version", "evidence_key",
                         name="uq_readiness_reviews_evidence"),
        CheckConstraint("guidance in ('not_enough_evidence','secure_so_far','mostly_secure',"
                        "'needs_support')", name="guidance"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    subject: Mapped[str] = mapped_column(String(24))
    grade: Mapped[int] = mapped_column(SmallInteger)
    stream: Mapped[str | None] = mapped_column(String(12))
    grades: Mapped[list[int]] = mapped_column(JSONB)  # the grades whose standards were in scope
    counts: Mapped[dict[str, int]] = mapped_column(JSONB)  # standards by status
    guidance: Mapped[str] = mapped_column(String(24))
    next_steps: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    standards: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    method_version: Mapped[str] = mapped_column(String(24))
    profile_keys: Mapped[list[str]] = mapped_column(JSONB)
    settings_fingerprint: Mapped[str] = mapped_column(String(16))
    evidence_key: Mapped[str] = mapped_column(String(64))
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
