"""identity retention: closing accounts, erasing them, and the clean-up the retention policy
promises (docs/legal/data-retention-policy.md). Everything here is deterministic code run by the
daily job (app/privacy/job.py) or by the account holder; each step is safe to repeat.

- Closed accounts: personal data erased 14 days after closing (the policy allows 30). The user
  row is kept as an empty shell, because consent records (kept 6 years) and billing records
  (kept as tax law requires) point at it; its email, password and sign-ins are removed.
- Sign-ups whose email was never confirmed, and students whose guardian never confirmed: erased
  after 7 days.
- Accounts nobody has signed in to: warned at about 23 months, closed at 24.
- Turning 18: both sides are emailed about 30 days ahead; once the month has passed the student
  takes over their own account unless they asked to keep the guardian linked.
"""

import logging
from collections.abc import Callable
from datetime import date, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, exists, select
from sqlalchemy.orm import Session

from app.core.mail import Spec
from app.core.mail import catalog as mail
from app.core.models import IdempotencyKey
from app.modules.admin_audit import service as audit
from app.modules.identity import security
from app.modules.identity.models import (
    AuthSession,
    ConsentRecord,
    EmailToken,
    ExternalLogin,
    LoginState,
    StudentProfile,
    User,
)
from app.modules.identity.service import (
    AuthError,
    IdentityService,
    InvalidInput,
    NotFound,
    now,
)

log = logging.getLogger("examutor.retention")

PURGE_AFTER = timedelta(days=14)        # closed account -> erased (policy: within 30 days)
UNCONFIRMED_AFTER = timedelta(days=7)   # email or guardian consent never confirmed
CONSENT_REMINDER_AFTER = timedelta(days=5)  # one reminder before a waiting student is removed
WARN_AFTER = timedelta(days=700)        # about 23 months without a sign-in
CLOSE_AFTER = timedelta(days=730)       # 24 months
NOTICE = timedelta(days=28)             # at least this long between the warning and closing
TURNING_18_NOTICE = timedelta(days=30)
CONSENT_KEEP = timedelta(days=6 * 365 + 2)  # 6 years after the account was erased
STALE = timedelta(days=30)              # expired sessions and one-time links are removed after

Eraser = Callable[[Session, UUID], int]


def day(d: date | datetime) -> str:
    return f"{d.day} {d:%B %Y}"


def next_month(d: date) -> date:
    return date(d.year + (d.month == 12), d.month % 12 + 1, 1)


class AccountRetention:
    def __init__(self, identity: IdentityService, erase_student: Eraser | None = None) -> None:
        self.identity = identity
        self.db = identity.db
        # Learner data kept outside the profile's cascade (tutor conversations) is erased by the
        # caller's function, so identity does not reach into another module's tables.
        self.erase_student = erase_student or (lambda _db, _id: 0)

    # ---- closing ---------------------------------------------------------------------------
    def is_child_login(self, user: User) -> bool:
        """Signs in to a profile that a parent's account looks after."""
        return bool(self.db.scalar(select(exists().where(
            StudentProfile.login_user_id == user.id,
            StudentProfile.guardian_user_id.is_not(None),
            StudentProfile.guardian_user_id != user.id))))

    def request_close(self, user: User, password: str | None) -> datetime:
        """The account holder closes their own account. Returns the day its data is erased."""
        if user.role not in ("guardian", "student"):
            raise InvalidInput("Staff accounts are closed by the owner, not from this page.")
        if self.is_child_login(user):
            raise InvalidInput("Ask your parent or guardian to close the family account.")
        if user.password_hash and not security.verify_password(user.password_hash,
                                                               password or ""):
            raise AuthError
        return self.close(user, "asked") + PURGE_AFTER

    def close(self, user: User, reason: str, at: datetime | None = None) -> datetime:
        """Lock the account and every child sign-in under it. Repeating it changes nothing."""
        if user.status == "closed" and user.closed_at is not None:
            return user.closed_at
        t = at or now()
        kids = list(self.db.scalars(
            select(User).join(StudentProfile, StudentProfile.login_user_id == User.id).where(
                StudentProfile.guardian_user_id == user.id, User.id != user.id,
                User.status != "closed")))
        for u in (user, *kids):
            u.status, u.closed_at = "closed", t
            self.identity.revoke_all_sessions(u.id)
        audit.record(self.db, user.id if reason == "asked" else None, "account_closed", "user",
                     str(user.id), {"reason": reason, "child_logins": len(kids)})
        self.db.flush()
        self._send(user.email, mail.account_closed(
            self.identity._mail, delete_on=day(t + PURGE_AFTER), inactive=reason == "inactive"))
        return t

    def reopen(self, user: User) -> None:
        """Undo a close before the data is erased (the owner does this for a support request)."""
        if user.status != "closed" or user.purged_at is not None or user.closed_at is None:
            raise InvalidInput("Only a closed account whose data is still there can be reopened.")
        closed_at = user.closed_at
        kids = list(self.db.scalars(
            select(User).join(StudentProfile, StudentProfile.login_user_id == User.id).where(
                StudentProfile.guardian_user_id == user.id, User.id != user.id,
                User.status == "closed", User.closed_at == closed_at,
                User.purged_at.is_(None))))
        for u in (user, *kids):
            u.status, u.closed_at = "active", None
            u.last_active_at, u.inactivity_warned_at = now(), None
        audit.record(self.db, None, "account_reopened", "user", str(user.id), {"by": "server"})
        self.db.flush()

    # ---- erasing ---------------------------------------------------------------------------
    def purge_closed(self, t: datetime) -> int:
        """Erase accounts closed 14 or more days ago."""
        users = list(self.db.scalars(select(User).where(
            User.status == "closed", User.purged_at.is_(None),
            User.closed_at <= t - PURGE_AFTER).order_by(User.closed_at, User.id)))
        done = 0
        for user in users:
            if user.purged_at is None and not self.is_child_login(user):
                self._purge(user, t, "account_purged", notify=True)
                done += 1
        # A child sign-in closed without its family (not possible from the app): only the
        # sign-in goes; the profile stays with the parent.
        for user in users:
            if user.purged_at is None:
                self._purge(user, t, "account_purged", notify=False)
                done += 1
        return done

    def purge_unverified(self, t: datetime) -> int:
        """Erase sign-ups whose email was never confirmed within 7 days."""
        users = list(self.db.scalars(select(User).where(
            User.status == "pending", User.email_verified_at.is_(None),
            User.purged_at.is_(None), User.created_at <= t - UNCONFIRMED_AFTER)))
        for user in users:
            self._purge(user, t, "unverified_signup_deleted", notify=False)
        return len(users)

    def remind_unconfirmed_students(self, t: datetime) -> int:
        """Once, after about 5 days: tell the guardian a student is still waiting for consent
        and that it will be removed, with a fresh link that works for another 7 days."""
        confirmed = exists().where(ConsentRecord.student_profile_id == StudentProfile.id,
                                   ConsentRecord.kind == "guardian_consent",
                                   ConsentRecord.granted.is_(True))
        profiles = list(self.db.scalars(select(StudentProfile).where(
            StudentProfile.created_at <= t - CONSENT_REMINDER_AFTER,
            StudentProfile.created_at > t - UNCONFIRMED_AFTER - CONSENT_REMINDER_AFTER,
            StudentProfile.consent_reminded_at.is_(None), StudentProfile.deleted_at.is_(None),
            StudentProfile.guardian_user_id.is_not(None), ~confirmed)))
        sent = 0
        for p in profiles:
            guardian = self.db.get(User, p.guardian_user_id) if p.guardian_user_id else None
            if guardian is None or guardian.status != "active":
                continue
            p.consent_reminded_at = t  # mark first so a mail failure never repeats it
            self.db.flush()
            self.identity._cancel_tokens(guardian.id, "guardian_consent", p.id)
            nickname = p.nickname

            def build(link: str, nickname: str = nickname) -> Spec:
                return mail.guardian_consent_reminder(
                    self.identity._mail, student=nickname, link=link,
                    days_valid=self.identity._hours("guardian_consent") // 24)

            try:
                self.identity._issue_email_link(
                    guardian, "guardian_consent", guardian.email, f"/consent/{p.id}", build,
                    profile_id=p.id)
                sent += 1
            except Exception:  # noqa: BLE001
                log.warning("could not send the consent reminder")
        return sent

    def purge_unconfirmed_students(self, t: datetime) -> int:
        """Erase students whose guardian never confirmed consent: older than 7 days, no consent
        on record and no consent link still open."""
        confirmed = exists().where(ConsentRecord.student_profile_id == StudentProfile.id,
                                   ConsentRecord.kind == "guardian_consent",
                                   ConsentRecord.granted.is_(True))
        open_link = exists().where(EmailToken.student_profile_id == StudentProfile.id,
                                   EmailToken.purpose == "guardian_consent",
                                   EmailToken.used_at.is_(None), EmailToken.expires_at > t)
        profiles = list(self.db.scalars(select(StudentProfile).where(
            StudentProfile.created_at <= t - UNCONFIRMED_AFTER, ~confirmed, ~open_link)))
        for p in profiles:
            audit.record(self.db, None, "student_deleted", "student_profile", str(p.id),
                         {"reason": "consent_not_confirmed"})
            self._delete_profile(p)
        self.db.flush()
        return len(profiles)

    def _purge(self, user: User, t: datetime, action: str, notify: bool) -> None:
        mine = list(self.db.scalars(select(StudentProfile).where(
            (StudentProfile.guardian_user_id == user.id)
            | ((StudentProfile.login_user_id == user.id)
               & StudentProfile.guardian_user_id.is_(None)))))
        child_ids = {p.login_user_id for p in mine
                     if p.login_user_id is not None and p.login_user_id != user.id}
        student_ids = [str(p.id) for p in mine]
        for p in mine:
            self._delete_profile(p)
        for p in self.db.scalars(select(StudentProfile).where(
                StudentProfile.login_user_id == user.id)):
            p.login_user_id = None  # someone else's family: only this sign-in is removed
        self.db.flush()
        if notify and user.email_verified_at is not None:
            self._send(user.email, mail.deletion_complete(self.identity._mail))
        for u in (user, *(self.db.get(User, cid) for cid in sorted(child_ids, key=str))):
            if u is not None and u.purged_at is None:
                self._scrub(u, t)
        # Ids only: the audit trail must not keep what was just erased.
        audit.record(self.db, None, action, "user", str(user.id),
                     {"students": student_ids, "child_logins": len(child_ids)})
        self.db.flush()

    def _delete_profile(self, profile: StudentProfile) -> None:
        self.erase_student(self.db, profile.id)
        self.db.delete(profile)  # exam, practice, plan and package rows cascade

    def _scrub(self, user: User, t: datetime) -> None:
        for model in (AuthSession, EmailToken, ExternalLogin, IdempotencyKey):
            self.db.execute(delete(model).where(model.user_id == user.id))
        user.email = f"deleted-{user.id}@deleted.invalid"
        user.password_hash = None
        user.status = "closed"
        user.closed_at = user.closed_at or t
        user.purged_at = t

    # ---- accounts nobody uses ---------------------------------------------------------------
    def inactive(self, t: datetime) -> tuple[int, int]:
        """Warn accounts unused for about 23 months, close those unused for 24. A family counts
        as used when the parent or any child signed in. Returns (warned, closed)."""
        warned = closed = 0
        candidates = self.db.scalars(select(User).where(
            User.status == "active", User.role.in_(("guardian", "student")),
            User.purged_at.is_(None),
            (User.last_active_at.is_(None) & (User.created_at <= t - WARN_AFTER))
            | (User.last_active_at <= t - WARN_AFTER)))
        for user in list(candidates):
            if self.is_child_login(user):
                continue
            last = user.last_active_at or user.created_at
            for kid_last in self.db.execute(
                    select(User.last_active_at, User.created_at)
                    .join(StudentProfile, StudentProfile.login_user_id == User.id)
                    .where(StudentProfile.guardian_user_id == user.id, User.id != user.id)):
                last = max(last, kid_last[0] or kid_last[1])
            if last > t - WARN_AFTER:
                continue
            if user.inactivity_warned_at is None:
                user.inactivity_warned_at = t
                self.db.flush()
                self._send(user.email, mail.inactivity_warning(
                    self.identity._mail, close_on=day(max(last + CLOSE_AFTER, t + NOTICE))))
                warned += 1
            elif last <= t - CLOSE_AFTER and user.inactivity_warned_at <= t - NOTICE:
                self.close(user, "inactive", t)
                closed += 1
        return warned, closed

    # ---- turning 18 ------------------------------------------------------------------------
    def turning_18(self, t: datetime) -> tuple[int, int]:
        """Email the guardian and the student about 30 days before the month the student turns
        18, and hand the account over once that month has passed. Returns (notices, handovers).
        """
        today = t.date()
        notices = handovers = 0
        for p in list(self.db.scalars(select(StudentProfile).where(
                StudentProfile.turns_18_on.is_not(None), StudentProfile.deleted_at.is_(None),
                StudentProfile.turns_18_on <= today + TURNING_18_NOTICE))):
            turns = p.turns_18_on
            if turns is None:
                continue
            if p.turning_18_notified_at is None:
                p.turning_18_notified_at = t
                self.db.flush()
                if today < next_month(turns):  # too late to announce is not announced
                    self._notify_18(p, max((turns - today).days, 0))
                    notices += 1
            if today >= next_month(turns):
                handovers += self._come_of_age(p)
        return notices, handovers

    def _notify_18(self, p: StudentProfile, days: int) -> None:
        guardian = self.db.get(User, p.guardian_user_id) if p.guardian_user_id else None
        student = self.db.get(User, p.login_user_id) if p.login_user_id else None
        if guardian is not None and guardian.status == "active":
            self._send(guardian.email, mail.turning_18(
                self.identity._mail, student=p.nickname, is_guardian=True, days=days))
        if student is not None and student.status == "active" and student.id != (
                guardian.id if guardian else None):
            self._send(student.email, mail.turning_18(
                self.identity._mail, student=p.nickname, is_guardian=False, days=days))

    def _come_of_age(self, p: StudentProfile) -> int:
        p.age_band = "18+"
        if p.login_user_id is None or p.login_user_id == p.guardian_user_id:
            return 0  # no sign-in of their own yet: handed over once they have one
        p.turns_18_on = None
        guardian = self.db.get(User, p.guardian_user_id) if p.guardian_user_id else None
        student = self.db.get(User, p.login_user_id)
        if p.keep_guardian_linked:
            audit.record(self.db, None, "student_turned_18", "student_profile", str(p.id),
                         {"guardian": "kept"})
            return 1
        self._end_guardian_link(p, None)
        if student is not None and student.status == "active":
            self._send(student.email, mail.account_handover(
                self.identity._mail, student=p.nickname, is_guardian=False))
        if guardian is not None and guardian.status == "active" and (
                student is None or guardian.id != student.id):
            self._send(guardian.email, mail.account_handover(
                self.identity._mail, student=p.nickname, is_guardian=True))
        return 1

    def _end_guardian_link(self, p: StudentProfile, actor: UUID | None) -> None:
        student = self.db.get(User, p.login_user_id)
        if student is None:
            raise NotFound
        p.guardian_user_id = student.id
        p.invite_email = None
        if student.role == "student":
            student.role = "guardian"  # an adult who looks after their own account
        student.account_type = "learner"
        audit.record(self.db, actor, "guardian_control_ended", "student_profile", str(p.id),
                     {"at_18": True})
        self.db.flush()

    def keep_guardian(self, user: User, profile_id: UUID, keep: bool) -> StudentProfile:
        """The student says whether the guardian stays linked after 18. Only the student can."""
        p = self.identity.owned_profile(user, profile_id)
        if p.login_user_id != user.id or p.guardian_user_id in (None, user.id):
            raise NotFound
        if p.keep_guardian_linked != keep:
            p.keep_guardian_linked = keep
            audit.record(self.db, user.id, "keep_guardian_linked", "student_profile", str(p.id),
                         {"keep": keep})
        return p

    def end_guardian_link(self, user: User, profile_id: UUID) -> StudentProfile:
        """An adult student removes the guardian from their account. Repeating it is fine."""
        p = self.identity.owned_profile(user, profile_id)
        if p.login_user_id != user.id:
            raise NotFound
        if p.guardian_user_id == user.id:
            return p
        if p.age_band != "18+":
            raise InvalidInput("This is available from the age of 18.")
        p.keep_guardian_linked = False
        self._end_guardian_link(p, user.id)
        return p

    # ---- small print -----------------------------------------------------------------------
    def housekeeping(self, t: datetime) -> int:
        """Remove sign-in sessions and one-time links 30 days after they stopped working, and
        consent records 6 years after their account was erased."""
        n = 0
        for stmt in (
            delete(AuthSession).where((AuthSession.expires_at < t - STALE)
                                      | (AuthSession.revoked_at < t - STALE)),
            delete(EmailToken).where(EmailToken.expires_at < t - STALE),
            delete(LoginState).where(LoginState.expires_at < t - timedelta(days=1)),
            delete(IdempotencyKey).where(IdempotencyKey.expires_at < t),
            delete(ConsentRecord).where(
                ConsentRecord.recorded_at < t - CONSENT_KEEP,
                ConsentRecord.guardian_user_id.in_(
                    select(User.id).where(User.purged_at < t - CONSENT_KEEP))),
        ):
            n += int(getattr(self.db.execute(stmt), "rowcount", 0) or 0)
        self.db.flush()
        return n

    def _send(self, to: str, spec: Spec) -> None:
        """A mail problem must never stop a deletion: log it (without the address) and go on."""
        try:
            self.identity._deliver(to, spec)
        except Exception:  # noqa: BLE001
            log.warning("could not send the %s email", spec.kind)
