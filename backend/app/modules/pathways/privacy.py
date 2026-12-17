"""PDPPL export and erase for pathways (registered with B0's privacy hook on import).

pathways_adjustments: C3 (decisions about one child's learning). Kept while the pupil is at the
school, erased with the pupil or on consent withdrawal. Teacher confirmations also wrote teacher
evidence through B7's sink, which B7's own privacy hook erases.
"""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.contracts.privacy import Classification, classify, register_personal_data
from app.modules.pathways.models import Adjustment


def export_adjustments(db: Session, pupil_id: UUID) -> Sequence[dict[str, Any]]:
    rows = db.scalars(select(Adjustment).where(Adjustment.pupil_id == pupil_id)
                      .order_by(Adjustment.seq))
    return [{"class_id": str(r.class_id), "standard_id": str(r.standard_id),
             "action": r.action, "reason": r.reason, "at": r.at.isoformat()} for r in rows]


def erase_adjustments(db: Session, pupil_id: UUID) -> int:
    res = db.execute(delete(Adjustment).where(Adjustment.pupil_id == pupil_id))
    return int(getattr(res, "rowcount", 0) or 0)


classify("pathways_adjustments", Classification.C3,
         "kept while the pupil is at the school; erased with the pupil or on consent withdrawal")
register_personal_data("pathways_adjustments", "pupil_id", export_adjustments,
                       erase_adjustments)
