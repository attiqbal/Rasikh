"""What a student has paid for or been granted, decided on the server (invariant 1).

Two sources, either is enough:
- configuration: "all" switches a feature on for everyone (private testing only);
- the student's packages in billing (from a voucher code or given by the owner in Admin), when the
  caller passes a database session. A payment provider will add grants the same way.
"""

from uuid import UUID

from sqlalchemy.orm import Session

from app.config import Settings


def _granted(db: Session | None, student_id: UUID, feature: str) -> bool:
    if db is None:
        return False
    from app.modules.billing.service import active_features  # billing owns the grants

    return feature in active_features(db, student_id)


def has_ai_tutor(settings: Settings, student_id: UUID, db: Session | None = None) -> bool:
    return settings.ai_tutor_access == "all" or _granted(db, student_id, "ai_tutor")


def has_desmos(settings: Settings, student_id: UUID, db: Session | None = None) -> bool:
    """The Desmos graphing calculator is a paid extra. Examutor's own calculator is free for
    everyone and is never gated. The web app only shows what this says (invariant 1)."""
    return settings.desmos_access == "all" or _granted(db, student_id, "graphing_calculator")


def has_study_plan(settings: Settings, student_id: UUID, plan_id: str,
                   db: Session | None = None) -> bool:
    """Structured study plans are the paid package. The videos, readings, practice, flashcards and
    mocks they schedule stay free for every member; only the plan itself is gated here."""
    return (settings.study_plan_access == "all"
            or _granted(db, student_id, f"study_plan:{plan_id}"))
