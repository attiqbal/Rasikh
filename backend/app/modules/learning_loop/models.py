"""learning_loop tables (migration r0003). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

Standard ids reference WS2's `standards_standards`. Organisation and class ids are plain UUIDs
until WS3 (schools, r0002) lands its tables; foreign keys to them follow on that rebase.
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
QV = "question_bank_question_versions.id"
STD = "standards_standards.id"


class Period(Base):
    __tablename__ = "learning_loop_periods"
    __table_args__ = (
        UniqueConstraint("organisation_id", "school_year", "seq"),
        CheckConstraint("source in ('generated','custom')", name="source"),
        CheckConstraint("ends_on > starts_on", name="ends_after_start"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    school_year: Mapped[int] = mapped_column(SmallInteger)  # the year the school year starts
    seq: Mapped[int] = mapped_column(SmallInteger)
    name_en: Mapped[str] = mapped_column(String(40))
    name_ar: Mapped[str] = mapped_column(String(40))
    starts_on: Mapped[date] = mapped_column(Date)
    ends_on: Mapped[date] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Form(Base):
    """One of a pair of parallel forms (A or B) of a check, with its provenance."""

    __tablename__ = "learning_loop_forms"
    __table_args__ = (
        UniqueConstraint("set_key", "label"),
        CheckConstraint("label in ('A','B')", name="label"),
        CheckConstraint("provenance in ('official','placeholder','unofficial_mapping')",
                        name="provenance"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    set_key: Mapped[str] = mapped_column(String(64), index=True)  # e.g. qa-arabic-g5-diag-v1
    label: Mapped[str] = mapped_column(String(1))
    subject: Mapped[str] = mapped_column(String(24))
    grade: Mapped[int] = mapped_column(SmallInteger)
    track: Mapped[str | None] = mapped_column(String(12))
    provenance: Mapped[str] = mapped_column(String(20))
    forms_version: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class FormItem(Base):
    __tablename__ = "learning_loop_form_items"
    __table_args__ = (
        UniqueConstraint("form_id", "position"),
        UniqueConstraint("form_id", "question_version_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    form_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("learning_loop_forms.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(SmallInteger)
    question_version_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(QV), index=True)
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    is_anchor: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


class AnchorItem(Base):
    """An item an authority keeps on every form of its checks, across schools and years, so
    results can be compared. Kept secure: never used for practice."""

    __tablename__ = "learning_loop_anchor_items"
    __table_args__ = (
        UniqueConstraint("question_version_id", "scope_id"),
        CheckConstraint("scope_level in (1,2)", name="authority_scope"),
        CheckConstraint("provenance in ('official','placeholder','unofficial_mapping')",
                        name="provenance"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    question_version_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(QV), index=True)
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    subject: Mapped[str] = mapped_column(String(24))
    grade: Mapped[int] = mapped_column(SmallInteger)
    scope_level: Mapped[int] = mapped_column(SmallInteger)  # tenancy Level: nation or region
    scope_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    provenance: Mapped[str] = mapped_column(String(20))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Window(Base):
    __tablename__ = "learning_loop_windows"
    __table_args__ = (
        UniqueConstraint("scope_id", "client_key"),
        CheckConstraint("kind in ('diagnostic','recheck','check_in')", name="kind"),
        CheckConstraint("scope_level in (1,2,3)", name="scope_level"),
        CheckConstraint("closes_at > opens_at", name="closes_after_open"),
        CheckConstraint("not locked or scope_level in (1,2)", name="only_authority_locks"),
        CheckConstraint("(scope_level = 3) = (organisation_id is not null)",
                        name="school_window_has_org"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    client_key: Mapped[str] = mapped_column(String(64))  # idempotency (invariant 6)
    kind: Mapped[str] = mapped_column(String(12))
    subject: Mapped[str] = mapped_column(String(24))
    grade: Mapped[int] = mapped_column(SmallInteger)
    scope_level: Mapped[int] = mapped_column(SmallInteger)
    scope_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    opens_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closes_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    supervised: Mapped[bool] = mapped_column(Boolean)
    locked: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    measurement_profile: Mapped[str] = mapped_column(String(32))
    form_set_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Assignment(Base):
    """A class assignment: a check in a window, or practice on given standards, with dates."""

    __tablename__ = "learning_loop_assignments"
    __table_args__ = (
        UniqueConstraint("class_id", "client_key"),
        CheckConstraint("kind in ('diagnostic','recheck','check_in','practice')", name="kind"),
        CheckConstraint("closes_at > opens_at", name="closes_after_open"),
        CheckConstraint("(kind = 'practice') = (window_id is null)", name="checks_have_window"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    window_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("learning_loop_windows.id"), index=True)
    kind: Mapped[str] = mapped_column(String(12))
    # The window's subject for a check; the standards' subject for practice (r0008).
    subject: Mapped[str] = mapped_column(String(24))
    # Practice: the standards to practise. Re-check: pupil id -> that pupil's focus standards.
    detail: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    opens_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closes_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    notify_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # outside quiet hours
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Sitting(Base):
    """One pupil working through one assignment: a check sitting or a practice session."""

    __tablename__ = "learning_loop_sittings"
    __table_args__ = (
        UniqueConstraint("assignment_id", "pupil_id", "client_key"),
        CheckConstraint("tier in ('practice','school_check','national_check')", name="tier"),
        CheckConstraint("status in ('in_progress','submitted','capped','closed')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    assignment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("learning_loop_assignments.id"), index=True)
    window_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("learning_loop_windows.id"), index=True)
    form_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("learning_loop_forms.id"))
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    kind: Mapped[str] = mapped_column(String(12))
    subject: Mapped[str] = mapped_column(String(24))  # copied from the assignment (r0008)
    tier: Mapped[str] = mapped_column(String(16))
    # The items in the order this pupil sees them: [{"q": version id, "s": standard id}, ...]
    items: Mapped[list[dict[str, str]]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(12), default="in_progress",
                                        server_default="in_progress")
    client_key: Mapped[str] = mapped_column(String(64))
    settings_fingerprint: Mapped[str] = mapped_column(String(16))
    integrity: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    started_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Answer(Base):
    __tablename__ = "learning_loop_answers"
    __table_args__ = (UniqueConstraint("sitting_id", "question_version_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    sitting_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("learning_loop_sittings.id", ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    question_version_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(QV))
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    answer: Mapped[str] = mapped_column(String(64))
    # Practice: marked at once. Checks: marked by the server when the sitting closes.
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    wrong_to_right: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    first_answered_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    last_changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AnswerDetail(Base):
    """Rasikh's learning signals for an answer, keyed by the answer's id so inherited practice
    answers (assessment_practice_items) can carry them too. Study aids and integrity data: they
    never change a mark (invariant 1)."""

    __tablename__ = "learning_loop_answer_details"
    __table_args__ = (
        UniqueConstraint("answer_source", "answer_id"),
        CheckConstraint("answer_source in ('loop','practice')", name="answer_source"),
        CheckConstraint("confidence in ('sure','think','guess')", name="confidence"),
        CheckConstraint("hints_used between 0 and 3", name="hints_used"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    answer_source: Mapped[str] = mapped_column(String(10))
    answer_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    hints_used: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    time_ms: Mapped[int | None] = mapped_column(Integer)
    confidence: Mapped[str | None] = mapped_column(String(5))
    rapid_guess: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    implausible_change: Mapped[bool] = mapped_column(Boolean, default=False,
                                                     server_default="false")
    flags_version: Mapped[str] = mapped_column(String(16))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Attainment(Base):
    """Per-standard result of one sitting. Only rows with `reportable` true may feed reports;
    the database refuses a reportable practice row."""

    __tablename__ = "learning_loop_attainment"
    __table_args__ = (
        UniqueConstraint("sitting_id", "standard_id", "method_version"),
        CheckConstraint("tier in ('practice','school_check','national_check')", name="tier"),
        CheckConstraint("not reportable or tier <> 'practice'", name="practice_never_reported"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    sitting_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("learning_loop_sittings.id", ondelete="CASCADE"), index=True)
    window_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("learning_loop_windows.id"))
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    tier: Mapped[str] = mapped_column(String(16))
    reportable: Mapped[bool] = mapped_column(Boolean)
    n: Mapped[int] = mapped_column(SmallInteger)
    correct: Mapped[int] = mapped_column(SmallInteger)
    excluded: Mapped[int] = mapped_column(SmallInteger)
    share: Mapped[float | None] = mapped_column(Float)
    lower: Mapped[float | None] = mapped_column(Float)
    upper: Mapped[float | None] = mapped_column(Float)
    band: Mapped[int | None] = mapped_column(SmallInteger)
    band_best: Mapped[int | None] = mapped_column(SmallInteger)
    band_worst: Mapped[int | None] = mapped_column(SmallInteger)
    below_minimum: Mapped[bool] = mapped_column(Boolean)
    low_n: Mapped[bool] = mapped_column(Boolean)
    method_version: Mapped[str] = mapped_column(String(24))
    profile_key: Mapped[str] = mapped_column(String(32))
    settings_fingerprint: Mapped[str] = mapped_column(String(16))
    computed_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class FocusStandard(Base):
    """A pupil's focus standard after a check. Rasikh suggests; the teacher changes freely.
    Focus is kept per subject (r0008): a teacher's choice in one subject leaves the others."""

    __tablename__ = "learning_loop_focus"
    __table_args__ = (
        CheckConstraint("reason in ('below_minimum','not_yet_secure','prerequisite','teacher',"
                        "'review')", name="reason"),  # 'review' added by WS9 (r0006)
        CheckConstraint("status in ('active','met','removed')", name="status"),
        CheckConstraint("set_by in ('rasikh','teacher')", name="set_by"),
        Index("uq_learning_loop_focus_active", "pupil_id", "standard_id", unique=True,
              postgresql_where=text("status = 'active'")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    subject: Mapped[str] = mapped_column(String(24))
    from_sitting_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("learning_loop_sittings.id"))
    position: Mapped[int] = mapped_column(SmallInteger)
    reason: Mapped[str] = mapped_column(String(16))
    set_by: Mapped[str] = mapped_column(String(8))
    set_by_user: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    plan_version: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(8), default="active", server_default="active")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TrackChange(Base):
    """Append-only history of a pupil's track in a subject: who set it, when and why."""

    __tablename__ = "learning_loop_track_history"
    __table_args__ = (
        CheckConstraint("track in ('native','additional')", name="track"),
        CheckConstraint("method in ('school','placement_test')", name="method"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    subject: Mapped[str] = mapped_column(String(24))
    track: Mapped[str] = mapped_column(String(12))
    method: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str] = mapped_column(String(300))
    set_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    set_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
