"""feedback tables (migration r0009). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

No column here holds a mark, score or band, so nothing in this module can become attainment or
reported evidence. Class ids are plain UUIDs, as in WS4 and WS9, until the WS3 rebase adds
foreign keys.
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

USERS = "identity_users.id"


class WritingTask(Base):
    """A piece of writing a teacher sets for a class, with the success criteria feedback is
    given against."""

    __tablename__ = "feedback_tasks"
    __table_args__ = (
        UniqueConstraint("class_id", "client_key", name="uq_feedback_tasks_client_key"),
        CheckConstraint("language in ('ar','en')", name="language"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    set_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    client_key: Mapped[str] = mapped_column(String(64))
    subject: Mapped[str] = mapped_column(String(32))
    language: Mapped[str] = mapped_column(String(2))
    title: Mapped[str] = mapped_column(String(200))
    instructions: Mapped[str] = mapped_column(Text)
    criteria: Mapped[list[str]] = mapped_column(JSONB)
    # Optional link to a WS2 standard, for the teacher's planning only.
    standard_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("standards_standards.id"))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Submission(Base):
    """One pupil's draft of the task. A pupil may send a new draft once feedback on the last
    one has been released (up to `MAX_DRAFTS`)."""

    __tablename__ = "feedback_submissions"
    __table_args__ = (
        UniqueConstraint("task_id", "pupil_id", "draft_no", name="uq_feedback_submissions_draft"),
        UniqueConstraint("task_id", "pupil_id", "client_key",
                         name="uq_feedback_submissions_client_key"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    task_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("feedback_tasks.id"),
                                               index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    draft_no: Mapped[int] = mapped_column(SmallInteger)
    client_key: Mapped[str] = mapped_column(String(64))
    text: Mapped[str] = mapped_column(Text)
    # Writing that may disclose harm: never sent to an AI; the teacher is told to read it and
    # follow the school's safeguarding steps.
    safeguarding_flag: Mapped[bool] = mapped_column(Boolean, default=False,
                                                    server_default="false")
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Feedback(Base):
    """The teacher's feedback on one submission. A pupil or parent sees `body` only once
    `status` is 'released'. `ai_draft` keeps what the AI proposed, so the school can see how
    much teachers changed it (the Phase 3 learning gate)."""

    __tablename__ = "feedback_feedback"
    __table_args__ = (
        UniqueConstraint("submission_id", name="uq_feedback_feedback_submission"),
        CheckConstraint("status in ('ai_draft','released')", name="status"),
        CheckConstraint("origin in ('ai_unchanged','ai_edited','teacher')", name="origin"),
        CheckConstraint("status <> 'released' OR body IS NOT NULL", name="released_has_body"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    submission_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("feedback_submissions.id"))
    status: Mapped[str] = mapped_column(String(10))
    ai_draft: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    ai_draft_text: Mapped[str | None] = mapped_column(Text)
    ai_request_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("feedback_ai_requests.id"))
    body: Mapped[str | None] = mapped_column(Text)
    origin: Mapped[str] = mapped_column(String(12), default="teacher")
    # 0 = released as drafted, 1 = nothing kept. None without an AI draft.
    edit_share: Mapped[float | None] = mapped_column(Float)
    version: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    previous: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    released_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    release_key: Mapped[str | None] = mapped_column(String(64))
    seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AIRequest(Base):
    """The log of every AI draft asked for, including refusals. Holds what kinds of data were
    sent and how much, never the text itself (the submission already holds it)."""

    __tablename__ = "feedback_ai_requests"
    __table_args__ = (
        CheckConstraint("outcome in ('served','failed','rejected','refused','capped')",
                        name="outcome"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    submission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("feedback_submissions.id"), index=True)
    requested_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    prompt_version: Mapped[str] = mapped_column(String(24))
    model: Mapped[str] = mapped_column(String(48))
    outcome: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str | None] = mapped_column(String(48))
    fields_sent: Mapped[list[str]] = mapped_column(JSONB, default=list)
    chars_sent: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    masked_count: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AIConsent(Base):
    """A parent's yes or no to AI drafts on their child's writing, at one school. The latest
    decision counts; earlier ones stay as the record."""

    __tablename__ = "feedback_ai_consents"

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    parent_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    granted: Mapped[bool] = mapped_column(Boolean)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
