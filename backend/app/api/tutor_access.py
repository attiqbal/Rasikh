"""Who may use the AI tutor right now. One place, so the practice tutor and the lesson tutor
cannot disagree (invariant 1: the server decides, the web app only shows)."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.config import Settings
from app.core import entitlements
from app.modules.assessment.service import has_active_mock
from app.modules.identity.service import IdentityService

NOT_ON = "The AI tutor is not switched on for this student."
MOCK_OFF = "The tutor is off during a mock exam."


def block_reason(db: Session, identity: IdentityService, settings: Settings,
                 student_id: UUID) -> tuple[int, str] | None:
    """None when the tutor may be used, otherwise (HTTP status, message)."""
    if not (identity.has_consent(student_id, "guardian_consent")
            and identity.has_consent(student_id, "ai_tutor")
            and entitlements.has_ai_tutor(settings, student_id)):
        return 403, NOT_ON
    if has_active_mock(db, student_id):
        return 409, MOCK_OFF
    return None
