"""timetable storage (Rasikh 2031 B1, migration r0014): a school's subjects, who teaches which
subject to which class (allocations), the bell schedule (periods), the weekly timetable (lesson
slots) and the record of staff CSV imports.

Every row carries `organisation_id` and is read through `tenancy.query.scoped()`. No pupil data
is stored here. Import records keep row numbers and problem codes only, never the emails that
were in the file (invariant 8).
"""

import uuid
from datetime import datetime, time
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

WEEKS = ("all", "A", "B")
PERIOD_KINDS = ("lesson", "break")


class Subject(Base):
    """A subject as the school names it. `standards_subject` links it to a standards subject
    (standards.subjects.SUBJECTS), so lessons and assignments made for it can be tagged."""

    __tablename__ = "timetable_subjects"
    __table_args__ = (UniqueConstraint("organisation_id", "code"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(80))
    name_ar: Mapped[str | None] = mapped_column(String(80))
    standards_subject: Mapped[str | None] = mapped_column(String(24))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Allocation(Base):
    """A teacher teaches a subject to a class, for so many periods a week. Ended rows stay for
    the record."""

    __tablename__ = "timetable_allocations"
    __table_args__ = (
        CheckConstraint("periods_per_week between 0 and 40", name="periods_per_week"),
        Index("uq_timetable_allocations_active", "class_id", "subject_id", "teacher_id",
              unique=True, postgresql_where=text("ended_at is null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_classes.id", ondelete="CASCADE"), index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("timetable_subjects.id"), index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True)
    periods_per_week: Mapped[int] = mapped_column(SmallInteger)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Period(Base):
    """One period of the school day: weekday 1 (Monday) to 7 (Sunday), ISO numbering, and its
    place in the day. Times are school-local."""

    __tablename__ = "timetable_periods"
    __table_args__ = (
        CheckConstraint("weekday between 1 and 7", name="weekday"),
        CheckConstraint("seq between 1 and 20", name="seq"),
        CheckConstraint("starts_at < ends_at", name="times"),
        CheckConstraint("kind in ('lesson','break')", name="kind"),
        UniqueConstraint("organisation_id", "academic_year", "weekday", "seq"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    academic_year: Mapped[str] = mapped_column(String(9))
    weekday: Mapped[int] = mapped_column(SmallInteger)
    seq: Mapped[int] = mapped_column(SmallInteger)
    label: Mapped[str] = mapped_column(String(40))
    starts_at: Mapped[time] = mapped_column(Time)
    ends_at: Mapped[time] = mapped_column(Time)
    kind: Mapped[str] = mapped_column(String(8), default="lesson", server_default="lesson")


class Slot(Base):
    """A lesson in the weekly timetable: an allocation (class, subject, teacher) in a period, on
    every week or on week A or B of a two-week cycle. Class and teacher are copied from the
    allocation so clashes can be checked by the database as well as the service."""

    __tablename__ = "timetable_slots"
    __table_args__ = (
        CheckConstraint("week in ('all','A','B')", name="week"),
        UniqueConstraint("period_id", "class_id", "week", name="uq_timetable_slots_class"),
        UniqueConstraint("period_id", "teacher_id", "week", name="uq_timetable_slots_teacher"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    academic_year: Mapped[str] = mapped_column(String(9))
    period_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("timetable_periods.id", ondelete="CASCADE"), index=True)
    allocation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("timetable_allocations.id", ondelete="CASCADE"), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    week: Mapped[str] = mapped_column(String(3), default="all", server_default="all")
    room: Mapped[str | None] = mapped_column(String(40))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class StaffImport(Base):
    """One staff CSV import (a preview or an applied run). `problems` is a list of
    {"row": n, "code": "..."}; it never holds the file's emails or names."""

    __tablename__ = "timetable_staff_imports"

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    applied: Mapped[bool] = mapped_column(Boolean)
    rows_total: Mapped[int] = mapped_column(SmallInteger)
    rows_ok: Mapped[int] = mapped_column(SmallInteger)
    problems: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)


# ---- data classification and personal data (B0 contracts; DATA-2, DATA-6) -----------------
classify("timetable_subjects", Classification.C1,
         "school reference data: kept while the school uses Rasikh, archived not deleted")
classify("timetable_periods", Classification.C1,
         "school configuration: kept per academic year while the school uses Rasikh")
classify("timetable_allocations", Classification.C2,
         "school operations naming staff: kept while the school uses Rasikh; erased with the "
         "staff member's account")
classify("timetable_slots", Classification.C2,
         "school operations naming staff: kept per academic year; erased with the staff "
         "member's account")
classify("timetable_staff_imports", Classification.C2,
         "import log without emails: the last runs are kept for the school's audit, erased with "
         "the school")
register_personal_data("timetable_allocations", "teacher_id", keyed_by="user")
register_personal_data("timetable_slots", "teacher_id", keyed_by="user")
