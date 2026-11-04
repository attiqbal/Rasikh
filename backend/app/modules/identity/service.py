"""identity service: registration, email verification, sessions, password reset, student
profiles and consent. Everything that decides who someone is, or who may see what, lives here
(invariants 7 and 8).
"""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.email import EmailMessage, EmailSender
from app.modules.admin_audit import service as audit
from app.modules.curriculum import exams
from app.modules.identity import security
from app.modules.identity.models import (
    AuthSession,
    ConsentRecord,
    EmailToken,
    Enrolment,
    StudentProfile,
    User,
)

TERMS_VERSION = "draft-0.1"
PRIVACY_VERSION = "draft-0.1"
GUARDIAN_CONSENT_VERSION = "draft-0.1"
AI_TUTOR_VERSION = "draft-0.1"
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
}
NICKNAME_RE = re.compile(r"^[\w .'-]{1,40}$")
ACCOUNT_TYPES = ("parent", "learner")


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


def now() -> datetime:
    return datetime.now(UTC)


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
        own_name = ""
        if account_type == "learner":
            own_name = self._check_nickname(nickname or "")
            self._check_exam(exam_code)
        security.check_password_policy(password, email)
        existing = self._user_by_email(email)
        if existing is not None:
            self._send(email, "You already have an Examutor account",
                       "Someone tried to create an account with this email. If it was you, "
                       "sign in or reset your password at "
                       f"{self.settings.public_base_url}/sign-in. "
                       "If not, you can ignore this message.")
            return
        user = User(email=email, password_hash=security.hash_password(password), role="guardian",
                    account_type=account_type)
        self.db.add(user)
        self.db.flush()
        for kind in ("terms", "privacy"):
            self._record_consent(user.id, None, kind, True, "in_app")
        if account_type == "learner":
            self._add_profile(user, own_name, "18+", None, "standard", exam_code, is_self=True)
        self._issue_email_link(user, "verify_email", email, "/verify-email",
                               "Confirm your Examutor email",
                               "Confirm your email to finish creating your account.")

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
        return self._new_session(user)

    def _new_session(self, user: User) -> IssuedSession:
        token, csrf = security.new_token(), security.new_token()
        expires = now() + timedelta(days=self.settings.session_ttl_days)
        self.db.add(AuthSession(user_id=user.id, token_hash=security.token_hash(token),
                                csrf_hash=security.token_hash(csrf), expires_at=expires))
        self.db.flush()
        return IssuedSession(token, csrf, expires, user)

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
        self._issue_email_link(user, "reset_password", email, "/reset-password",
                               "Reset your Examutor password",
                               "Use this link to choose a new password. It works once for an hour. "
                               "If you did not ask for it, ignore this email.")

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

    # ---- student profiles and consent ---------------------------------------------------
    def create_student(self, guardian: User, nickname: str, age_band: str,
                       turns_18_month: date | None = None, timing_profile: str = "standard",
                       exam_code: str = exams.DEFAULT_EXAM, for_self: bool = False
                       ) -> StudentProfile:
        """Add a child (consent by email link) or, with `for_self`, the account holder's own
        adult study profile (consent recorded in the app: they are signed in and verified)."""
        if guardian.role != "guardian":
            raise NotFound
        nickname = self._check_nickname(nickname)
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
        self._issue_email_link(guardian, "guardian_consent", guardian.email,
                               f"/consent/{profile.id}", "Confirm consent for your student",
                               f"Review what Examutor collects and confirm consent for "
                               f"{profile.nickname}. Until you confirm, they cannot save progress.",
                               profile_id=profile.id)
        audit.record(self.db, guardian.id, "student_created", "student_profile", str(profile.id))
        return profile

    def confirm_guardian_consent(self, token: str) -> StudentProfile:
        row = self._consume(token, "guardian_consent")
        if row.student_profile_id is None or row.user_id is None:
            raise InvalidToken
        profile = self.db.get(StudentProfile, row.student_profile_id)
        if profile is None or profile.deleted_at is not None:
            raise InvalidToken
        self._record_consent(row.user_id, profile.id, "guardian_consent", True, "email_link")
        return profile

    def set_optional_consent(self, guardian: User, profile_id: UUID, kind: str,
                             granted: bool) -> None:
        if kind not in OPTIONAL_CONSENTS:
            raise InvalidInput("Unknown consent.")
        profile = self.owned_profile(guardian, profile_id)
        if kind == "ai_tutor" and granted and not self.has_consent(profile.id, "guardian_consent"):
            raise InvalidInput("Confirm guardian consent first.")
        self._record_consent(guardian.id, profile.id, kind, granted, "in_app")
        audit.record(self.db, guardian.id, "consent_changed", "student_profile", str(profile.id),
                     {"kind": kind, "granted": granted})

    def own_profile(self, user: User) -> StudentProfile | None:
        """The account holder's own study profile, if they study too."""
        return self.db.scalar(select(StudentProfile).where(
            StudentProfile.login_user_id == user.id, StudentProfile.deleted_at.is_(None)))

    def enrolments(self, profile_id: UUID) -> list[str]:
        return list(self.db.scalars(
            select(Enrolment.exam_code).where(Enrolment.student_profile_id == profile_id)
            .order_by(Enrolment.created_at, Enrolment.exam_code)))

    def enrol(self, user: User, profile_id: UUID, exam_code: str) -> list[str]:
        """Open another course for a student. Repeating it changes nothing (invariant 6)."""
        profile = self.owned_profile(user, profile_id)
        self._check_exam(exam_code)
        if exam_code not in self.enrolments(profile.id):
            self.db.add(Enrolment(student_profile_id=profile.id, exam_code=exam_code))
            self.db.flush()
        return self.enrolments(profile.id)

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

    def owned_profile(self, user: User, profile_id: UUID) -> StudentProfile:
        """Ownership check for every learner resource (invariant 7)."""
        profile = self.db.get(StudentProfile, profile_id)
        if (profile is None or profile.deleted_at is not None
                or user.id not in (profile.guardian_user_id, profile.login_user_id)):
            raise NotFound
        return profile

    def list_students(self, user: User) -> list[StudentProfile]:
        return list(self.db.scalars(
            select(StudentProfile).where(
                (StudentProfile.guardian_user_id == user.id)
                | (StudentProfile.login_user_id == user.id),
                StudentProfile.deleted_at.is_(None),
            ).order_by(StudentProfile.created_at)
        ))

    def export_student(self, guardian: User, profile_id: UUID) -> dict[str, Any]:
        profile = self.owned_profile(guardian, profile_id)
        consents = self.db.scalars(
            select(ConsentRecord).where(ConsentRecord.student_profile_id == profile.id)
            .order_by(ConsentRecord.seq)
        )
        return {
            "profile": {"id": str(profile.id), "nickname": profile.nickname,
                        "age_band": profile.age_band, "timing_profile": profile.timing_profile,
                        "target_score": profile.target_score,
                        "exams": self.enrolments(profile.id),
                        "created_at": profile.created_at.isoformat()},
            "consents": [
                {"kind": c.kind, "granted": c.granted, "method": c.method,
                 "document_version": c.document_version,
                 "recorded_at": c.recorded_at.isoformat()}
                for c in consents
            ],
        }

    def delete_student(self, guardian: User, profile_id: UUID) -> None:
        profile = self.owned_profile(guardian, profile_id)
        audit.record(self.db, guardian.id, "student_deleted", "student_profile", str(profile.id))
        self.db.delete(profile)  # exam data cascades; consent records are kept per the policy
        self.db.flush()

    # ---- helpers -----------------------------------------------------------------------
    @staticmethod
    def _check_nickname(nickname: str) -> str:
        if not NICKNAME_RE.match(nickname.strip()):
            raise InvalidInput("Use a nickname of 1 to 40 characters. No full names needed.")
        return nickname.strip()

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

    def _issue_email_link(self, user: User, purpose: str, to: str, path: str, subject: str,
                          intro: str, profile_id: UUID | None = None) -> None:
        token = security.new_token()
        self.db.add(EmailToken(user_id=user.id, student_profile_id=profile_id, purpose=purpose,
                               target_email=to, token_hash=security.token_hash(token),
                               expires_at=now() + TOKEN_TTL[purpose]))
        self.db.flush()
        link = f"{self.settings.public_base_url}{path}?token={token}"
        self._send(to, subject, f"{intro}\n\n{link}\n\nExamutor is an independent SAT practice "
                   "service, not affiliated with College Board.")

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

    def _send(self, to: str, subject: str, text: str) -> None:
        self.mailer.send(EmailMessage(to=to, subject=subject, text=text))
