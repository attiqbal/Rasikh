"""One-time notices to guardians, sent by the nightly retention job.

`safety_alert_notice` tells guardians who consented before the tutor safety alert existed that we
now email them if the tutor shows their child its safety message. A guardian is told once (an
audit event records it), so the job can run every night.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.email import EmailDeliveryError, EmailSender
from app.core.mail import MailContext
from app.core.mail import catalog as mail
from app.modules.admin_audit import service as audit
from app.modules.admin_audit.models import AuditEvent
from app.modules.identity.models import StudentProfile, User
from app.modules.identity.service import IdentityService

ACTION = "notice.safety_alert_sent"


def safety_alert_notice(db: Session, mailer: EmailSender, settings: Settings) -> dict[str, Any]:
    identity = IdentityService(db, mailer, settings)
    told = set(db.scalars(select(AuditEvent.target_id).where(AuditEvent.action == ACTION)))
    by_guardian: dict[Any, list[str]] = {}
    for p in db.scalars(select(StudentProfile).where(StudentProfile.guardian_user_id.is_not(None))):
        if p.login_user_id == p.guardian_user_id or str(p.guardian_user_id) in told:
            continue  # an adult on their own account has no guardian to tell
        if identity.has_consent(p.id, "guardian_consent"):
            by_guardian.setdefault(p.guardian_user_id, []).append(p.nickname)
    sent = failed = 0
    ctx = MailContext.from_settings(settings)
    for gid, names in by_guardian.items():
        user = db.get(User, gid)
        if user is None or user.status != "active":
            continue
        try:
            mailer.send(mail.build(ctx, "safety_alert_notice", user.email,
                                   students=" and ".join(names)))
        except EmailDeliveryError:
            failed += 1
            continue
        audit.record(db, None, ACTION, "user", str(gid))
        sent += 1
    return {"sent": sent, "failed": failed}
