"""The daily retention job: everything the retention policy says happens "by itself".

    python -m app.privacy.job              run every step and print how many rows each touched
    python -m app.privacy.job --dry-run    the same, then undo it (to see what a run would do)
    python -m app.privacy.job --deletions  list what was erased in the last 40 days (ids only)
    python -m app.privacy.job --redelete   read such a list on stdin and erase those again
                                           (used after restoring a backup, so that data deleted
                                           since the backup does not come back)

On the server, cron runs it once a night through deploy/retention.sh. Until the owner sets
EXAMUTOR_RETENTION_ENABLED=true it runs in report-only mode: it prints what it would do, changes
nothing and sends no email ("mode": "report_only" in the output). Every step is safe to
repeat, and a step that fails is reported and does not stop the others. The output holds counts
and ids only, never an email address or a name (invariant 8).
"""

import json
import logging
import sys
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.core.email import EmailSender, FakeEmailSender, build_email_sender
from app.db import make_engine
from app.modules.admin_audit import service as audit
from app.modules.admin_audit.models import AuditEvent
from app.modules.ai_gateway import tutor
from app.modules.billing import housekeeping as billing_housekeeping
from app.modules.copilot import service as copilot
from app.modules.files import retention as files_retention
from app.modules.identity import sso_service  # b2031/B4
from app.modules.identity.models import StudentProfile, User
from app.modules.identity.retention import AccountRetention
from app.modules.identity.service import IdentityService
from app.modules.interop import lti
from app.modules.privacy import access as privacy_access
from app.modules.privacy import breaches as privacy_breaches
from app.modules.reading_fluency.jobs import purge_recordings as purge_readings
from app.modules.safeguarding.service import purge_expired as safeguarding_purge
from app.modules.schools import retention as school_retention
from app.modules.wellbeing.jobs import purge_answers as purge_wellbeing
from app.privacy import notices

log = logging.getLogger("examutor.retention")
DELETION_ACTIONS = ("student_deleted", "account_purged", "unverified_signup_deleted")
LEDGER_DAYS = 40  # a little longer than the 35 days a backup is kept


def retention(db: Session, mailer: EmailSender, settings: Settings) -> AccountRetention:
    return AccountRetention(IdentityService(db, mailer, settings), tutor.erase_student)


def run(db: Session, mailer: EmailSender, settings: Settings,
        at: datetime | None = None) -> dict[str, Any]:
    """Run every step, each in its own savepoint. Returns the counts."""
    t = at or datetime.now(UTC)
    accounts = retention(db, mailer, settings)
    steps: list[tuple[str, Callable[[], Any]]] = [
        ("tutor_conversations", lambda: tutor.purge_expired(db, t)),
        ("unverified_signups_deleted", lambda: accounts.purge_unverified(t)),
        ("consent_reminders_sent", lambda: accounts.remind_unconfirmed_students(t)),
        ("unconfirmed_students_deleted", lambda: accounts.purge_unconfirmed_students(t)),
        ("inactive_warned_closed", lambda: list(accounts.inactive(t))),
        ("closed_accounts_erased", lambda: accounts.purge_closed(t)),
        ("turning_18_notices_handovers", lambda: list(accounts.turning_18(t))),
        ("expired_sessions_links_consents_deleted", lambda: accounts.housekeeping(t)),
        ("audit_events_deleted", lambda: audit.purge_old(db, t)),
        ("exam_feedback_emails_sent", lambda: accounts.identity.due_result_emails()),
        ("guardian_safety_notice", lambda: notices.safety_alert_notice(db, mailer, settings)),
        ("billing_housekeeping", lambda: billing_housekeeping.run(db, mailer, settings, t)),
        ("school_pupils_erased", lambda: school_retention.purge_pupils(db, t)),
        # ---- B0 (Rasikh 2031): begin ----
        ("files_expired_deleted", lambda: files_retention.purge_expired(db, t)),
        ("access_log_entries_deleted", lambda: privacy_access.purge_old(db, t)),
        ("breaches_needing_action", lambda: len(privacy_breaches.overdue(db, t))),
        # ---- B0 (Rasikh 2031): end ----
        ("copilot_logs_deleted", lambda: copilot.purge_expired(db, t)),
        ("welfare_cases_deleted", lambda: safeguarding_purge(db, t)),
        ("reading_recordings_deleted", lambda: purge_readings(db, accounts.identity, t)),
        ("wellbeing_answers_deleted", lambda: purge_wellbeing(db, accounts.identity, t)),
        ("lti_login_states_deleted", lambda: lti.purge_expired(db, t)),
        # --- b2031/B4 ---
        ("sso_mfa_housekeeping", lambda: sso_service.housekeeping(db, t)),
        # --- end B4 ---
    ]
    # ---- B8 (Rasikh 2031): begin ----
    from app.modules.continuity import jobs as continuity_jobs
    steps.append(("b8_continuity", lambda: continuity_jobs.nightly(db, accounts.identity, t)))
    # ---- B8 (Rasikh 2031): end ----
    out: dict[str, Any] = {"at": t.isoformat(), "failed": []}
    for name, step in steps:
        point = db.begin_nested()
        try:
            out[name] = step()
            point.commit()
        except Exception:
            point.rollback()
            out["failed"].append(name)
            log.exception("retention step %s failed", name)
    return out


def deletions(db: Session, days: int = LEDGER_DAYS) -> list[dict[str, Any]]:
    """What was erased lately, as ids: the list a restore replays. No personal data."""
    since = datetime.now(UTC) - timedelta(days=days)
    out = []
    for e in db.scalars(select(AuditEvent).where(
            AuditEvent.action.in_(DELETION_ACTIONS), AuditEvent.at >= since)
            .order_by(AuditEvent.id)):
        if e.action == "student_deleted":
            out.append({"student": e.target_id, "at": e.at.isoformat()})
        else:
            out.append({"account": e.target_id, "at": e.at.isoformat(),
                        "students": (e.detail or {}).get("students", [])})
    return out


def redelete(db: Session, mailer: EmailSender, settings: Settings,
             entries: list[dict[str, Any]]) -> dict[str, int]:
    """After a restore: erase again whatever the list says was erased. Unknown ids are skipped,
    so running it twice (or against a database that never lost the deletions) changes nothing."""
    accounts = retention(db, mailer, settings)
    t = datetime.now(UTC)
    students = accounts_done = 0
    for entry in entries:
        for sid in [entry.get("student"), *entry.get("students", [])]:
            profile = db.get(StudentProfile, UUID(sid)) if sid else None
            if profile is not None:
                audit.record(db, None, "student_deleted", "student_profile", str(profile.id),
                             {"reason": "deleted_again_after_restore"})
                accounts._delete_profile(profile)
                students += 1
        uid = entry.get("account")
        user = db.get(User, UUID(uid)) if uid else None
        if user is not None and user.purged_at is None:
            accounts._purge(user, t, "account_purged", notify=False)
            accounts_done += 1
    db.flush()
    return {"students_deleted_again": students, "accounts_erased_again": accounts_done}


def report_only(settings: Settings, argv: list[str]) -> bool:
    """Deleting is switched on by the owner (EXAMUTOR_RETENTION_ENABLED=true). Until then, and
    with --dry-run, the job reports what it would do and changes nothing."""
    return "--dry-run" in argv or not settings.retention_enabled


def main(argv: list[str]) -> int:
    logging.basicConfig(level=logging.INFO)
    settings = get_settings()
    with sessionmaker(make_engine())() as db:
        if "--deletions" in argv:
            for entry in deletions(db):
                print(json.dumps(entry, sort_keys=True))
            return 0
        if "--redelete" in argv:
            entries = [json.loads(line) for line in sys.stdin if line.strip()]
            result: dict[str, Any] = redelete(db, build_email_sender(), settings, entries)
        else:
            # A dry run must not send real emails: collect them instead.
            dry = report_only(settings, argv)
            result = run(db, FakeEmailSender() if dry else build_email_sender(), settings)
            result["mode"] = "report_only" if dry else "live"
        if report_only(settings, argv) and "--redelete" not in argv:
            db.rollback()
        else:
            db.commit()
    print(json.dumps(result, sort_keys=True))
    return 1 if result.get("failed") else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
