"""identity service: registration, email verification, sessions, password reset, student
profiles and consent. Everything that decides who someone is, or who may see what, lives here
(invariants 7 and 8).
"""

import logging
import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.email import EmailDeliveryError, EmailSender
from app.core.mail import ExamInfo, MailContext, Spec
from app.core.mail import catalog as mail
from app.modules.admin_audit import service as audit
from app.modules.curriculum import exams
from app.modules.identity import age, security
from app.modules.identity.google import GoogleClient, GoogleError, GoogleIdentity
from app.modules.identity.models import (
    AuthSession,
    ConsentRecord,
    EmailToken,
    Enrolment,
    ExternalLogin,
    LoginState,
    StudentProfile,
    User,
)

TERMS_VERSION = "1.1"  # 1.1 (2026-12-03): start-now and refund terms, 9.2 and 9.3
PRIVACY_VERSION = "1.0"
GUARDIAN_CONSENT_VERSION = "1.0"
AI_TUTOR_VERSION = "1.0"
DOC_VERSIONS = {
    "terms": TERMS_VERSION,
    "privacy": PRIVACY_VERSION,
    "guardian_consent": GUARDIAN_CONSENT_VERSION,
    "ai_tutor": AI_TUTOR_VERSION,
    "research": PRIVACY_VERSION,
    "marketing": PRIVACY_VERSION,
}
OPTIONAL_CONSENTS = ("ai_tutor", "research", "marketing")
TOKEN_TTL = {
    "verify_email": timedelta(days=2),
    "reset_password": timedelta(hours=1),
    "guardian_consent": timedelta(days=7),
    "child_invite": timedelta(days=7),
    "change_email": timedelta(days=1),
}
GOOGLE_STATE_TTL = timedelta(minutes=10)
GOOGLE_INTENTS = ("sign_in", "sign_up", "accept_invite")
NICKNAME_RE = re.compile(r"^[\w .'-]{1,40}$")
ACCOUNT_TYPES = ("parent", "learner")
OUTCOMES = ("passed", "not_passed", "declined")

log = logging.getLogger("examutor.identity")


LOCALES = ("en", "ar")  # interface languages (Rasikh WS1)


class AuthError(Exception):
    """Wrong credentials or an unusable session. Messages never say which part failed."""


class EmailNotVerified(Exception):
    pass


class InvalidToken(Exception):
    pass


class NotFound(Exception):
    """Also raised when a resource exists but belongs to someone else (invariant 7)."""


class InvalidInput(ValueError):
    pass


class AskAParent(InvalidInput):
    """The age signals say this person is under 18, so a parent has to add them."""

    code = "ask_a_parent"


class NotRegistered(Exception):
    """Continue with Google on the sign-in page, but no account has that email yet."""


def now() -> datetime:
    return datetime.now(UTC)


def stamp(t: datetime) -> str:
    """"4 December 2026, 14:05 UTC": how security emails say when something happened."""
    return f"{t.day} {t:%B %Y}, {t:%H:%M} UTC"


def normalise_email(raw: str) -> str:
    try:
        return validate_email(raw, check_deliverability=False).normalized.lower()
    except EmailNotValidError as exc:
        raise InvalidInput("Enter a valid email address.") from exc


@dataclass
class IssuedSession:
    token: str
    csrf: str
    expires_at: datetime
    user: User


def cookie_seconds(issued: IssuedSession, settings: Settings) -> int:
    """How long the browser keeps the session cookie: never longer than the session itself lasts
    on the server (a shared classroom device and staff have shorter sessions)."""
    seconds = math.ceil((issued.expires_at - now()).total_seconds())
    return max(60, min(seconds, settings.session_ttl_days * 86400))


class IdentityService:
    def __init__(self, db: Session, mailer: EmailSender, settings: Settings) -> None:
        self.db, self.mailer, self.settings = db, mailer, settings

    # ---- registration and email verification -------------------------------------------
    def register_guardian(self, email: str, password: str, accepted_terms: bool,
                          is_adult: bool, account_type: str = "parent",
                          nickname: str | None = None, exam_code: str = exams.DEFAULT_EXAM
                          ) -> None:
        """Always looks the same to the caller whether or not the email already has an account.

        A parent account starts empty and adds children. A learner account (an adult studying
        for themselves) gets its own student profile straight away; its consent is recorded
        when the email is confirmed. Under-18s are added by a parent (minimum age and guardian
        consent rules in docs/legal/guardian-consent.md).
        """
        email = normalise_email(email)
        if account_type not in ACCOUNT_TYPES:
            raise InvalidInput("Choose whether you are signing up to study or as a parent.")
        if not (accepted_terms and is_adult):
            raise InvalidInput(
                "Confirm you are 18 or older and accept the Terms and Privacy Policy."
            )
        self._check_adult_signals(age.check_self_sign_up(email, now().date()))
        own_name = ""
        if account_type == "learner":
            own_name = self._check_nickname(nickname or "")
            self._check_exam(exam_code)
        security.check_password_policy(password, email)
        existing = self._user_by_email(email)
        if existing is not None:
            if existing.status == "pending" and existing.email_verified_at is None:
                # The first mail was lost or expired: send a fresh confirmation (the newest
                # password typed wins, and older links stop working).
                existing.password_hash = security.hash_password(password)
                self._send_verification(existing)
                return
            self._deliver(email, mail.account_exists(
                self._mail, closed=existing.status == "closed"))
            return
        user = User(email=email, password_hash=security.hash_password(password), role="guardian",
                    account_type=account_type)
        self.db.add(user)
        self.db.flush()
        for kind in ("terms", "privacy"):
            self._record_consent(user.id, None, kind, True, "in_app")
        if account_type == "learner":
            self._add_profile(user, own_name, "18+", None, "standard", exam_code, is_self=True)
        self._send_verification(user)

    def _send_verification(self, user: User) -> None:
        self._cancel_tokens(user.id, "verify_email")
        self._issue_email_link(
            user, "verify_email", user.email, "/verify-email",
            lambda link: mail.verify_email(
                self._mail, link=link, hours_valid=self._hours("verify_email")))

    def resend_verification(self, email: str) -> None:
        """"Send it again" for the sign-up confirmation. Looks the same to the caller whether
        or not the email has an account (the caller rate-limits it)."""
        try:
            email = normalise_email(email)
        except InvalidInput:
            return
        user = self._user_by_email(email)
        if user is not None and user.status == "pending" and user.email_verified_at is None:
            self._send_verification(user)

    def verify_email(self, token: str) -> None:
        row = self._consume(token, "verify_email")
        user = self.db.get(User, row.user_id) if row.user_id else None
        if user is None:
            raise InvalidToken
        user.email_verified_at = user.email_verified_at or now()
        if user.status == "pending":
            user.status = "active"
        own = self.own_profile(user)
        if own is not None and not self.has_consent(own.id, "guardian_consent"):
            # An adult consents for themselves; the confirmed email ties it to the account.
            self._record_consent(user.id, own.id, "guardian_consent", True, "in_app",
                                 {"self": True})
        self.db.flush()

    # ---- sessions ----------------------------------------------------------------------
    def login(self, email: str, password: str) -> IssuedSession:
        return self._new_session(self.check_password(email, password))

    def check_password(self, email: str, password: str) -> User:
        """The first factor only (B4: staff may still need a second one before a session)."""
        try:
            email = normalise_email(email)
        except InvalidInput as exc:
            raise AuthError from exc
        user = self._user_by_email(email)
        ok = security.verify_password(user.password_hash if user else None, password)
        if not ok or user is None or user.status in ("suspended", "closed"):
            raise AuthError
        if user.email_verified_at is None:
            raise EmailNotVerified
        if user.password_hash and security.needs_rehash(user.password_hash):
            user.password_hash = security.hash_password(password)
        return user

    @staticmethod
    def _touch(user: User, t: datetime) -> None:
        """Remember that the account is in use (at most twice a day). Signing in also cancels a
        pending "your account will close" warning."""
        if user.last_active_at is None or t - user.last_active_at > timedelta(hours=12):
            user.last_active_at = t
        if user.inactivity_warned_at is not None:
            user.inactivity_warned_at = None

    def _new_session(self, user: User, lifetime: timedelta | None = None) -> IssuedSession:
        self._touch(user, now())
        token, csrf = security.new_token(), security.new_token()
        expires = now() + (lifetime or timedelta(days=self.settings.session_ttl_days))
        self.db.add(AuthSession(user_id=user.id, token_hash=security.token_hash(token),
                                csrf_hash=security.token_hash(csrf), expires_at=expires))
        self.db.flush()
        return IssuedSession(token, csrf, expires, user)

    def start_session(self, user: User, *, shared_device: bool = False,
                      lifetime: timedelta | None = None) -> IssuedSession:
        """A session for a user another module has authenticated (a school pupil signing in with
        a school-issued username and secret: schools.service). The caller checks credentials.
        `shared_device` is a sign-in on a classroom device the class shares: it ends after one
        school day (settings.shared_device_session_hours) instead of the usual weeks.
        `lifetime` is a shorter life the caller has worked out (staff: sso_service)."""
        if user.status != "active":
            raise AuthError
        if shared_device:
            return self._new_session(
                user, timedelta(hours=self.settings.shared_device_session_hours))
        return self._new_session(user, lifetime)

    def resolve_session(self, token: str) -> tuple[User, AuthSession]:
        sess = self.db.scalar(
            select(AuthSession).where(AuthSession.token_hash == security.token_hash(token))
        )
        t = now()
        idle = timedelta(days=self.settings.session_idle_days)
        if (sess is None or sess.revoked_at is not None or sess.expires_at <= t
                or sess.last_seen_at + idle <= t):
            raise AuthError
        user = self.db.get(User, sess.user_id)
        if user is None or user.status != "active":
            raise AuthError
        if t - sess.last_seen_at > timedelta(minutes=1):
            sess.last_seen_at = t
        self._touch(user, t)
        return user, sess

    def logout(self, token: str) -> None:
        sess = self.db.scalar(
            select(AuthSession).where(AuthSession.token_hash == security.token_hash(token))
        )
        if sess is not None and sess.revoked_at is None:
            sess.revoked_at = now()

    def revoke_all_sessions(self, user_id: UUID) -> None:
        for sess in self.db.scalars(
            select(AuthSession).where(AuthSession.user_id == user_id,
                                      AuthSession.revoked_at.is_(None))
        ):
            sess.revoked_at = now()

    # ---- password reset ----------------------------------------------------------------
    def request_password_reset(self, email: str) -> None:
        try:
            email = normalise_email(email)
        except InvalidInput:
            return
        user = self._user_by_email(email)
        if user is None or user.status in ("suspended", "closed"):
            return
        self._issue_email_link(
            user, "reset_password", email, "/reset-password",
            lambda link: mail.reset_password(
                self._mail, link=link, minutes_valid=self._hours("reset_password") * 60))

    def reset_password(self, token: str, new_password: str) -> None:
        row = self._consume(token, "reset_password", mark_used=False)
        user = self.db.get(User, row.user_id) if row.user_id else None
        if user is None:
            raise InvalidToken
        security.check_password_policy(new_password, user.email)
        row.used_at = now()
        user.password_hash = security.hash_password(new_password)
        user.email_verified_at = user.email_verified_at or now()  # they proved the mailbox
        if user.status == "pending":
            user.status = "active"
        self.revoke_all_sessions(user.id)
        audit.record(self.db, user.id, "password_reset", "user", str(user.id))
        self.db.flush()
        # A security notice: a failed send must not undo the reset.
        try:
            self._deliver(user.email, mail.password_changed(self._mail, when=stamp(now())))
        except EmailDeliveryError:
            log.error("password-changed notice not sent")

    # ---- account settings: password and email ------------------------------------------
    def change_password(self, user: User, current: str, new: str,
                        keep_session: UUID | None = None) -> None:
        """A signed-in person changes their own password. Their other devices are signed out
        and they get the "password changed" email."""
        if user.password_hash is None:
            raise InvalidInput("You sign in with Google, so there is no password to change. "
                               "Use Forgot password to set one.")
        if not security.verify_password(user.password_hash, current):
            raise AuthError
        security.check_password_policy(new, user.email)
        user.password_hash = security.hash_password(new)
        for sess in self.db.scalars(select(AuthSession).where(
                AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))):
            if sess.id != keep_session:
                sess.revoked_at = now()
        audit.record(self.db, user.id, "password_changed", "user", str(user.id))
        self.db.flush()
        self._deliver(user.email, mail.password_changed(self._mail, when=stamp(now())))

    def request_email_change(self, user: User, new_email: str, password: str) -> None:
        """Ask to sign in with another email. The new address must be confirmed first. The
        answer is the same whether or not that address is taken (no account enumeration)."""
        new = normalise_email(new_email)
        if user.password_hash is None:
            raise InvalidInput("You sign in with Google, so the email cannot be changed here.")
        if not security.verify_password(user.password_hash, password):
            raise AuthError
        if new == user.email.lower():
            raise InvalidInput("That is already your email.")
        if self._user_by_email(new) is not None:
            self._deliver(new, mail.account_exists(self._mail))
            return
        self._cancel_tokens(user.id, "change_email")
        self._issue_email_link(
            user, "change_email", new, "/verify-email",
            lambda link: mail.email_change(self._mail, link=link,
                                           hours_valid=self._hours("change_email")))

    def confirm_email_change(self, token: str) -> None:
        row = self._consume(token, "change_email")
        user = self.db.get(User, row.user_id) if row.user_id else None
        if user is None or user.status != "active" or self._user_by_email(row.target_email):
            raise InvalidToken
        old = user.email
        user.email = row.target_email
        user.email_verified_at = now()
        self.revoke_all_sessions(user.id)
        audit.record(self.db, user.id, "email_changed", "user", str(user.id))
        self.db.flush()
        self._deliver(old, mail.email_changed(self._mail, when=stamp(now())))

    # ---- student profiles and consent ---------------------------------------------------
    def create_student(self, guardian: User, nickname: str, age_band: str,
                       turns_18_month: date | None = None, timing_profile: str = "standard",
                       exam_code: str = exams.DEFAULT_EXAM, for_self: bool = False,
                       child_email: str | None = None, birth_date: date | None = None
                       ) -> StudentProfile:
        """Add a child (consent by email link) or, with `for_self`, the account holder's own
        adult study profile (consent recorded in the app: they are signed in and verified).

        A parent may give the child's birth date instead of an age band: it is turned into the
        band and the month they turn 18, and the date itself is not kept. With `child_email`
        the child is invited to their own login once the parent has confirmed consent.
        """
        if guardian.role != "guardian":
            raise NotFound
        nickname = self._check_nickname(nickname)
        if birth_date is not None and not for_self:
            try:
                age_band = age.band_for(birth_date, now().date())
            except age.TooYoung as exc:
                raise InvalidInput(str(exc)) from exc
            if age_band == "18+":
                raise InvalidInput("Children must be 13 to 17. Adults sign up for themselves.")
            turns_18_month = age.turns_18_month(birth_date)
        invite_to = self._check_child_email(guardian, child_email) if child_email else None
        if age_band not in ("13-15", "16-17", "18+"):
            raise InvalidInput("Students must be 13 or older.")
        if timing_profile not in ("standard", "time_and_half", "double_time"):
            raise InvalidInput("Unknown timing profile.")
        self._check_exam(exam_code)
        if for_self:
            if age_band != "18+":
                raise InvalidInput("Your own study profile is for adults (18 or older).")
            if self.own_profile(guardian) is not None:
                raise InvalidInput("You already have your own study profile.")
            profile = self._add_profile(guardian, nickname, age_band, None, timing_profile,
                                        exam_code, is_self=True)
            self._record_consent(guardian.id, profile.id, "guardian_consent", True, "in_app",
                                 {"self": True})
            audit.record(self.db, guardian.id, "student_created", "student_profile",
                         str(profile.id), {"self": True})
            return profile
        profile = self._add_profile(guardian, nickname, age_band, turns_18_month,
                                    timing_profile, exam_code, is_self=False)
        profile.invite_email = invite_to
        self._issue_email_link(
            guardian, "guardian_consent", guardian.email, f"/consent/{profile.id}",
            lambda link: mail.guardian_consent(
                self._mail, student=profile.nickname, link=link,
                days_valid=self._hours("guardian_consent") // 24,
                exam=self._exam_info(exam_code)),
            profile_id=profile.id)
        audit.record(self.db, guardian.id, "student_created", "student_profile", str(profile.id))
        return profile

    def confirm_guardian_consent(self, token: str, choices: tuple[str, ...] = ()) -> StudentProfile:
        row = self._consume(token, "guardian_consent")
        if row.student_profile_id is None or row.user_id is None:
            raise InvalidToken
        profile = self.db.get(StudentProfile, row.student_profile_id)
        if profile is None or profile.deleted_at is not None:
            raise InvalidToken
        self._record_consent(row.user_id, profile.id, "guardian_consent", True, "email_link")
        for kind in choices:  # the separate switches shown beside the button, off by default
            if kind in OPTIONAL_CONSENTS:
                self._record_consent(row.user_id, profile.id, kind, True, "email_link")
        guardian = self.db.get(User, row.user_id)
        if guardian is not None:
            self._deliver(guardian.email, mail.guardian_consent_received(
                self._mail, student=profile.nickname, when=stamp(now())))
        if profile.invite_email and profile.login_user_id is None:
            self._send_child_invite(profile)  # no invite before the parent has consented
        return profile

    def consent_info(self, token: str) -> dict[str, Any]:
        """What the consent page shows before the guardian presses the button. Does not use
        up the link. A link already used for a confirmed consent says so."""
        row = self.db.scalar(select(EmailToken).where(
            EmailToken.token_hash == security.token_hash(token),
            EmailToken.purpose == "guardian_consent"))
        if row is None or row.student_profile_id is None:
            raise InvalidToken
        profile = self.db.get(StudentProfile, row.student_profile_id)
        if profile is None or profile.deleted_at is not None:
            raise InvalidToken
        done = self.has_consent(profile.id, "guardian_consent")
        if row.used_at is None and (row.expires_at <= now() or done):
            raise InvalidToken
        if row.used_at is not None and not done:
            raise InvalidToken
        codes = self.enrolments(profile.id)
        return {"status": "already_confirmed" if done else "waiting",
                "student": profile.nickname, "age_band": profile.age_band,
                "exams": [self._exam_info(c).name for c in codes]}

    def resend_guardian_consent(self, guardian: User, profile_id: UUID) -> None:
        """A new consent link for a student still waiting. The old link stops working."""
        profile = self.guardian_profile(guardian, profile_id)
        if self.has_consent(profile.id, "guardian_consent"):
            raise InvalidInput("Consent is already confirmed for this student.")
        self._cancel_tokens(guardian.id, "guardian_consent", profile.id)
        codes = self.enrolments(profile.id)
        self._issue_email_link(
            guardian, "guardian_consent", guardian.email, f"/consent/{profile.id}",
            lambda link: mail.guardian_consent(
                self._mail, student=profile.nickname, link=link,
                days_valid=self._hours("guardian_consent") // 24,
                exam=self._exam_info(codes[0]) if codes else None),
            profile_id=profile.id)
        audit.record(self.db, guardian.id, "consent_email_resent", "student_profile",
                     str(profile.id))

    def set_locale(self, user: User, locale: str) -> str:
        """The account's interface language: 'en' or 'ar'."""
        if locale not in LOCALES:
            raise InvalidInput("Choose English or Arabic.")
        if user.locale != locale:
            user.locale = locale
            self.db.flush()
        return locale

    def update_student(self, user: User, profile_id: UUID, nickname: str | None = None,
                       timing_profile: str | None = None, age_band: str | None = None,
                       turns_18_month: date | None = None) -> StudentProfile:
        """Correct a profile. The guardian (or an adult on their own profile) may change the
        nickname and practice timing; the guardian may also correct a child's age band between
        13-15 and 16-17. A child signed in to their own profile may change only the nickname.
        """
        profile = self.owned_profile(user, profile_id)
        manages = self.controlled_profile_ok(user, profile)
        if nickname is not None:
            profile.nickname = self._check_nickname(nickname)
        if timing_profile is not None and timing_profile != profile.timing_profile:
            if not manages:
                raise InvalidInput("Ask your parent or guardian to change the practice timing.")
            if timing_profile not in ("standard", "time_and_half", "double_time"):
                raise InvalidInput("Unknown timing profile.")
            profile.timing_profile = timing_profile
        if age_band is not None and age_band != profile.age_band:
            if not manages or profile.guardian_user_id != user.id or profile.age_band == "18+":
                raise InvalidInput("The age group cannot be changed here.")
            if age_band not in ("13-15", "16-17"):
                raise InvalidInput("Children must be 13 to 17. Adults sign up for themselves.")
            profile.age_band = age_band
        if turns_18_month is not None and manages and profile.age_band != "18+":
            profile.turns_18_on = turns_18_month.replace(day=1)
            profile.turning_18_notified_at = None
        audit.record(self.db, user.id, "student_updated", "student_profile", str(profile.id))
        self.db.flush()
        return profile

    @staticmethod
    def controlled_profile_ok(user: User, profile: StudentProfile) -> bool:
        return profile.guardian_user_id == user.id or (
            profile.age_band == "18+" and profile.login_user_id == user.id)

    def set_optional_consent(self, guardian: User, profile_id: UUID, kind: str,
                             granted: bool) -> None:
        if kind not in OPTIONAL_CONSENTS:
            raise InvalidInput("Unknown consent.")
        profile = self.controlled_profile(guardian, profile_id)
        if kind == "ai_tutor" and granted and not self.has_consent(profile.id, "guardian_consent"):
            raise InvalidInput("Confirm guardian consent first.")
        self._record_consent(guardian.id, profile.id, kind, granted, "in_app")
        audit.record(self.db, guardian.id, "consent_changed", "student_profile", str(profile.id),
                     {"kind": kind, "granted": granted})

    # ---- a child's own login, invited by the parent ------------------------------------
    def set_child_login(self, guardian: User, profile_id: UUID, email: str) -> StudentProfile:
        """Invite (or re-invite) a child to sign in with their own email. Sent at once if
        consent is already confirmed, otherwise when the parent confirms it."""
        profile = self.guardian_profile(guardian, profile_id)
        if profile.login_user_id is not None:
            raise InvalidInput("This profile already has its own sign-in. Remove it first.")
        profile.invite_email = self._check_child_email(guardian, email)
        self._cancel_invites(profile.id)
        if self.has_consent(profile.id, "guardian_consent"):
            self._send_child_invite(profile)
        audit.record(self.db, guardian.id, "child_login_invited", "student_profile",
                     str(profile.id))
        self.db.flush()
        return profile

    def remove_child_login(self, guardian: User, profile_id: UUID) -> StudentProfile:
        """Withdraw an open invite, or end the child's own sign-in. Their progress stays."""
        profile = self.guardian_profile(guardian, profile_id)
        if profile.login_user_id == guardian.id:
            raise InvalidInput("This is your own study profile.")
        child_id, profile.login_user_id, profile.invite_email = profile.login_user_id, None, None
        self._cancel_invites(profile.id)
        if child_id is not None and not self.db.scalar(select(StudentProfile.id).where(
                StudentProfile.login_user_id == child_id, StudentProfile.deleted_at.is_(None))):
            self.revoke_all_sessions(child_id)
        audit.record(self.db, guardian.id, "child_login_removed", "student_profile",
                     str(profile.id))
        self.db.flush()
        return profile

    def login_state(self, profile: StudentProfile) -> dict[str, Any]:
        """What a parent sees about a child's sign-in. The email is the child's, shown only to
        the guardian who entered it or to the child."""
        if profile.login_user_id is not None and profile.login_user_id != profile.guardian_user_id:
            child = self.db.get(User, profile.login_user_id)
            return {"status": "active", "email": child.email if child else None}
        if profile.invite_email:
            sent = self.has_consent(profile.id, "guardian_consent")
            return {"status": "invited" if sent else "after_consent",
                    "email": profile.invite_email}
        return {"status": "none", "email": None}

    def invite_info(self, token: str) -> dict[str, Any]:
        row, profile = self._open_invite(token)
        has_account = self._user_by_email(row.target_email) is not None
        return {"nickname": profile.nickname, "email": row.target_email,
                "has_account": has_account}

    def accept_invite(self, token: str, password: str, accepted_terms: bool) -> IssuedSession:
        """The child sets a password (new account) or proves an existing one, and the profile
        becomes theirs to sign in to. The invite link proves the mailbox."""
        row, profile = self._open_invite(token)
        user = self._user_by_email(row.target_email)
        if user is None:
            if not accepted_terms:
                raise InvalidInput("Accept the Terms and Privacy Policy to continue.")
            security.check_password_policy(password, row.target_email)
            user = self._new_child_user(row.target_email, security.hash_password(password))
        elif not security.verify_password(user.password_hash, password):
            raise AuthError
        return self._link_child(row, profile, user)

    # ---- Continue with Google -----------------------------------------------------------
    def google_start(self, client: GoogleClient, intent: str, redirect_uri: str,
                     payload: dict[str, Any]) -> str:
        """Remembers what this round trip is for and returns the Google address to go to."""
        if intent not in GOOGLE_INTENTS:
            raise InvalidInput("Unknown sign-in step.")
        if intent == "sign_up":
            if payload.get("account_type") not in ACCOUNT_TYPES:
                raise InvalidInput("Choose whether you are signing up to study or as a parent.")
            if not (payload.get("accepted_terms") and payload.get("is_adult")):
                raise InvalidInput(
                    "Confirm you are 18 or older and accept the Terms and Privacy Policy.")
            if payload["account_type"] == "learner":
                payload["nickname"] = self._check_nickname(str(payload.get("nickname") or ""))
                self._check_exam(str(payload.get("exam") or exams.DEFAULT_EXAM))
        if intent == "accept_invite":
            row, _ = self._open_invite(str(payload.pop("token", "")))
            payload = {"invite": row.token_hash,
                       "accepted_terms": bool(payload.get("accepted_terms"))}
        state, nonce, verifier = security.new_token(), security.new_token(), security.new_token()
        self.db.add(LoginState(state_hash=security.token_hash(state), nonce=nonce,
                               code_verifier=verifier, intent=intent, payload=payload,
                               expires_at=now() + GOOGLE_STATE_TTL))
        self.db.flush()
        return client.auth_url(state, nonce, verifier, redirect_uri,
                               self.settings.google_ask_birthday)

    def google_finish(self, client: GoogleClient, state: str, code: str,
                      redirect_uri: str) -> IssuedSession:
        row = self.db.scalar(select(LoginState).where(
            LoginState.state_hash == security.token_hash(state)))
        if row is None or row.used_at is not None or row.expires_at <= now():
            raise InvalidToken
        row.used_at = now()
        self.db.flush()
        try:
            ident = client.finish(code, row.code_verifier, row.nonce, redirect_uri,
                                  self.settings.google_ask_birthday)
        except GoogleError as exc:
            raise AuthError from exc
        if not ident.email_verified:
            raise InvalidInput("Google has not confirmed this email yet. Use another account.")
        email = normalise_email(ident.email)
        user = self._google_user(ident, email)
        if row.intent == "accept_invite":
            return self._google_accept_invite(row, ident, email, user)
        if user is None and row.intent == "sign_in":
            raise NotRegistered
        if user is None:
            user = self._google_sign_up(row.payload, ident, email)
        elif user.status in ("suspended", "closed"):
            raise AuthError
        self._link_google(user, ident)
        return self._new_session(user)

    def _google_user(self, ident: GoogleIdentity, email: str) -> User | None:
        linked = self.db.scalar(select(ExternalLogin).where(
            ExternalLogin.provider == "google", ExternalLogin.subject == ident.subject))
        if linked is not None:
            return self.db.get(User, linked.user_id)
        user = self._user_by_email(email)
        if user is not None and user.email_verified_at is None:
            # Someone created this account but never proved the mailbox; Google just did.
            # Drop that password so whoever typed it cannot get in (account pre-hijacking).
            user.password_hash = None
            user.email_verified_at, user.status = now(), "active"
        return user

    def _google_sign_up(self, payload: dict[str, Any], ident: GoogleIdentity,
                        email: str) -> User:
        try:
            check = age.check_self_sign_up(email, now().date(), ident.birth_date,
                                           ident.hosted_domain)
        except age.TooYoung as exc:
            raise InvalidInput(str(exc)) from exc
        self._check_adult_signals(check)
        account_type = str(payload["account_type"])
        user = User(email=email, password_hash=None, role="guardian", account_type=account_type,
                    status="active", email_verified_at=now())
        self.db.add(user)
        self.db.flush()
        detail = {"age_check": check.detail(), "via": "google"}
        for kind in ("terms", "privacy"):
            self._record_consent(user.id, None, kind, True, "in_app", detail)
        if account_type == "learner":
            own = self._add_profile(user, str(payload["nickname"]), "18+", None, "standard",
                                    str(payload.get("exam") or exams.DEFAULT_EXAM),
                                    is_self=True)
            self._record_consent(user.id, own.id, "guardian_consent", True, "in_app",
                                 {"self": True, **detail})
        audit.record(self.db, user.id, "account_created", "user", str(user.id),
                     {"via": "google", "age_source": check.source})
        return user

    def _google_accept_invite(self, row: LoginState, ident: GoogleIdentity, email: str,
                              user: User | None) -> IssuedSession:
        invite = self.db.scalar(select(EmailToken).where(
            EmailToken.token_hash == str(row.payload.get("invite")),
            EmailToken.purpose == "child_invite"))
        if invite is None:
            raise InvalidToken
        _, profile = self._open_invite_row(invite)
        if email != invite.target_email:
            raise InvalidInput("Use the Google account for the email your parent entered.")
        birth = ident.birth_date
        if birth is not None and age.age_on(birth, now().date()) < age.MIN_AGE:
            raise InvalidInput("Exam preparation is for students aged 13 and over. "
                               "Younger pupils sign in with the username their school gives them.")
        if user is None:
            if not row.payload.get("accepted_terms"):
                raise InvalidInput("Accept the Terms and Privacy Policy to continue.")
            user = self._new_child_user(email, None)
        self._link_google(user, ident)
        return self._link_child(invite, profile, user)

    def _link_google(self, user: User, ident: GoogleIdentity) -> None:
        if self.db.scalar(select(ExternalLogin).where(
                ExternalLogin.provider == "google", ExternalLogin.subject == ident.subject)):
            return
        self.db.add(ExternalLogin(user_id=user.id, provider="google", subject=ident.subject))
        self.db.flush()

    def own_profile(self, user: User) -> StudentProfile | None:
        """The account holder's own study profile, if they study too."""
        return self.db.scalar(select(StudentProfile).where(
            StudentProfile.login_user_id == user.id, StudentProfile.deleted_at.is_(None)))

    # ---- B10 (Rasikh 2031): exam-prep study profiles for school pupils ----------------
    def school_study_profile(self, login_user: User, nickname: str, age_band: str,
                             exam_code: str, recorded_by: UUID, basis: dict[str, Any]
                             ) -> StudentProfile:
        """A study profile on the exam engine for a school pupil (Rasikh exam prep, D3). The
        pupil signs in with their school account (`login_user_id`); there is no guardian
        account. Consent is the school's recorded pupil consent: the consent record says so
        (method 'school'), names the staff member who enrolled the pupil and carries `basis`.
        Reuses the pupil's live school profile and adds the course (idempotent)."""
        self._check_exam(exam_code)
        profile = self.own_profile(login_user)
        if profile is None:
            profile = StudentProfile(guardian_user_id=None, login_user_id=login_user.id,
                                     nickname=self._check_nickname(nickname),
                                     age_band=age_band)
            self.db.add(profile)
            self.db.flush()
            self._record_consent(recorded_by, profile.id, "guardian_consent", True, "school",
                                 basis)
        if exam_code not in self.enrolments(profile.id):
            self.db.add(Enrolment(student_profile_id=profile.id, exam_code=exam_code))
            self.db.flush()
        return profile

    def close_school_study_profile(self, profile_id: UUID, recorded_by: UUID,
                                   reason: str) -> None:
        """The school's consent basis ended (pupil left, consent withdrawn, erased): consent is
        recorded as withdrawn, so the engine refuses new work, and the profile is closed."""
        profile = self.db.get(StudentProfile, profile_id)
        if profile is None or profile.deleted_at is not None:
            return
        self._record_consent(recorded_by, profile.id, "guardian_consent", False, "school",
                             {"reason": reason})
        profile.deleted_at = datetime.now(UTC)
        self.db.flush()

    def enrolments(self, profile_id: UUID) -> list[str]:
        return list(self.db.scalars(
            select(Enrolment.exam_code).where(Enrolment.student_profile_id == profile_id)
            .order_by(Enrolment.created_at, Enrolment.exam_code)))

    def exam_dates(self, profile_id: UUID) -> dict[str, str | None]:
        return {r.exam_code: r.exam_date.isoformat() if r.exam_date else None
                for r in self.db.scalars(select(Enrolment).where(
                    Enrolment.student_profile_id == profile_id))}

    def enrol(self, user: User, profile_id: UUID, exam_code: str) -> list[str]:
        """Open another course for a student. Repeating it changes nothing (invariant 6)."""
        profile = self.owned_profile(user, profile_id)
        self._check_exam(exam_code)
        if exam_code not in self.enrolments(profile.id):
            self.db.add(Enrolment(student_profile_id=profile.id, exam_code=exam_code))
            self.db.flush()
        return self.enrolments(profile.id)

    def set_exam_date(self, user: User, profile_id: UUID, exam_code: str,
                      exam_date: date | None) -> None:
        """Record (or clear) the day the learner sits the real exam. Repeating changes nothing."""
        row = self._enrolment(user, profile_id, exam_code)
        if exam_date is not None and exam_date < now().date() - timedelta(days=1):
            raise InvalidInput("The exam date cannot be in the past.")
        if row.exam_date != exam_date:
            row.exam_date = exam_date
            row.result_email_sent_at = None  # a new date means a new feedback email
            self.db.flush()

    def report_outcome(self, user: User, profile_id: UUID, exam_code: str,
                       outcome: str) -> Enrolment:
        """The learner says how the real exam went. Repeating the same answer changes nothing
        (invariant 6); a different answer replaces it. Never used for scoring or entitlements."""
        if outcome not in OUTCOMES:
            raise InvalidInput("Choose passed, not passed, or prefer not to say.")
        row = self._enrolment(user, profile_id, exam_code)
        if row.outcome != outcome:
            row.outcome = outcome
            row.outcome_reported_at = now()
            self.db.flush()
        return row

    def due_result_emails(self, limit: int = 200) -> int:
        """Send the "how did it go?" email once per enrolment, after the exam date plus the
        configured delay. Does nothing unless result_email_enabled is true. Returns how many
        were sent. Safe to run repeatedly: result_email_sent_at makes each send happen once."""
        if not self.settings.result_email_enabled:
            return 0
        cutoff = now().date() - timedelta(days=self.settings.result_email_days_after_exam)
        rows = self.db.scalars(
            select(Enrolment).where(
                Enrolment.exam_date.is_not(None), Enrolment.exam_date <= cutoff,
                Enrolment.result_email_sent_at.is_(None), Enrolment.outcome.is_(None),
            ).order_by(Enrolment.exam_date).limit(limit)
        ).all()
        sent = 0
        for row in rows:
            profile = self.db.get(StudentProfile, row.student_profile_id)
            if profile is None or profile.deleted_at is not None:
                continue
            to = self._results_recipient(profile)
            if to is None:
                continue
            try:
                exams.live(row.exam_code)
            except exams.UnknownExam:
                continue
            link = f"{self.settings.public_base_url}/app/results?exam={row.exam_code}"
            spec = mail.exam_feedback(self._mail, nickname=profile.nickname,
                                      exam=self._exam_info(row.exam_code), link=link)
            row.result_email_sent_at = now()  # mark first so a mail failure never double-sends
            self.db.flush()
            self._deliver(to, spec)
            sent += 1
        return sent

    def _results_recipient(self, profile: StudentProfile) -> str | None:
        """The learner's own login email, or the guardian's for a child without one."""
        user_id = profile.login_user_id or profile.guardian_user_id
        user = self.db.get(User, user_id) if user_id else None
        return user.email if user is not None and user.status == "active" else None

    def _enrolment(self, user: User, profile_id: UUID, exam_code: str) -> Enrolment:
        profile = self.owned_profile(user, profile_id)
        row = self.db.get(Enrolment, (profile.id, exam_code))
        if row is None:
            raise NotFound
        return row

    def has_consent(self, profile_id: UUID, kind: str) -> bool:
        """Current state is the most recent record for this profile and kind."""
        latest = self.db.scalar(
            select(ConsentRecord)
            .where(ConsentRecord.student_profile_id == profile_id, ConsentRecord.kind == kind)
            .order_by(ConsentRecord.seq.desc()).limit(1)
        )
        return bool(latest and latest.granted)

    def consent_state(self, profile_id: UUID) -> dict[str, bool]:
        return {k: self.has_consent(profile_id, k)
                for k in ("guardian_consent", *OPTIONAL_CONSENTS)}

    def guardian_profile(self, user: User, profile_id: UUID) -> StudentProfile:
        """Like owned_profile, for what only the guardian may do: consents, invites, export and
        delete. A child signed in to their own profile gets the same 404 as a stranger."""
        profile = self.owned_profile(user, profile_id)
        if profile.guardian_user_id != user.id:
            raise NotFound
        return profile

    def controlled_profile(self, user: User, profile_id: UUID) -> StudentProfile:
        """Who decides about a student's data (consents, export, delete): the guardian, or the
        student themself once they are 18 or older (docs/legal/guardian-consent.md)."""
        profile = self.owned_profile(user, profile_id)
        adult_self = profile.age_band == "18+" and profile.login_user_id == user.id
        if profile.guardian_user_id != user.id and not adult_self:
            raise NotFound
        return profile

    def owned_profile(self, user: User, profile_id: UUID) -> StudentProfile:
        """Ownership check for every learner resource (invariant 7)."""
        profile = self.db.get(StudentProfile, profile_id)
        if (profile is None or profile.deleted_at is not None
                or user.id not in (profile.guardian_user_id, profile.login_user_id)):
            raise NotFound
        return profile

    def family_profile_ids(self, profile: StudentProfile) -> list[UUID]:
        """Every student of the same family account as `profile` (itself included): the students
        a parent looks after, plus the parent's own profile when they study on that account. A
        learner with no parent account is a family of one."""
        head = profile.guardian_user_id or profile.login_user_id
        return list(self.db.scalars(
            select(StudentProfile.id).where(
                (StudentProfile.guardian_user_id == head)
                | (StudentProfile.login_user_id == head),
                StudentProfile.deleted_at.is_(None),
            ).order_by(StudentProfile.created_at)
        ))

    def list_students(self, user: User) -> list[StudentProfile]:
        return list(self.db.scalars(
            select(StudentProfile).where(
                (StudentProfile.guardian_user_id == user.id)
                | (StudentProfile.login_user_id == user.id),
                StudentProfile.deleted_at.is_(None),
            ).order_by(StudentProfile.created_at)
        ))

    def export_student(self, guardian: User, profile_id: UUID) -> dict[str, Any]:
        profile = self.controlled_profile(guardian, profile_id)
        consents = self.db.scalars(
            select(ConsentRecord).where(ConsentRecord.student_profile_id == profile.id)
            .order_by(ConsentRecord.seq)
        )
        return {
            "profile": {"id": str(profile.id), "nickname": profile.nickname,
                        "age_band": profile.age_band, "timing_profile": profile.timing_profile,
                        "target_score": profile.target_score,
                        "exams": self.enrolments(profile.id),
                        "sign_in": self.login_state(profile),
                        "created_at": profile.created_at.isoformat()},
            "consents": [
                {"kind": c.kind, "granted": c.granted, "method": c.method,
                 "document_version": c.document_version,
                 "recorded_at": c.recorded_at.isoformat()}
                for c in consents
            ],
        }

    def delete_student(self, guardian: User, profile_id: UUID) -> None:
        profile = self.controlled_profile(guardian, profile_id)
        audit.record(self.db, guardian.id, "student_deleted", "student_profile", str(profile.id))
        self.db.delete(profile)  # exam data cascades; consent records are kept per the policy
        self.db.flush()

    # ---- helpers -----------------------------------------------------------------------
    @staticmethod
    def _check_nickname(nickname: str) -> str:
        if not NICKNAME_RE.match(nickname.strip()):
            raise InvalidInput("Use a nickname of 1 to 40 letters, numbers, spaces, dots, hyphens "
                               "or apostrophes. No full names needed.")
        return nickname.strip()

    @staticmethod
    def _check_adult_signals(check: age.AgeCheck) -> None:
        if check.is_minor:
            raise AskAParent(
                "This looks like the account of someone under 18. Ask a parent to add you: "
                "they enter your email and you get your own sign-in."
                if check.source == "google_birthday" else
                "This looks like a school email. If you are under 18, ask a parent to add you "
                "with it. Adults: sign up with a personal email.")

    def _check_child_email(self, guardian: User, raw: str) -> str:
        email = normalise_email(raw)
        if email == guardian.email.lower():
            raise InvalidInput("Use your child's own email, not yours.")
        return email

    def _send_child_invite(self, profile: StudentProfile) -> None:
        guardian = self.db.get(User, profile.guardian_user_id) if profile.guardian_user_id else None
        if guardian is None or not profile.invite_email:
            return
        self._cancel_invites(profile.id)
        codes = self.enrolments(profile.id)
        self._issue_email_link(
            guardian, "child_invite", profile.invite_email, "/join",
            lambda link: mail.child_invite(
                self._mail, nickname=profile.nickname, link=link,
                days_valid=self._hours("child_invite") // 24,
                exam=self._exam_info(codes[0]) if codes else None),
            profile_id=profile.id)

    def _cancel_tokens(self, user_id: UUID, purpose: str, profile_id: UUID | None = None) -> None:
        """Make every open one-time link of this kind stop working (a new one replaces them)."""
        q = select(EmailToken).where(EmailToken.user_id == user_id, EmailToken.purpose == purpose,
                                     EmailToken.used_at.is_(None))
        if profile_id is not None:
            q = q.where(EmailToken.student_profile_id == profile_id)
        for row in self.db.scalars(q):
            row.used_at = now()

    def _cancel_invites(self, profile_id: UUID) -> None:
        for row in self.db.scalars(select(EmailToken).where(
                EmailToken.student_profile_id == profile_id,
                EmailToken.purpose == "child_invite", EmailToken.used_at.is_(None))):
            row.used_at = now()

    def _open_invite(self, token: str) -> tuple[EmailToken, StudentProfile]:
        row = self.db.scalar(select(EmailToken).where(
            EmailToken.token_hash == security.token_hash(token),
            EmailToken.purpose == "child_invite"))
        if row is None:
            raise InvalidToken
        return self._open_invite_row(row)

    def _open_invite_row(self, row: EmailToken) -> tuple[EmailToken, StudentProfile]:
        if row.used_at is not None or row.expires_at <= now() or row.student_profile_id is None:
            raise InvalidToken
        profile = self.db.get(StudentProfile, row.student_profile_id)
        if (profile is None or profile.deleted_at is not None or profile.login_user_id is not None
                or profile.invite_email != row.target_email
                or not self.has_consent(profile.id, "guardian_consent")):
            raise InvalidToken
        return row, profile

    def _new_child_user(self, email: str, password_hash: str | None) -> User:
        user = User(email=email, password_hash=password_hash, role="student",
                    account_type="learner", status="active", email_verified_at=now())
        self.db.add(user)
        self.db.flush()
        for kind in ("terms", "privacy"):
            self._record_consent(user.id, None, kind, True, "in_app", {"invited": True})
        return user

    def _link_child(self, row: EmailToken, profile: StudentProfile, user: User) -> IssuedSession:
        if user.status in ("suspended", "closed") or user.id == profile.guardian_user_id:
            raise AuthError
        row.used_at = now()
        profile.login_user_id, profile.invite_email = user.id, None
        self._cancel_invites(profile.id)
        audit.record(self.db, user.id, "child_login_accepted", "student_profile", str(profile.id))
        self.db.flush()
        guardian = self.db.get(User, profile.guardian_user_id) if profile.guardian_user_id else None
        if guardian is not None and guardian.id != user.id and guardian.status == "active":
            self._deliver(guardian.email, mail.child_joined(self._mail, student=profile.nickname))
        return self._new_session(user)

    @staticmethod
    def _check_exam(exam_code: str) -> None:
        try:
            exams.live(exam_code)
        except exams.UnknownExam as exc:
            raise InvalidInput("That course is not open yet.") from exc

    def _add_profile(self, owner: User, nickname: str, age_band: str,
                     turns_18_month: date | None, timing_profile: str, exam_code: str,
                     is_self: bool) -> StudentProfile:
        profile = StudentProfile(
            guardian_user_id=owner.id, login_user_id=owner.id if is_self else None,
            nickname=nickname, age_band=age_band,
            turns_18_on=turns_18_month.replace(day=1) if turns_18_month else None,
            timing_profile=timing_profile,
        )
        self.db.add(profile)
        self.db.flush()
        self.db.add(Enrolment(student_profile_id=profile.id, exam_code=exam_code))
        self.db.flush()
        return profile

    def _user_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(func.lower(User.email) == email.lower()))

    def _record_consent(self, guardian_id: UUID, profile_id: UUID | None, kind: str,
                        granted: bool, method: str, detail: dict[str, Any] | None = None) -> None:
        self.db.add(ConsentRecord(guardian_user_id=guardian_id, student_profile_id=profile_id,
                                  kind=kind, document_version=DOC_VERSIONS[kind],
                                  granted=granted, method=method, detail=detail))
        self.db.flush()

    def _issue_email_link(self, user: User, purpose: str, to: str, path: str,
                          build: Callable[[str], Spec], profile_id: UUID | None = None) -> None:
        token = security.new_token()
        self.db.add(EmailToken(user_id=user.id, student_profile_id=profile_id, purpose=purpose,
                               target_email=to, token_hash=security.token_hash(token),
                               expires_at=now() + TOKEN_TTL[purpose]))
        self.db.flush()
        link = f"{self.settings.public_base_url}{path}?token={token}"
        self._deliver(to, build(link))

    def _consume(self, token: str, purpose: str, mark_used: bool = True) -> EmailToken:
        row = self.db.scalar(
            select(EmailToken).where(EmailToken.token_hash == security.token_hash(token),
                                     EmailToken.purpose == purpose)
        )
        if row is None or row.used_at is not None or row.expires_at <= now():
            raise InvalidToken
        if mark_used:
            row.used_at = now()
        return row

    @property
    def _mail(self) -> MailContext:
        return MailContext.from_settings(self.settings)

    @staticmethod
    def _hours(purpose: str) -> int:
        return int(TOKEN_TTL[purpose].total_seconds() // 3600)

    @staticmethod
    def _exam_info(exam_code: str) -> ExamInfo:
        e = exams.get(exam_code)
        return ExamInfo(id=e.id, name=e.name, short=e.short, disclaimer=e.disclaimer)

    def _deliver(self, to: str, spec: Spec) -> None:
        """Render a template and hand it to the mailer. Sending itself is the provider's job."""
        self.mailer.send(mail.to_message(self._mail, to, spec))
