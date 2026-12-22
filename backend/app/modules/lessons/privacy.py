"""PDPPL export and erase for lessons_pupil_ink (registered with B0's privacy hook when the
models module is imported). A child's handwriting is C3: export lists each page; erase deletes
the strokes from the Doha-region store, then the rows."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.contracts import files as cfiles
from app.modules.contracts.privacy import register_personal_data
from app.modules.lessons.models import PupilInk


def export_ink(db: Session, pupil_id: UUID) -> Sequence[dict[str, Any]]:
    rows = db.scalars(select(PupilInk).where(PupilInk.pupil_id == pupil_id)
                      .order_by(PupilInk.updated_at))
    return [{"kind": r.kind, "plan_id": str(r.plan_id) if r.plan_id else None, "ref": r.ref,
             "file_id": str(r.file_id), "strokes": r.strokes, "tries": r.tries,
             "updated_at": r.updated_at.isoformat()} for r in rows]


def erase_ink(db: Session, pupil_id: UUID) -> int:
    rows = list(db.scalars(select(PupilInk).where(PupilInk.pupil_id == pupil_id)))
    if rows:
        store = cfiles.file_store(db)
        for r in rows:
            store.delete(r.file_id, organisation_id=r.organisation_id, actor_id=None)
    db.execute(delete(PupilInk).where(PupilInk.pupil_id == pupil_id))
    return len(rows)


register_personal_data("lessons_pupil_ink", "pupil_id", export_ink, erase_ink)
