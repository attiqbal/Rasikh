"""PDPPL export and erase for the gradebook (registered with B0's privacy hook when the models
module is imported).

Data classification (NCSA C0-C3) and retention:
- gradebook_entries, gradebook_audit, gradebook_groups: C3 (a child's marks and teaching groups,
  PDPPL Article 16 special nature). Kept while the pupil is at the school, then erased with the
  pupil (`privacy.pupil_retention_days_after_leaving`) or on consent withdrawal. Audit rows are
  never updated, and are deleted only here, with the pupil's entries. A group keeps its other
  members; the erased pupil is taken out, and a group left empty is deleted.
"""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.contracts.privacy import Classification, classify, register_personal_data
from app.modules.gradebook.models import AuditRow, Entry, Group



def _entry_ids(db: Session, pupil_id: UUID) -> list[UUID]:
    return list(db.scalars(select(Entry.id).where(Entry.pupil_id == pupil_id)))


def export_audit(db: Session, pupil_id: UUID) -> Sequence[dict[str, Any]]:
    ids = _entry_ids(db, pupil_id)
    if not ids:
        return []
    rows = db.scalars(select(AuditRow).where(AuditRow.entry_id.in_(ids))
                      .order_by(AuditRow.at, AuditRow.id))
    return [{"entry_id": str(r.entry_id), "action": r.action, "before": r.before,
             "after": r.after, "reason": r.reason, "at": r.at.isoformat()} for r in rows]


def erase_audit(db: Session, pupil_id: UUID) -> int:
    ids = _entry_ids(db, pupil_id)
    if not ids:
        return 0
    return db.execute(delete(AuditRow).where(AuditRow.entry_id.in_(ids))).rowcount or 0


def _groups_with(db: Session, pupil_id: UUID) -> list[Group]:
    return list(db.scalars(select(Group).where(Group.pupil_ids.contains([str(pupil_id)]))))


def export_groups(db: Session, pupil_id: UUID) -> Sequence[dict[str, Any]]:
    return [{"kind": g.kind, "standard_id": str(g.standard_id), "status": g.status,
             "created_at": g.created_at.isoformat()} for g in _groups_with(db, pupil_id)]


def erase_groups(db: Session, pupil_id: UUID) -> int:
    n = 0
    for g in _groups_with(db, pupil_id):
        rest = [p for p in g.pupil_ids if p != str(pupil_id)]
        if rest:
            g.pupil_ids = rest
        else:
            db.delete(g)
        n += 1
    db.flush()
    return n


# Registration order: parents first (erase runs in reverse, so audit rows go before entries).
register_personal_data("gradebook_entries", "pupil_id")
register_personal_data("gradebook_audit", "entry_id", export_audit, erase_audit)
register_personal_data("gradebook_groups", "pupil_ids", export_groups, erase_groups)

classify("gradebook_entries", Classification.C3, "kept while the pupil is at the school; erased with the pupil after privacy.pupil_retention_days_after_leaving or on consent withdrawal")
classify("gradebook_audit", Classification.C3, "kept while the pupil is at the school; erased with the pupil after privacy.pupil_retention_days_after_leaving or on consent withdrawal (with the entries)")
classify("gradebook_groups", Classification.C3, "kept while the pupil is at the school; erased with the pupil after privacy.pupil_retention_days_after_leaving or on consent withdrawal (pupil removed from the group)")
