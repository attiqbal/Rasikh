"""study_planner tables: a student's enrolment in a plan, and the plan tasks they have finished."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk


class Enrollment(Base):
    """One plan on one student's calendar. At most one is active per student and course."""

    __tablename__ = "study_planner_enrollments"
    __table_args__ = (
        CheckConstraint("status in ('active','completed','cancelled')", name="status"),
        Index("uq_study_planner_one_active", "student_profile_id", "exam", unique=True,
              postgresql_where=text("status = 'active'")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True
    )
    exam: Mapped[str] = mapped_column(String(16), default="sat", server_default="sat")
    plan_id: Mapped[str] = mapped_column(String(40))
    plan_version: Mapped[int] = mapped_column(Integer)
    schedule_version: Mapped[str] = mapped_column(String(40))
    start_date: Mapped[date] = mapped_column(Date)
    test_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(12), default="active", server_default="active")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TaskDone(Base):
    """A finished plan task. Marking it twice changes nothing (invariant 6)."""

    __tablename__ = "study_planner_task_done"
    __table_args__ = (UniqueConstraint("enrollment_id", "task_key"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    enrollment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("study_planner_enrollments.id", ondelete="CASCADE"), index=True
    )
    task_key: Mapped[str] = mapped_column(String(16))
    done_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
