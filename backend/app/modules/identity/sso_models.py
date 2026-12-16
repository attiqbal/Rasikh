"""identity tables for staff sign-in (Rasikh 2031, stream B4, migration r0017).

- `identity_sso_connections`: a school says "our staff sign in with this Microsoft Entra tenant
  (or Google Workspace domain)". Only these tenants are accepted for that school's staff.
- `identity_sso_links`: one Entra or Google account linked to one Rasikh user. Microsoft is keyed
  by tenant id + object id (`tid`, `oid`), Google by `sub`; never by the email, which can change.
- `identity_sso_states`: one sign-in round trip (state, nonce, PKCE verifier). Single use.
- `identity_mfa_factors`: an authenticator app (TOTP, RFC 6238). The secret is stored encrypted.
- `identity_mfa_recovery_codes`: one-time recovery codes, stored as hashes only.
- `identity_mfa_challenges`: the step between "password or SSO was right" and "signed in": a
  short-lived ticket that only the second factor (or a first enrolment) can turn into a session.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    select,
    text,
)
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

PROVIDERS = "('microsoft','google')"
# Links and round trips may also be to the national digital ID (part 2). Its subject is stored
# only as a keyed hash (HMAC-SHA256), never as the national identifier itself.
LINK_PROVIDERS = "('microsoft','google','national_id')"


class SsoConnection(Base):
    __tablename__ = "identity_sso_connections"
    __table_args__ = (
        CheckConstraint(f"provider in {PROVIDERS}", name="provider"),
        Index("uq_identity_sso_connections_active", "organisation_id", "provider", "tenant",
              unique=True, postgresql_where=text("disabled_at is null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    provider: Mapped[str] = mapped_column(String(16))
    # Microsoft: the Entra tenant id (a GUID, `tid`). Google: the Workspace domain (`hd`).
    tenant: Mapped[str] = mapped_column(String(255))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    disabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    disabled_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class SsoLink(Base):
    __tablename__ = "identity_sso_links"
    __table_args__ = (
        CheckConstraint(f"provider in {LINK_PROVIDERS}", name="provider"),
        UniqueConstraint("provider", "tenant", "subject", name="uq_identity_sso_links_subject"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(16))
    tenant: Mapped[str] = mapped_column(String(255))  # Entra tid, or Google hd ("" if none)
    # Entra oid, Google sub, or for national_id the hex HMAC of the national subject.
    subject: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SsoState(Base):
    __tablename__ = "identity_sso_states"
    __table_args__ = (
        CheckConstraint(f"provider in {LINK_PROVIDERS}", name="provider"),
        CheckConstraint("intent in ('sign_in','link')", name="intent"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    state_hash: Mapped[str] = mapped_column(String(64), unique=True)
    nonce: Mapped[str] = mapped_column(String(64))
    code_verifier: Mapped[str] = mapped_column(String(128))
    provider: Mapped[str] = mapped_column(String(16))
    intent: Mapped[str] = mapped_column(String(8))
    # For intent "link": the signed-in user who asked to link this account.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MfaFactor(Base):
    __tablename__ = "identity_mfa_factors"
    __table_args__ = (
        CheckConstraint("kind in ('totp')", name="kind"),
        Index("uq_identity_mfa_factors_active", "user_id", "kind", unique=True,
              postgresql_where=text("revoked_at is null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(8), default="totp", server_default="totp")
    # AES-256-GCM: 12-byte nonce + ciphertext + tag, keyed by settings.mfa_encryption_key.
    secret_encrypted: Mapped[bytes] = mapped_column(LargeBinary)
    key_id: Mapped[str] = mapped_column(String(16))  # which key encrypted it (rotation)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The last 30-second step accepted: a code is never accepted twice (replay).
    last_step: Mapped[int | None] = mapped_column(BigInteger)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MfaRecoveryCode(Base):
    __tablename__ = "identity_mfa_recovery_codes"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True)
    code_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MfaChallenge(Base):
    __tablename__ = "identity_mfa_challenges"
    __table_args__ = (
        CheckConstraint("purpose in ('verify','enrol')", name="purpose"),
        CheckConstraint("via in ('password','microsoft','google','national_id')", name="via"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    purpose: Mapped[str] = mapped_column(String(8))
    via: Mapped[str] = mapped_column(String(12))
    attempts: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# PDPPL export and erase (B0 contract), keyed by the sign-in account. Exports never include an
# authenticator secret, a recovery code hash or a challenge token. Pupils never hold these rows
# (school sign-in only), but the hook covers any account that does.
def _export_links(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    return [{"provider": r.provider, "tenant": r.tenant, "linked_at": r.created_at.isoformat()}
            for r in db.scalars(select(SsoLink).where(SsoLink.user_id == user_id))]


def _export_factors(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    return [{"kind": r.kind, "added_at": r.created_at.isoformat(),
             "confirmed_at": r.confirmed_at.isoformat() if r.confirmed_at else None,
             "removed_at": r.revoked_at.isoformat() if r.revoked_at else None}
            for r in db.scalars(select(MfaFactor).where(MfaFactor.user_id == user_id))]


def _export_nothing(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    return []  # one-time codes and sign-in tickets: secrets with no content for the person


register_personal_data("identity_sso_links", "user_id", _export_links, keyed_by="user")
register_personal_data("identity_mfa_factors", "user_id", _export_factors, keyed_by="user")
register_personal_data("identity_mfa_recovery_codes", "user_id", _export_nothing,
                       keyed_by="user")
register_personal_data("identity_mfa_challenges", "user_id", _export_nothing, keyed_by="user")
register_personal_data("identity_sso_states", "user_id", _export_nothing, keyed_by="user")

# NCSA classification and retention (B0 contract; the same rules are in migration r0017).
classify("identity_sso_connections", Classification.C1,
         "kept while the school uses it; disabled rows kept for the audit trail")
classify("identity_sso_links", Classification.C3,
         "credential link; erased with the account or when the person unlinks it")
classify("identity_sso_states", Classification.C3,
         "sign-in round trip; deleted a day after it expires (daily job)")
classify("identity_mfa_factors", Classification.C3,
         "encrypted credential; deleted 30 days after removal, erased with the account")
classify("identity_mfa_recovery_codes", Classification.C3,
         "hashed credential; deleted 30 days after use or replacement")
classify("identity_mfa_challenges", Classification.C3,
         "sign-in ticket; deleted a day after it expires (daily job)")
