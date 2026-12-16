"""thinking_skills tables (migration r0010). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`. Organisations, classes and pupils are WS3's rows (schools_*).

Nothing here is reported evidence or a score. Reflections hold tapped choice codes; a typed note
only where the school allows it and the pupil's grade is old enough (settings.py).
"""

import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
STD = "standards_standards.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"
NOTE_MAX = 280
TEACHER_NOTE_MAX = 500


class Reflection(Base):
    """One pupil's plan before practice, or review after it (reflect-v1). A review points at the
    plan it reviews."""

    __tablename__ = "thinking_skills_reflections"
    __table_args__ = (
        UniqueConstraint("pupil_id", "client_key", name="uq_thinking_skills_reflections_key"),
        UniqueConstraint("plan_id", name="uq_thinking_skills_reflections_plan"),
        CheckConstraint("phase in ('plan','review')", name="phase"),
        CheckConstraint("(phase = 'plan' and goal_code is not null and strategy_code is not null"
                        " and plan_id is null and outcome_code is null) or (phase = 'review' and"
                        " plan_id is not null and outcome_code is not null)", name="shape"),
        CheckConstraint(f"note is null or char_length(note) <= {NOTE_MAX}", name="note_length"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    phase: Mapped[str] = mapped_column(String(8))
    plan_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("thinking_skills_reflections.id"))
    goal_code: Mapped[str | None] = mapped_column(String(24))
    strategy_code: Mapped[str | None] = mapped_column(String(24))
    outcome_code: Mapped[str | None] = mapped_column(String(12))
    next_code: Mapped[str | None] = mapped_column(String(24))
    note: Mapped[str | None] = mapped_column(String(NOTE_MAX))
    client_key: Mapped[str] = mapped_column(String(64))
    method_version: Mapped[str] = mapped_column(String(16))
    framework_version: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class RoutineSession(Base):
    """A thinking routine the teacher planned for a class, and what happened. Class-level only:
    there is no per-pupil field."""

    __tablename__ = "thinking_skills_routine_sessions"
    __table_args__ = (
        UniqueConstraint("class_id", "client_key", name="uq_thinking_skills_routine_sessions_key"),
        CheckConstraint("status in ('planned','done','skipped')", name="status"),
        CheckConstraint(f"teacher_note is null or char_length(teacher_note) <= {TEACHER_NOTE_MAX}",
                        name="note_length"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    routine_code: Mapped[str] = mapped_column(String(32))
    standard_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(STD))
    moves: Mapped[list[str]] = mapped_column(JSONB)
    planned_for: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(8), default="planned", server_default="planned")
    teacher_note: Mapped[str | None] = mapped_column(String(TEACHER_NOTE_MAX))
    client_key: Mapped[str] = mapped_column(String(64))
    framework_version: Mapped[str] = mapped_column(String(32))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
