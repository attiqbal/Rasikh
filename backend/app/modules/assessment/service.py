"""Questions other modules may ask assessment, kept small so they need not know its tables."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.assessment.models import ExamAttempt

LIVE_STATUSES = ("created", "in_progress", "break")


def has_active_mock(db: Session, student_id: UUID) -> bool:
    """True while a mock exam is open, during which no help of any kind is given."""
    return db.scalar(select(ExamAttempt.id).where(
        ExamAttempt.student_profile_id == student_id, ExamAttempt.mode == "mock",
        ExamAttempt.status.in_(LIVE_STATUSES)).limit(1)) is not None
