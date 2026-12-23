"""The one-tap "how is my child doing this week" summary for a parent (B5 signature feature).

Deterministic and read-only: it gathers what the family already may see (the teacher-approved
weekly message, portfolio items shared this week, unread notices and messages) into one view.
No AI, no marks, no comparison with other children.
"""

from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from app.modules.comms import quiet
from app.modules.comms.service import CommsService
from app.modules.portfolio.service import PortfolioService


def family_week(comms: CommsService, portfolio: PortfolioService, parent_id: UUID,
                pupil_id: UUID, now: datetime) -> dict[str, Any]:
    weekly = comms.weekly_for_parent(parent_id, pupil_id, now)  # checks the parent link
    week = quiet.week_start(now)
    recent = [w for w in weekly if w["week_start"] >= (week - timedelta(days=7)).isoformat()]
    latest: dict[str, dict[str, Any]] = {}  # one message per subject, its newest
    for w in recent:
        latest.setdefault(w["subject"], w)
    items = portfolio.for_family(parent_id, pupil_id)["items"]
    since = datetime.combine(week, datetime.min.time(), quiet.SCHOOL_TZ)
    this_week = [i for i in items if datetime.fromisoformat(i["created_at"]) >= since]
    notices = comms.notices_for_parent(parent_id, pupil_id, now)
    threads = [t for t in comms.my_threads(parent_id, now) if t["pupil_id"] == str(pupil_id)]
    names = comms.directory.pupil_names(
        comms.directory.classes_of_pupil(pupil_id)[0].organisation_id, [pupil_id])
    return {
        "pupil_id": str(pupil_id), "pupil_name": names.get(pupil_id),
        "week_start": week.isoformat(),
        "weekly_message": recent[0] if recent else None,
        "weekly_messages": [latest[s] for s in sorted(latest)],
        "portfolio": {"added_this_week": len(this_week), "latest": this_week[:3]},
        "notices_unread": sum(1 for n in notices if not n["read"]),
        "notices_to_acknowledge": sum(1 for n in notices if n["needs_ack"]
                                      and not n["acknowledged"]),
        "messages_unread": sum(t["unread"] for t in threads),
    }
