"""reading_fluency tables (migration r0011). School-owned rows carry `organisation_id` and are
read through `tenancy.query.scoped()`.

Readings hold counts and marked positions, never audio. Audio, when a school records it, is a
storage reference in its own table with a delete-after time; consents are append-only.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
PUPIL = "schools_pupils.id"
TIERS = "tier in ('practice','school_check','national_check')"


class Window(Base):
    """A reading week: when supervised fluency checks count as school or national evidence.
    Outside a window every reading is practice."""

    __tablename__ = "reading_fluency_windows"
    __table_args__ = (
        UniqueConstraint("scope_id", "client_key"),
        CheckConstraint("scope_level in (1,2,3)", name="scope_level"),
        CheckConstraint("closes_at > opens_at", name="closes_after_open"),
        CheckConstraint("not locked or scope_level in (1,2)", name="only_authority_locks"),
        CheckConstraint("(scope_level = 3) = (organisation_id is not null)",
                        name="school_window_has_org"),
        CheckConstraint("grade between 0 and 3", name="grade"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    client_key: Mapped[str] = mapped_column(String(64))
    grade: Mapped[int] = mapped_column(SmallInteger)
    scope_level: Mapped[int] = mapped_column(SmallInteger)
    scope_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    opens_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closes_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    supervised: Mapped[bool] = mapped_column(Boolean)
    locked: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    benchmark_profile: Mapped[str] = mapped_column(String(32))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Reading(Base):
    """One pupil reading one probe aloud to a teacher."""

    __tablename__ = "reading_fluency_readings"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key"),
        CheckConstraint("status in ('started','scored','stopped')", name="status"),
        CheckConstraint("kind in ('letter_sounds','words','nonwords','passage')", name="kind"),
        CheckConstraint(TIERS, name="tier"),
        CheckConstraint("not reportable or tier <> 'practice'", name="practice_not_reportable"),
        CheckConstraint("grade between 0 and 3", name="grade"),
        CheckConstraint("band is null or band in ('on_track','developing','needs_support')",
                        name="band"),
        Index("ix_reading_fluency_readings_pupil_kind", "pupil_id", "kind", "started_at"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    client_key: Mapped[str] = mapped_column(String(64))  # idempotency (invariant 6)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL))
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    window_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("reading_fluency_windows.id"))
    grade: Mapped[int] = mapped_column(SmallInteger)
    kind: Mapped[str] = mapped_column(String(16))
    probe_key: Mapped[str] = mapped_column(String(32))
    probe_set: Mapped[str] = mapped_column(String(32))
    form: Mapped[str] = mapped_column(String(1))
    probe_provenance: Mapped[str] = mapped_column(String(20))
    tier: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(8), default="started")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Marking, as the teacher tapped it.
    attempted: Mapped[int | None] = mapped_column(SmallInteger)
    error_positions: Mapped[list[int] | None] = mapped_column(ARRAY(SmallInteger))
    questions_asked: Mapped[int | None] = mapped_column(SmallInteger)
    right_positions: Mapped[list[int] | None] = mapped_column(ARRAY(SmallInteger))
    # Scores, by deterministic code with its method and profile keys (invariant 3).
    correct: Mapped[int | None] = mapped_column(SmallInteger)
    seconds: Mapped[float | None] = mapped_column(Float)
    per_minute: Mapped[float | None] = mapped_column(Float)
    accuracy: Mapped[float | None] = mapped_column(Float)
    discontinued: Mapped[bool | None] = mapped_column(Boolean)
    band: Mapped[str | None] = mapped_column(String(16))
    method_version: Mapped[str | None] = mapped_column(String(16))
    profile_key: Mapped[str | None] = mapped_column(String(32))
    reportable: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class AudioConsent(Base):
    """Append-only: a parent grants or withdraws consent to record their child reading."""

    __tablename__ = "reading_fluency_audio_consents"
    __table_args__ = (CheckConstraint("action in ('grant','withdraw')", name="action"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    parent_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    action: Mapped[str] = mapped_column(String(8))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Recording(Base):
    """Where a reading's audio is stored, and when it must be gone. The audio itself lives in
    the school's storage, never in the database."""

    __tablename__ = "reading_fluency_recordings"

    id: Mapped[uuid.UUID] = uuid_pk()
    reading_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("reading_fluency_readings.id", ondelete="CASCADE"), unique=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    storage_ref: Mapped[str | None] = mapped_column(String(200))
    delete_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
