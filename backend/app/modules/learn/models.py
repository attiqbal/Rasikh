"""learn: flashcard state per student. Card text is never copied: a card points at an immutable
question version, so it always shows reviewed content and edits cannot silently change it.
(Lessons, video blocks and the notebook arrive in later slices, see BUILD_PLAN 3C.1.)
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
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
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


class VideoProgress(Base):
    """How much of a lecture video a student has watched. Only ever moves forward."""

    __tablename__ = "learn_video_progress"
    __table_args__ = (UniqueConstraint("student_profile_id", "video_label"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True
    )
    video_label: Mapped[str] = mapped_column(String(64))
    seconds_watched: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TrapRound(Base):
    """One round of Spot the trap: answer an item, then name the trap behind each wrong option.

    `menus` (wrong letter -> trap codes offered) is fixed when the round starts and sent only
    after the answer is in. Both steps are final once made; the score is marked by
    `spot-trap-v1` and its version is stored on the row (invariant 3).
    """

    __tablename__ = "learn_trap_rounds"

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True
    )
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id")
    )
    menus: Mapped[dict[str, Any]] = mapped_column(JSONB)
    answer: Mapped[str | None] = mapped_column(String(1))
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    guesses: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    spotted: Mapped[int | None] = mapped_column(SmallInteger)
    guessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    method_version: Mapped[str] = mapped_column(
        String(24), default="spot-trap-v1", server_default="spot-trap-v1"
    )
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class DeckCardState(Base):
    """Where one student is with one card of a study deck (content/<exam>/flashcards).

    Card text lives in the deck file; this row holds only the schedule. `card_version` is the
    card's `v` when it was last reviewed, and `schedule_version` the method that set `due_at`
    (invariant 3).
    """

    __tablename__ = "learn_deck_card_state"
    __table_args__ = (
        UniqueConstraint("student_profile_id", "card_id"),
        CheckConstraint("last_rating in ('again','hard','good','easy')", name="rating"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True
    )
    exam_code: Mapped[str] = mapped_column(String(16))
    deck_id: Mapped[str] = mapped_column(String(64))
    card_id: Mapped[str] = mapped_column(String(32))
    card_version: Mapped[int] = mapped_column(Integer)
    interval_days: Mapped[float] = mapped_column(Float)
    ease: Mapped[float] = mapped_column(Float)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reviews: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    lapses: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    last_rating: Mapped[str] = mapped_column(String(8))
    last_reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    schedule_version: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class DeckQuiz(Base):
    """A multiple-choice quiz built from one deck. The questions (with their keys) are fixed when
    the quiz starts and the keys are sent only after each answer. Answers are final once given;
    the score is marked by `deck-quiz-v1`, stored on the row (invariant 3). A study aid only:
    it never reaches scoring or the score estimate.
    """

    __tablename__ = "learn_deck_quizzes"

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True
    )
    exam_code: Mapped[str] = mapped_column(String(16))
    deck_id: Mapped[str] = mapped_column(String(64))
    deck_version: Mapped[int] = mapped_column(Integer)
    questions: Mapped[list[Any]] = mapped_column(JSONB)
    answers: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, server_default="{}")
    correct: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    method_version: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
