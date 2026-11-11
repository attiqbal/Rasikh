"""assessment: forms, exam attempts, module attempts (server clock) and responses.

Server time is the only exam clock (invariant 5): `started_at` and `deadline_at` are written by
the server when a module opens, and a response is accepted only before `deadline_at` plus the
grace recorded with the policy. Responses are saved by idempotent upsert keyed on
(module_attempt, question_version) with a client revision number (invariant 6); every accepted or
rejected write is also appended to `assessment_response_events` for analytics and audit.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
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


class ExamForm(Base):
    """A mock form: Module 1 plus easier and harder Module 2 variants per section."""

    __tablename__ = "assessment_forms"
    __table_args__ = (CheckConstraint("status in ('draft','published','retired')", name="status"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    key: Mapped[str] = mapped_column(String(40), unique=True)
    exam_code: Mapped[str] = mapped_column(String(16), default="sat", server_default="sat",
                                           index=True)
    spec_version: Mapped[str] = mapped_column(String(24))  # test_structure.json spec_version
    status: Mapped[str] = mapped_column(String(10), default="draft", server_default="draft")
    fully_reviewed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class FormModule(Base):
    __tablename__ = "assessment_form_modules"
    __table_args__ = (
        UniqueConstraint("form_id", "section", "module_no", "variant"),
        CheckConstraint(
            "section in ('reading_writing','math','verbal_reasoning',"
            "'quantitative_reasoning','data_insights','session_1','session_2')", name="section"),
        CheckConstraint("module_no in (1,2)", name="module_no"),
        CheckConstraint("variant in ('standard','easier','harder')", name="variant"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    form_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_forms.id", ondelete="CASCADE"), index=True
    )
    section: Mapped[str] = mapped_column(String(24))
    module_no: Mapped[int] = mapped_column(SmallInteger)
    variant: Mapped[str] = mapped_column(String(10))
    allowed_seconds: Mapped[int] = mapped_column(Integer)


class FormItem(Base):
    __tablename__ = "assessment_form_items"
    __table_args__ = (UniqueConstraint("form_module_id", "position"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    form_module_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_form_modules.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger)
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id"), index=True
    )
    is_pretest: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


class FormRouting(Base):
    """The Module 1 cut for a form and section, with the inputs it was computed from."""

    __tablename__ = "assessment_form_routing"
    __table_args__ = (UniqueConstraint("form_id", "section", "routing_policy_version"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    form_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_forms.id", ondelete="CASCADE"), index=True
    )
    section: Mapped[str] = mapped_column(String(24))
    routing_policy_version: Mapped[str] = mapped_column(String(32))
    cut_raw: Mapped[int] = mapped_column(SmallInteger)
    inputs: Mapped[dict[str, Any]] = mapped_column(JSONB)
    computed_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class ExamAttempt(Base):
    __tablename__ = "assessment_exam_attempts"
    __table_args__ = (
        CheckConstraint("mode in ('mock','practice')", name="mode"),
        CheckConstraint(
            "status in ('created','in_progress','break','submitted','scored','interrupted',"
            "'abandoned')",
            name="status",
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True
    )
    form_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assessment_forms.id"))
    exam_code: Mapped[str] = mapped_column(String(16), default="sat", server_default="sat")
    mode: Mapped[str] = mapped_column(String(8))
    status: Mapped[str] = mapped_column(String(12), default="created", server_default="created")
    break_deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resume_grace_seconds: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    restarted_from_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("assessment_exam_attempts.id")
    )
    counts_in_reports: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # GMAT: {"order": [sections], "break_used": bool}. None for exams with a fixed flow.
    flow: Mapped[dict[str, Any] | None] = mapped_column(JSONB)


class ModuleAttempt(Base):
    __tablename__ = "assessment_module_attempts"
    __table_args__ = (
        UniqueConstraint("exam_attempt_id", "section", "module_no"),
        CheckConstraint("deadline_at > started_at", name="deadline_after_start"),
        CheckConstraint(
            "close_reason in ('finished','timeout','abandoned','interrupted')", name="close_reason"
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    exam_attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_exam_attempts.id", ondelete="CASCADE"), index=True
    )
    form_module_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_form_modules.id")
    )
    section: Mapped[str] = mapped_column(String(24))
    module_no: Mapped[int] = mapped_column(SmallInteger)
    started_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    close_reason: Mapped[str | None] = mapped_column(String(12))
    timing_profile_version: Mapped[str | None] = mapped_column(String(24))
    routing_policy_version: Mapped[str | None] = mapped_column(String(32))
    routing_inputs: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    last_viewed_position: Mapped[int | None] = mapped_column(SmallInteger)


class Response(Base):
    __tablename__ = "assessment_responses"
    __table_args__ = (UniqueConstraint("module_attempt_id", "question_version_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    module_attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_module_attempts.id", ondelete="CASCADE"), index=True
    )
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id"), index=True
    )
    is_pretest: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    answer: Mapped[str | None] = mapped_column(String(32))
    flagged: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    eliminated: Mapped[list[str] | None] = mapped_column(JSONB)
    revision: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    visits: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    dwell_ms: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_correct: Mapped[bool | None] = mapped_column(Boolean)  # set by the server after close
    spr_normaliser_version: Mapped[str | None] = mapped_column(String(24))


class ResponseEvent(Base):
    """Append-only log of every save attempt (accepted or rejected). Feeds item analytics."""

    __tablename__ = "assessment_response_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    module_attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_module_attempts.id", ondelete="CASCADE"), index=True
    )
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id"), index=True
    )
    revision: Mapped[int] = mapped_column(Integer)
    answer: Mapped[str | None] = mapped_column(String(32))
    accepted: Mapped[bool] = mapped_column(Boolean)
    rejected_reason: Mapped[str | None] = mapped_column(String(32))
    received_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class PracticeSet(Base):
    """A short set of practice questions for one student. Feedback is shown after each answer."""

    __tablename__ = "assessment_practice_sets"
    __table_args__ = (CheckConstraint("status in ('in_progress','finished')", name="status"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True
    )
    selection: Mapped[dict[str, Any]] = mapped_column(JSONB)  # skill/domain/section/count asked for
    status: Mapped[str] = mapped_column(
        String(12), default="in_progress", server_default="in_progress"
    )
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PracticeItem(Base):
    __tablename__ = "assessment_practice_items"
    __table_args__ = (
        UniqueConstraint("practice_set_id", "position"),
        UniqueConstraint("practice_set_id", "question_version_id"),
        CheckConstraint("confidence in ('sure','think','guess')", name="confidence"),
        CheckConstraint("hint_level_used between 0 and 3", name="hint_level_used"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    practice_set_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_practice_sets.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(SmallInteger)
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id"), index=True
    )
    answer: Mapped[str | None] = mapped_column(String(32))
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    time_ms: Mapped[int | None] = mapped_column(Integer)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    spr_normaliser_version: Mapped[str | None] = mapped_column(String(24))
    # Learning signals (PERSONALIZED_LEARNING 5). Study aids only: they never change correctness.
    confidence: Mapped[str | None] = mapped_column(String(5))  # sure / think / guess, optional
    hint_level_used: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    tutor_used: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


class ExamHelpRequest(Base):
    """A student's "Ask examiner" message during an exam: like raising a hand on test day.

    Procedural only (timing, tools, breaks, connection, feeling unwell). It is stored for a person
    on the support team, never sent to an AI, and never changes the clock: any extra minutes are
    a separate, recorded decision by staff. `seconds_left` is the server's own count at the time.
    """

    __tablename__ = "assessment_exam_help_requests"
    __table_args__ = (
        CheckConstraint(
            "topic in ('timing','calculator','tools','break','connection','device','unwell',"
            "'other')",
            name="topic",
        ),
        CheckConstraint("status in ('open','closed')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    exam_attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_exam_attempts.id", ondelete="CASCADE"), index=True
    )
    section: Mapped[str | None] = mapped_column(String(24))  # null during the break
    module_no: Mapped[int | None] = mapped_column(SmallInteger)
    seconds_left: Mapped[int | None] = mapped_column(Integer)
    topic: Mapped[str] = mapped_column(String(12))
    message: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(6), default="open", server_default="open")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
