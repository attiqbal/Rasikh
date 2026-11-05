"""What a student has paid for or been granted, decided on the server (invariant 1).

Billing does not exist yet, so access comes from configuration: "off" for everyone, or "all" for a
private test. When billing arrives it replaces `_paid` and nothing else changes for callers.
"""

from uuid import UUID

from app.config import Settings


def has_ai_tutor(settings: Settings, student_id: UUID) -> bool:
    return settings.ai_tutor_access == "all"


def has_desmos(settings: Settings, student_id: UUID) -> bool:
    """The Desmos graphing calculator is a paid extra. Examutor's own calculator is free for
    everyone and is never gated. The web app only shows what this says (invariant 1)."""
    return settings.desmos_access == "all"


def has_study_plan(settings: Settings, student_id: UUID, plan_id: str) -> bool:
    """Structured study plans are the paid package. The videos, readings, practice, flashcards and
    mocks they schedule stay free for every member; only the plan itself is gated here."""
    return settings.study_plan_access == "all"
