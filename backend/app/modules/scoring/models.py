"""scoring: score reports and the versioned item-parameter sets behind them.

Every report stores the method versions that produced it (invariant 3), and reports are never
rewritten. A new parameter set becomes active only after a named person approves it.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk


class ItemParameterSet(Base):
    __tablename__ = "scoring_item_parameter_sets"
    __table_args__ = (
        CheckConstraint("status in ('candidate','active','retired')", name="status"),
        CheckConstraint(
            "status <> 'active' or (approved_by is not null and approved_at is not null)",
            name="active_needs_approval",
        ),
        Index(
            "uq_scoring_one_active_parameter_set",
            "status",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    version: Mapped[str] = mapped_column(String(32), unique=True)
    status: Mapped[str] = mapped_column(String(10), default="candidate", server_default="candidate")
    source: Mapped[str] = mapped_column(String(24))  # band_anchor or calibration_run
    approved_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("identity_users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class ItemParameter(Base):
    __tablename__ = "scoring_item_parameters"

    parameter_set_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("scoring_item_parameter_sets.id", ondelete="CASCADE"), primary_key=True
    )
    question_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_question_versions.id"), primary_key=True
    )
    a: Mapped[float] = mapped_column(Float)
    b: Mapped[float] = mapped_column(Float)
    c: Mapped[float] = mapped_column(Float)
    n_responses: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class CalibrationRun(Base):
    __tablename__ = "scoring_calibration_runs"

    id: Mapped[uuid.UUID] = uuid_pk()
    started_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    response_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    result_parameter_set_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("scoring_item_parameter_sets.id")
    )
    report: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # shadow-scoring comparison


class ScoreReport(Base):
    """Result of scoring one exam attempt. Insert-only; a new method version adds a new row."""

    __tablename__ = "scoring_score_reports"
    __table_args__ = (UniqueConstraint("exam_attempt_id", "score_method_version"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    exam_attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assessment_exam_attempts.id", ondelete="CASCADE"), index=True
    )
    counts: Mapped[dict[str, Any]] = mapped_column(JSONB)  # per section, module and domain
    estimate: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # labelled ranges, or null
    score_method_version: Mapped[str] = mapped_column(String(32))
    routing_policy_version: Mapped[str] = mapped_column(String(32))
    item_parameter_set_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("scoring_item_parameter_sets.id")
    )
    anchors_version: Mapped[str | None] = mapped_column(String(48))
    spr_normaliser_version: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
