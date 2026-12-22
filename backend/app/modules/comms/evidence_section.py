"""Weekly family messages in the school evidence pack (rating criterion 4.4): messages teachers
approved, how many reached a parent and how many were read. Aggregates only; hidden below the
school's minimum number of pupils."""

from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.comms.models import WeeklyMessage, WeeklyRead
from app.modules.tenancy.query import scoped


class ParentMessagesSection:
    key: str = "b5.parent_messages"
    criteria: tuple[str, ...] = ("4.4",)

    def build(self, db: Session, organisation_id: UUID, school_year: int,
              min_pupils: int) -> dict[str, Any]:
        sent = (WeeklyMessage.status == "sent",
                WeeklyMessage.week_start >= date(school_year, 8, 1),
                WeeklyMessage.week_start < date(school_year + 1, 8, 1))
        pupils, messages, weeks = db.execute(scoped(
            select(func.count(func.distinct(WeeklyMessage.pupil_id)), func.count(),
                   func.count(func.distinct(WeeklyMessage.week_start))).where(*sent),
            WeeklyMessage.organisation_id, {organisation_id})).one()
        if pupils < min_pupils:
            return {"has_evidence": bool(messages), "weeks": weeks, "hidden": "too_few_pupils"}
        delivered, read = db.execute(scoped(
            select(func.count(func.distinct(WeeklyRead.message_id)),
                   func.count(func.distinct(WeeklyRead.message_id)).filter(
                       WeeklyRead.read_at.is_not(None)))
            .join(WeeklyMessage, WeeklyMessage.id == WeeklyRead.message_id).where(*sent),
            WeeklyRead.organisation_id, {organisation_id})).one()
        return {"has_evidence": True, "hidden": None, "weeks": weeks,
                "pupils": pupils, "messages_sent": messages, "reached_a_parent": delivered,
                "read_by_a_parent": read,
                "read_share": round(read / delivered, 3) if delivered else None}
