"""identity: users, student profiles, sessions, email tokens, consent records.

Model (docs/architecture/BUILD_PLAN.md section 4): a guardian user owns consent, billing and data
requests and creates student profiles. A student aged 16+ or an adult may also have their own
login. All learner data hangs off `student_profile_id`, and ownership is checked through
`guardian_user_id` / `login_user_id` (invariant 7).
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk


class User(Base):
    __tablename__ = "identity_users"
    __table_args__ = (
        CheckConstraint("role in ('guardian','student','reviewer','admin')", name="role"),
        CheckConstraint("status in ('pending','active','suspended','closed')", name="status"),
        CheckConstraint("account_type in ('parent','learner')", name="account_type"),
        CheckConstraint("locale in ('en','ar')", name="locale"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    email: Mapped[str] = mapped_column(String(320))  # the service stores it lower-cased
    password_hash: Mapped[str | None] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(16))
    # What the account holder signed up as. Only picks the home screen: a parent lands on the
    # family dashboard, a learner on their own study area. Both can own student profiles.
    account_type: Mapped[str] = mapped_column(String(8), default="parent",
                                              server_default="parent")
    status: Mapped[str] = mapped_column(String(16), default="pending", server_default="pending")
    # The interface language the account chose (Rasikh WS1), so it follows the person to another
    # device. Null until they choose; the school's language.default policy setting then applies.
    locale: Mapped[str | None] = mapped_column(String(2))
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Retention (docs/legal/data-retention-policy.md): the last day the account was used, when
    # the "your account will close" warning went out, and when a closed account was erased.
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    inactivity_warned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    purged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


Index("uq_identity_users_email_lower", func.lower(User.email), unique=True)


class StudentProfile(Base):
    """One learner. Only an age band and the month they turn 18 are stored, never a birth date."""

    __tablename__ = "identity_student_profiles"
    __table_args__ = (
        CheckConstraint("age_band in ('13-15','16-17','18+')", name="age_band"),
        CheckConstraint(
            "timing_profile in ('standard','time_and_half','double_time')", name="timing_profile"
        ),
        CheckConstraint("guardian_user_id is not null or login_user_id is not null", name="owner"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    guardian_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("identity_users.id"), index=True
    )
    login_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("identity_users.id"), index=True
    )
    nickname: Mapped[str] = mapped_column(String(40))
    age_band: Mapped[str] = mapped_column(String(8))
    turns_18_on: Mapped[date | None] = mapped_column(Date)
    timing_profile: Mapped[str] = mapped_column(
        String(16), default="standard", server_default="standard"
    )
    timing_scope: Mapped[str] = mapped_column(String(8), default="all", server_default="all")
    target_score: Mapped[int | None] = mapped_column()
    test_date: Mapped[date | None] = mapped_column(Date)
    # The child's own email while a parent's invite to sign in is open. Cleared once the child
    # accepts (their login account holds the email from then on) or the parent withdraws it.
    invite_email: Mapped[str | None] = mapped_column(String(320))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Turning 18 (docs/legal/guardian-consent.md): when the notice went out, and whether the
    # student asked to keep the guardian linked once they take over their own account.
    turning_18_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # When the one reminder "your student is waiting for your consent" was sent.
    consent_reminded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    keep_guardian_linked: Mapped[bool] = mapped_column(Boolean, default=False,
                                                       server_default="false")


class Enrolment(Base):
    """A student studying one exam (content/exams.json). Learner data is keyed by the profile;
    this row says which courses the profile has open, so new exams need no new accounts."""

    __tablename__ = "identity_enrolments"
    __table_args__ = (
        CheckConstraint(
            "outcome is null or outcome in ('passed','not_passed','declined')", name="outcome"
        ),
    )

    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), primary_key=True
    )
    exam_code: Mapped[str] = mapped_column(String(16), primary_key=True)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    # The day the learner sits the real exam, if they told us. Used only to time the feedback email.
    exam_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    result_email_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True)
    # How the real exam went, reported by the learner: passed / not_passed / declined
    # (prefer not to say).
    outcome: Mapped[str | None] = mapped_column(String(12), nullable=True)
    outcome_reported_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True)


class AuthSession(Base):
    """Server-side session. Only a hash of the cookie token is stored, so it can be revoked."""

    __tablename__ = "identity_sessions"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    last_seen_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class EmailToken(Base):
    """Single-use token for email verification, password reset and guardian consent links."""

    __tablename__ = "identity_email_tokens"
    __table_args__ = (
        CheckConstraint(
            "purpose in ('verify_email','reset_password','guardian_consent','child_invite',"
            "'change_email')",
            name="purpose",
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True
    )
    student_profile_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE")
    )
    purpose: Mapped[str] = mapped_column(String(24))
    target_email: Mapped[str] = mapped_column(String(320))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ConsentRecord(Base):
    """Append-only consent history. The current state is the latest row per (profile, kind).

    Backs docs/legal/guardian-consent.md: which document version was shown, when, and how.
    """

    __tablename__ = "identity_consent_records"
    __table_args__ = (
        CheckConstraint(
            "kind in ('terms','privacy','guardian_consent','ai_tutor','research','marketing')",
            name="kind",
        ),
        CheckConstraint("method in ('email_link','in_app','support','school')", name="method"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    # Strictly increasing order of events. Timestamps can tie inside one transaction.
    seq: Mapped[int] = mapped_column(BigInteger, Identity(always=True), unique=True)
    guardian_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id"), index=True
    )
    # No foreign key on purpose: the history is append-only and outlives a deleted profile
    # (kept as proof of consent for the retention period), so the profile row may disappear.
    student_profile_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    kind: Mapped[str] = mapped_column(String(24))
    document_version: Mapped[str] = mapped_column(String(32))
    granted: Mapped[bool] = mapped_column(Boolean)
    method: Mapped[str] = mapped_column(String(16))
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    recorded_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class ExternalLogin(Base):
    """A Google account linked to a user. `subject` is Google's stable id for the account."""

    __tablename__ = "identity_external_logins"
    __table_args__ = (
        CheckConstraint("provider in ('google')", name="provider"),
        UniqueConstraint("provider", "subject", name="uq_identity_external_logins_subject"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str] = mapped_column(String(16))
    subject: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class LoginState(Base):
    """One "Continue with Google" round trip: the state we sent and what to do on return.
    Single use, ten minutes. Only a hash of the state is stored."""

    __tablename__ = "identity_login_states"
    __table_args__ = (
        CheckConstraint("intent in ('sign_in','sign_up','accept_invite')", name="intent"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    state_hash: Mapped[str] = mapped_column(String(64), unique=True)
    nonce: Mapped[str] = mapped_column(String(64))
    code_verifier: Mapped[str] = mapped_column(String(128))
    intent: Mapped[str] = mapped_column(String(16))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
