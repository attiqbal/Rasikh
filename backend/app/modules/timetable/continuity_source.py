"""B1's answer to B8's `TimetableSource` port: a class's lesson slots on a given day, so closure
mode can turn the real timetable into a remote one.

Reads only this module's tables (and B2's class plans through `lessons.continuity_source`, for
the standards a planned lesson carries). Times are school-local (Asia/Qatar) and returned in UTC.
A two-week cycle has no start date in B1 yet, so week A is the odd ISO week and week B the even
one; a school-set cycle start can replace this rule later.
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.modules.continuity.ports import LessonSlot
from app.modules.lessons.continuity_source import planned_tags
from app.modules.schools.models import SchoolClass
from app.modules.tenancy.query import scoped
from app.modules.timetable.models import Allocation, Period, Slot, Subject
from app.modules.timetable.service import current_year

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

SCHOOL_TZ = ZoneInfo("Asia/Qatar")


def cycle_week(day: date) -> str:
    """Week "A" or "B" of a two-week cycle (odd ISO week = A)."""
    return "A" if day.isocalendar().week % 2 else "B"


class TimetableSlots:
    def slots_for(self, db: Session, class_id: uuid.UUID, day: date) -> Sequence[LessonSlot]:
        cls = db.get(SchoolClass, class_id)
        if cls is None:
            return []
        org = {cls.organisation_id}
        q = (scoped(select(Slot, Period, Subject, Allocation), Slot.organisation_id, org)
             .join(Period, Period.id == Slot.period_id)
             .join(Allocation, Allocation.id == Slot.allocation_id)
             .join(Subject, Subject.id == Allocation.subject_id)
             .where(Slot.class_id == class_id, Slot.academic_year == current_year(day),
                    Period.weekday == day.isoweekday(), Period.kind == "lesson",
                    Allocation.ended_at.is_(None),
                    Slot.week.in_(("all", cycle_week(day))))
             .order_by(Period.seq))
        rows = db.execute(q).all()
        tags = planned_tags(db, cls.organisation_id, class_id, day,
                            [slot.id for slot, *_ in rows])
        out: list[LessonSlot] = []
        for slot, period, subject, alloc in rows:
            start = datetime.combine(day, period.starts_at, SCHOOL_TZ).astimezone(UTC)
            end = datetime.combine(day, period.ends_at, SCHOOL_TZ).astimezone(UTC)
            out.append(LessonSlot(
                slot_ref=str(slot.id), class_id=class_id,
                subject=(subject.standards_subject or subject.code)[:40],
                starts_at=start, ends_at=end, teacher_id=alloc.teacher_id,
                tags=tuple(tags.get(slot.id, ()))))
        return out


SOURCE = TimetableSlots()
