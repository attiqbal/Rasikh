"""Who may use the tutor right now. One place, so the practice tutor and the lesson tutor
cannot disagree (invariant 1: the server decides, the web app only shows).

Two levels:
- the tutor itself (built-in, answers from stored written material): any student whose guardian
  has confirmed consent, never during a mock;
- the AI on top of it: also needs the AI add-on (entitlement), the guardian's separate AI-tutor
  consent and a configured provider. Without those the built-in tutor answers instead.
"""

from uuid import UUID

from sqlalchemy.orm import Session

from app.config import Settings
from app.core import entitlements
from app.modules.ai_gateway.provider import AIProvider, build_provider
from app.modules.assessment.service import has_active_mock
from app.modules.identity.service import IdentityService

NO_CONSENT = "A guardian must confirm consent first."
MOCK_OFF = "The tutor is off during a mock exam."


def block_reason(db: Session, identity: IdentityService, settings: Settings,
                 student_id: UUID) -> tuple[int, str] | None:
    """None when the tutor (built-in or AI) may be used, otherwise (HTTP status, message)."""
    if not identity.has_consent(student_id, "guardian_consent"):
        return 403, NO_CONSENT
    if has_active_mock(db, student_id):
        return 409, MOCK_OFF
    return None


def ai_provider_for(identity: IdentityService, settings: Settings,
                    student_id: UUID) -> AIProvider | None:
    """The AI to use for this student, or None for the built-in tutor."""
    if not (identity.has_consent(student_id, "ai_tutor")
            and entitlements.has_ai_tutor(settings, student_id, identity.db)):
        return None
    if settings.ai_provider == "stub" and settings.env != "development":
        return None  # the canned test provider is never shown to students as an "AI"
    return build_provider(settings.ai_provider, settings.ai_api_key, settings.ai_model,
                          settings.ai_timeout_s)
