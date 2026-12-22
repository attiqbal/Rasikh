"""question_bank: questions, immutable versions, reviews, item statistics and health flags.

A published question version never changes (invariant 4); an edit creates version n+1. The
database enforces this with a trigger (migration 0001), not only service code.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, created_at_col, uuid_pk

QUESTION_STATUSES = ("draft", "in_review", "approved", "published", "retired")


class Question(Base):
    __tablename__ = "question_bank_questions"
    __table_args__ = (
        CheckConstraint(
            "section in ('reading_writing','math','verbal_reasoning',"
            "'quantitative_reasoning','data_insights',"
            "'ETH','QM','ECO','FSA','CF','EQ','FI','DER','AI','PC','AA','PM','DRM',"
            "'PMP','PMK','PWP',"
            "'ar_word_sentence','ar_listening_speaking','ar_reading','ar_writing',"
            "'school')",
            name="section"),
        CheckConstraint("use in ('practice','check')", name="use"),
        CheckConstraint("scope_level in (1,2,3)", name="scope_level"),
        CheckConstraint("(scope_level is null) = (scope_id is null)", name="scope_pair"),
        CheckConstraint("(scope_level = 3) = (organisation_id is not null) or "
                        "(scope_level is null and organisation_id is null)", name="school_org"),
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)  # for example EX-M-ALG01-0001
    # Which exam the question belongs to (content/exams.json id); the SAT unless stated.
    exam_code: Mapped[str] = mapped_column(String(16), default="sat", server_default="sat",
                                           index=True)
    section: Mapped[str] = mapped_column(String(24))
    domain: Mapped[str] = mapped_column(String(48))
    skill_id: Mapped[str] = mapped_column(String(40), index=True)
    # Questions schools and authorities write (school_questions). Who they belong to: a nation,
    # region or school (as learning_loop windows); empty for Rasikh's own content.
    scope_level: Mapped[int | None] = mapped_column(SmallInteger)
    scope_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    # "check" questions are kept for checks from the day they are written: never practised.
    use: Mapped[str] = mapped_column(String(8), default="practice", server_default="practice")
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class QuestionVersion(Base):
    __tablename__ = "question_bank_question_versions"
    __table_args__ = (
        UniqueConstraint("question_id", "version"),
        CheckConstraint(
            "status in ('draft','in_review','approved','published','retired')", name="status"
        ),
        CheckConstraint(
            "answer_type in ('multiple_choice','student_produced_response','multi_select',"
            "'text_completion','quantitative_comparison','numeric_entry','data_sufficiency',"
            "'table_analysis','two_part_analysis','graphics_interpretation')",
            name="answer_type"),
        CheckConstraint("difficulty between 1 and 7", name="difficulty"),
        CheckConstraint("difficulty_basis in ('author','reviewed')", name="difficulty_basis"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    question_id: Mapped[str] = mapped_column(
        String(40), ForeignKey("question_bank_questions.id"), index=True
    )
    version: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(12), default="draft", server_default="draft")
    tier: Mapped[str] = mapped_column(String(32))
    provenance: Mapped[str] = mapped_column(String(255))
    answer_type: Mapped[str] = mapped_column(String(32))
    difficulty: Mapped[int] = mapped_column(SmallInteger)
    difficulty_basis: Mapped[str] = mapped_column(String(8))
    content: Mapped[dict[str, Any]] = mapped_column(JSONB)  # stem, options, key, explanation...
    content_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Read-only link to the question row, so a view can say which section it belongs to.
    question: Mapped[Question] = relationship(lazy="joined", viewonly=True)


class QuestionReview(Base):
    """One reviewer's decision on one version. Rows are added, never edited."""

    __tablename__ = "question_bank_reviews"
    __table_args__ = (
        CheckConstraint(
            "role in ('blind_solver','subject_reviewer','approver','llm_advisory')", name="role"
        ),
        CheckConstraint("verdict in ('accept','fix','reject')", name="verdict"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id"), index=True
    )
    reviewer_label: Mapped[str] = mapped_column(String(64))  # name or tool; LLM review is advisory
    reviewer_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("identity_users.id")
    )
    role: Mapped[str] = mapped_column(String(20))
    verdict: Mapped[str] = mapped_column(String(8))
    blind_answer: Mapped[str | None] = mapped_column(String(64))
    reviewed_band: Mapped[int | None] = mapped_column(SmallInteger)
    checklist_version: Mapped[str] = mapped_column(String(16))
    notes: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class ItemStats(Base):
    """Latest response statistics per question version (written by the nightly job)."""

    __tablename__ = "question_bank_item_stats"

    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id"), primary_key=True
    )
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    n_responses: Mapped[int] = mapped_column(Integer)
    p_correct: Mapped[float | None] = mapped_column(Float)
    mean_time_ms: Mapped[int | None] = mapped_column(Integer)
    point_biserial: Mapped[float | None] = mapped_column(Float)
    option_shares: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    by_route: Mapped[dict[str, Any] | None] = mapped_column(JSONB)


class ItemFlag(Base):
    """A data-driven signal that a published item needs human review. Never edits an item."""

    __tablename__ = "question_bank_item_flags"
    __table_args__ = (
        CheckConstraint(
            "kind in ('too_easy','too_hard','low_discrimination','distractor_issue',"
            "'unaccepted_answer_form','manual')",
            name="kind",
        ),
        CheckConstraint("status in ('open','resolved','dismissed')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id"), index=True
    )
    kind: Mapped[str] = mapped_column(String(32))
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(10), default="open", server_default="open")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
