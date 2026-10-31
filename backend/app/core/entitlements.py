"""What a student has paid for or been granted, decided on the server (invariant 1).

Billing does not exist yet, so access comes from configuration: "off" for everyone, or "all" for a
private test. When billing arrives it replaces `_paid` and nothing else changes for callers.
"""

from uuid import UUID

from app.config import Settings


def has_ai_tutor(settings: Settings, student_id: UUID) -> bool:
    return settings.ai_tutor_access == "all"
