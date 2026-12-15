"""PDPPL export and erase for B3's assignment tables (registered with B0's privacy hook when the
models module is imported).

Data classification (NCSA C0-C3) and retention:
- assignments_rubrics, assignments_assignments: C1 (school internal). Kept while the school is a
  customer; no pupil data.
- assignments_submissions, assignments_feedback, assignments_next_step_responses: C3 (a child's
  work and marks, PDPPL Article 16 special nature). Kept while the pupil is at the school, then
  erased with the pupil (`privacy.pupil_retention_days_after_leaving`) or on consent withdrawal.
  Submission files and spoken-feedback recordings are deleted from the Doha-region store.
"""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.assignments.models import Feedback, NextStepResponse, Submission
from app.modules.contracts import files as cfiles
from app.modules.contracts.privacy import Classification, classify, register_personal_data



def export_submissions(db: Session, pupil_id: UUID) -> Sequence[dict[str, Any]]:
    rows = db.scalars(select(Submission).where(Submission.pupil_id == pupil_id)
                      .order_by(Submission.created_at))
    return [{"assignment_id": str(s.assignment_id), "status": s.status, "round": s.round,
             "text": s.text, "file_ids": s.file_ids, "late": s.late,
             "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None}
            for s in rows]


def erase_submissions(db: Session, pupil_id: UUID) -> int:
    """Delete the pupil's submission files from the store, then the rows."""
    rows = list(db.scalars(select(Submission).where(Submission.pupil_id == pupil_id)))
    store = cfiles.file_store(db) if any(s.file_ids for s in rows) else None
    for s in rows:
        for fid in s.file_ids:
            assert store is not None
            store.delete(UUID(fid), organisation_id=s.organisation_id, actor_id=None)
    db.execute(delete(Submission).where(Submission.pupil_id == pupil_id))
    return len(rows)


def export_feedback(db: Session, pupil_id: UUID) -> Sequence[dict[str, Any]]:
    rows = db.scalars(select(Feedback).where(Feedback.pupil_id == pupil_id,
                                             Feedback.released_at.is_not(None))
                      .order_by(Feedback.created_at))
    return [{"assignment_id": str(f.assignment_id), "round": f.round, "comment": f.comment,
             "next_steps": f.next_steps, "levels": f.levels, "points": f.points,
             "max_points": f.max_points, "released_at": f.released_at.isoformat()
             if f.released_at else None} for f in rows]


register_personal_data("assignments_submissions", "pupil_id", export_submissions,
                       erase_submissions)
def erase_feedback(db: Session, pupil_id: UUID) -> int:
    """Delete spoken-feedback recordings from the store, then the rows (and their responses)."""
    rows = list(db.scalars(select(Feedback).where(Feedback.pupil_id == pupil_id)))
    if any(f.voice_file_id for f in rows):
        store = cfiles.file_store(db)
        for f in rows:
            if f.voice_file_id is not None:
                store.delete(f.voice_file_id, organisation_id=f.organisation_id, actor_id=None)
    ids = [f.id for f in rows]
    if ids:
        db.execute(delete(NextStepResponse).where(NextStepResponse.feedback_id.in_(ids)))
    db.execute(delete(Feedback).where(Feedback.pupil_id == pupil_id))
    return len(rows)


register_personal_data("assignments_feedback", "pupil_id", export_feedback, erase_feedback)
register_personal_data("assignments_next_step_responses", "pupil_id")

classify("assignments_rubrics", Classification.C1, "kept while the school is a customer; no pupil data")
classify("assignments_assignments", Classification.C1, "kept while the school is a customer; no pupil data")
classify("assignments_submissions", Classification.C3, "kept while the pupil is at the school; erased with the pupil after privacy.pupil_retention_days_after_leaving or on consent withdrawal; files deleted from the store")
classify("assignments_feedback", Classification.C3, "kept while the pupil is at the school; erased with the pupil after privacy.pupil_retention_days_after_leaving or on consent withdrawal")
classify("assignments_next_step_responses", Classification.C3, "kept while the pupil is at the school; erased with the pupil after privacy.pupil_retention_days_after_leaving or on consent withdrawal")
