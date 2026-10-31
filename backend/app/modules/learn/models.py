"""learn: flashcard state per student. Card text is never copied: a card points at an immutable
question version, so it always shows reviewed content and edits cannot silently change it.
(Lessons, video blocks and the notebook arrive in later slices, see BUILD_PLAN 3C.1.)
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk


class CardState(Base):
    __tablename__ = "learn_card_state"
    __table_args__ = (
        UniqueConstraint("student_profile_id", "question_version_id"),
        CheckConstraint("box between 1 and 5", name="box"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True
    )
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id")
    )
    box: Mapped[int] = mapped_column(SmallInteger, default=1, server_default="1")
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviews: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    lapses: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    schedule_version: Mapped[str] = mapped_column(
        default="leitner-v1", server_default="leitner-v1"
    )
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class LessonProgress(Base):
    """How far a student has got in a lesson (the furthest block reached, and when it was done)."""

    __tablename__ = "learn_lesson_progress"
    __table_args__ = (UniqueConstraint("student_profile_id", "lesson_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True
    )
    lesson_id: Mapped[str] = mapped_column(String(48))
    lesson_version: Mapped[int] = mapped_column(Integer)
    furthest_block: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
