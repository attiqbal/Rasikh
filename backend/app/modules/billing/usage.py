"""How much of a package has been used, for the refund rule in Terms 9.3.

Rule `refund-usage-v1` (deterministic code, versioned; invariant 1 and 3): a package that is more
than 20% used is not refunded. Usage is the larger of the share of the access period that has
passed and, for a package with the AI tutor, the share of its AI replies already used. The
owner decides each refund; this only gives the number.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.ai_gateway import builtin
from app.modules.ai_gateway.models import TutorInteraction
from app.modules.billing.models import Grant

RULE = "refund-usage-v1"
REFUNDABLE_UP_TO_PERCENT = 20
AI_REPLIES_SOLD = 300  # "up to 300 AI replies" on the AI add-on


def usage(db: Session, grant: Grant | None, at: datetime) -> dict[str, Any]:
    if grant is None:
        return {"percent": 0, "basis": "none", "refundable": True, "rule": RULE}
    percent, basis = 0, "time"
    if grant.ends_at is not None and grant.ends_at > grant.starts_at:
        total = (grant.ends_at - grant.starts_at).total_seconds()
        gone = min(max((at - grant.starts_at).total_seconds(), 0.0), total)
        percent = -int(-gone * 100 // total)  # round up
    if "ai_tutor" in (grant.features or []):
        used = db.scalar(select(func.count()).select_from(TutorInteraction).where(
            TutorInteraction.student_profile_id == grant.student_profile_id,
            TutorInteraction.created_at >= grant.starts_at,
            TutorInteraction.outcome == "served",
            TutorInteraction.model != builtin.MODEL_LABEL)) or 0
        ai = min(100, -int(-used * 100 // AI_REPLIES_SOLD))
        if ai > percent:
            percent, basis = ai, "ai_replies"
    return {"percent": percent, "basis": basis,
            "refundable": percent <= REFUNDABLE_UP_TO_PERCENT, "rule": RULE}
