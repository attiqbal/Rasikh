"""copilot tables (migration r0022). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

No column holds a mark, score, band or rank. Pupil ids are `schools_pupils.id`. Class, lesson and
assignment ids are plain UUIDs (their tables belong to WS3, B2 and B3; no cross-stream foreign
keys, so streams merge in any order). Pupils' words are kept masked and only until `expires_at`.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

USERS = "identity_users.id"
PUPILS = "schools_pupils.id"
ORGS = "schools_organisations.id"


class ClassControl(Base):
    """A teacher allows or restricts one pupil AI feature for one class (D4). Append-only: the
    latest row is the current state, the rest is the audit trail. No row means restricted."""

    __tablename__ = "copilot_class_controls"
    __table_args__ = (
        UniqueConstraint("class_id", "client_key", name="uq_copilot_class_controls_client_key"),
        CheckConstraint("feature in ('task_tutor','ask_lesson','handwriting_read',"
                        "'ai_subject_genai','study_space','oral_transcribe')", name="feature"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    feature: Mapped[str] = mapped_column(String(16))
    allowed: Mapped[bool] = mapped_column(Boolean)
    reason: Mapped[str | None] = mapped_column(String(300))
    set_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    set_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    client_key: Mapped[str] = mapped_column(String(64))


class TaskAiSetting(Base):
    """The teacher's tutor setting for one set task: off (default) or hints, the teacher's own
    hints for levels 1-3, and text the AI must never give away (a model answer, final values).
    Withheld text is never sent to a model and never shown to pupils."""

    __tablename__ = "copilot_task_settings"
    __table_args__ = (
        UniqueConstraint("assignment_id", name="uq_copilot_task_settings_assignment_id"),
        CheckConstraint("mode in ('off','hints')", name="mode"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    assignment_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    mode: Mapped[str] = mapped_column(String(8))
    hints: Mapped[list[str]] = mapped_column(JSONB)
    withheld: Mapped[list[str]] = mapped_column(JSONB)
    set_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PupilAiConsent(Base):
    """A parent's yes or no to AI hints and lesson answers for their child. Append-only; the
    latest decision counts. Erased with the pupil: once nothing is processed, the consent record
    is no longer needed."""

    __tablename__ = "copilot_pupil_consents"

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPILS), index=True)
    parent_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    granted: Mapped[bool] = mapped_column(Boolean)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TutorSession(Base):
    """One pupil's tutor help on one set task. The ladder only climbs one level at a time."""

    __tablename__ = "copilot_tutor_sessions"
    __table_args__ = (
        UniqueConstraint("assignment_id", "pupil_id",
                         name="uq_copilot_tutor_sessions_assignment_pupil"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    assignment_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPILS), index=True)
    top_level: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TutorTurn(Base):
    """One hint asked for, with what was shown and where it came from. The teacher reads these
    (design rule 7). `note` is the pupil's own short words, masked."""

    __tablename__ = "copilot_tutor_turns"
    __table_args__ = (
        UniqueConstraint("session_id", "client_key", name="uq_copilot_tutor_turns_client_key"),
        CheckConstraint("source in ('ai','teacher','generic','safety','none')", name="source"),
        CheckConstraint("outcome in ('served','fell_back','refused','capped','safety')",
                        name="outcome"),
        CheckConstraint("level between 0 and 3", name="level"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("copilot_tutor_sessions.id"), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPILS), index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    level: Mapped[int] = mapped_column(SmallInteger)
    language: Mapped[str] = mapped_column(String(2))
    source: Mapped[str] = mapped_column(String(8))
    outcome: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str | None] = mapped_column(String(48))
    prompt_version: Mapped[str] = mapped_column(String(24))
    model: Mapped[str] = mapped_column(String(48))
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    note: Mapped[str | None] = mapped_column(Text)
    hint: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class LessonQuestion(Base):
    """A question about a released lesson and the answer shown, with its checked citations.
    Asked by a pupil (pupil_id set) or by staff previewing (pupil_id null)."""

    __tablename__ = "copilot_lesson_questions"
    __table_args__ = (
        UniqueConstraint("asked_by", "client_key", name="uq_copilot_lesson_questions_client_key"),
        CheckConstraint("outcome in ('served','not_covered','fell_back','refused','capped',"
                        "'safety')", name="outcome"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    lesson_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    lesson_version: Mapped[int] = mapped_column(Integer)
    pupil_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(PUPILS), index=True)
    asked_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    client_key: Mapped[str] = mapped_column(String(64))
    language: Mapped[str] = mapped_column(String(2))
    question: Mapped[str | None] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(String(12))
    reason: Mapped[str | None] = mapped_column(String(48))
    answer: Mapped[str | None] = mapped_column(Text)
    citations: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    closest_section: Mapped[str | None] = mapped_column(String(40))
    prompt_version: Mapped[str] = mapped_column(String(24))
    model: Mapped[str] = mapped_column(String(48))
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class CopilotDraft(Base):
    """A teacher's copilot draft, and what the teacher did with it. Holds the teacher's masked
    notes, never a pupil's name or id."""

    __tablename__ = "copilot_drafts"
    __table_args__ = (
        UniqueConstraint("teacher_id", "client_key", name="uq_copilot_drafts_client_key"),
        CheckConstraint("kind in ('lesson_plan','differentiated_task','parent_message',"
                        "'lesson_recap')", name="kind"),
        CheckConstraint("status in ('refused','failed','draft','used','discarded')",
                        name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    class_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(24))
    language: Mapped[str] = mapped_column(String(2))
    grade: Mapped[int] = mapped_column(SmallInteger)
    subject: Mapped[str] = mapped_column(String(32))
    standard_ids: Mapped[list[str]] = mapped_column(JSONB)
    notes: Mapped[str] = mapped_column(Text)  # masked
    status: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str | None] = mapped_column(String(48))
    draft: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    draft_text: Mapped[str | None] = mapped_column(Text)
    final_text: Mapped[str | None] = mapped_column(Text)
    edit_share: Mapped[float | None] = mapped_column(Float)
    prompt_version: Mapped[str] = mapped_column(String(24))
    model: Mapped[str] = mapped_column(String(48))
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    chars_sent: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))



class CopilotJob(Base):
    """A multi-step copilot job (e.g. a week's pack: lesson plan, differentiated task, parent
    message). Proposed first with its steps shown; nothing is sent to a model until the teacher
    signs it off. Each step's output is an ordinary draft the teacher still edits and uses."""

    __tablename__ = "copilot_jobs"
    __table_args__ = (
        UniqueConstraint("teacher_id", "client_key", name="uq_copilot_jobs_client_key"),
        CheckConstraint("status in ('proposed','done','cancelled')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    template: Mapped[str] = mapped_column(String(24))
    language: Mapped[str] = mapped_column(String(2))
    subject: Mapped[str] = mapped_column(String(32))
    standard_ids: Mapped[list[str]] = mapped_column(JSONB)
    notes: Mapped[str] = mapped_column(Text)  # masked
    steps: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(10))
    proposed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    signed_off_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

# PDPPL export and erase (contracts.privacy). Erase runs in reverse registration order, so a
# session's turns go before the session.
register_personal_data("copilot_pupil_consents", "pupil_id")
register_personal_data("copilot_tutor_sessions", "pupil_id")
register_personal_data("copilot_tutor_turns", "pupil_id")
register_personal_data("copilot_lesson_questions", "pupil_id")

# NCSA data classification (contracts.privacy.classify), with the retention rule.
C1, C3 = Classification.C1, Classification.C3
classify("copilot_class_controls", C1, "kept while the class exists; audit of teacher choices")
classify("copilot_task_settings", C1, "kept while the assignment exists")
classify("copilot_pupil_consents", C3, "until the pupil is erased")
classify("copilot_tutor_sessions", C3, "until its last turn expires (ai.pupil_log_days)")
classify("copilot_tutor_turns", C3, "ai.pupil_log_days (180 by default), then deleted")
classify("copilot_lesson_questions", C3, "ai.pupil_log_days (180 by default), then deleted")
classify("copilot_jobs", C3, "kept with the teacher's account; notes masked, no pupil ids")
classify("copilot_drafts", C3, "kept with the teacher's account; notes masked, no pupil ids")
