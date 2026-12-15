"""attendance storage (Rasikh 2031 B1, migration r0014): the register and absence notices.

Only used where a school switches `attendance.enabled` on. Rows are school-owned
(`organisation_id`) and hold a pupil id, so both tables are registered for PDPPL export and
erase. No health detail is stored: a reason is a short code (illness is just "illness"), never a
diagnosis, so nothing here is special-nature data beyond the child's own record.

Both tables are C3 (children's data). Rasikh's copy is erased with the pupil (consent withdrawn,
or `privacy.pupil_retention_days_after_leaving` after leaving); the school's legal record of
attendance lives in its own information system.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

STATUSES = ("present", "late", "absent", "excused")
REASONS = ("illness", "appointment", "family", "travel", "other")
NOTICE_KINDS = ("guardian", "ministry")
NOTICE_STATUSES = ("due", "sent", "cancelled")

class Mark(Base):
    """One pupil's attendance in one class on one school day. `excused` is an absence with a
    reason the school accepts; only `absent` counts towards notices."""

    __tablename__ = "attendance_marks"
    __table_args__ = (
        CheckConstraint("status in ('present','late','absent','excused')", name="status"),
        CheckConstraint("reason is null or reason in "
                        "('illness','appointment','family','travel','other')", name="reason"),
        UniqueConstraint("class_id", "pupil_id", "day"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_classes.id", ondelete="CASCADE"), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_pupils.id", ondelete="CASCADE"), index=True)
    day: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(8))
    reason: Mapped[str | None] = mapped_column(String(12))
    recorded_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    recorded_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Notice(Base):
    """A guardian or ministry notice about a run of absence without excuse. A guardian notice is
    sent in the app to every linked parent; a ministry notice is logged as due, and the school
    records when it sent it and its reference (no ministry link yet: decision D2)."""

    __tablename__ = "attendance_notices"
    __table_args__ = (
        CheckConstraint("kind in ('guardian','ministry')", name="kind"),
        CheckConstraint("status in ('due','sent','cancelled')", name="status"),
        UniqueConstraint("pupil_id", "kind", "absence_from"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_pupils.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(8))
    absence_from: Mapped[date] = mapped_column(Date)
    days: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(String(9))
    channel: Mapped[str | None] = mapped_column(String(16))  # app, letter, sms, ministry_system
    reference: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)


register_personal_data("attendance_marks", "pupil_id")
register_personal_data("attendance_notices", "pupil_id")
classify("attendance_marks", Classification.C3,
         "erased with the pupil: consent withdrawn, or the school's retention days after leaving")
classify("attendance_notices", Classification.C3,
         "erased with the pupil: consent withdrawn, or the school's retention days after leaving")
