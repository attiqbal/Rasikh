"""Service interface of admin_audit: other modules record events through this."""

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.admin_audit.models import AuditEvent


def record(
    session: Session,
    actor_user_id: UUID | None,
    action: str,
    target_type: str,
    target_id: str,
    detail: dict[str, Any] | None = None,
) -> None:
    """Append an audit event. `detail` must not contain answers, tokens or message bodies."""
    session.add(
        AuditEvent(actor_user_id=actor_user_id, action=action, target_type=target_type,
                   target_id=target_id, detail=detail)
    )
