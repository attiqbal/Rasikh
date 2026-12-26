"""Staff sign-in: school SSO connections, Microsoft/Google sign-in, MFA, staff accounts (B4).

Rules (each has a test in tests/test_b4_sso_mfa.py):
- A first factor (password, or a school account) never gives a session on its own when a second
  factor is due. It gives a short-lived challenge that only a valid code, a recovery code or a
  first authenticator enrolment turns into a session.
- A second factor is due when the person has one, or when they are staff and
  `identity.staff_mfa_required` holds for any of their schools. Authority admins and Rasikh staff
  always need one: they see across schools.
- School SSO: only tenants the school connected are accepted for its staff. A link between an
  Entra/Google account and a Rasikh user is keyed by tenant + subject, never by email. A first
  link by email is made only when every school the person works in has connected that tenant;
  otherwise the person links it themselves while signed in. Removing the connection or the staff
  role stops SSO sign-in at once.
- Pupils never sign in with school SSO here (they use school-issued sign-ins, WS3).
"""

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.admin_audit import service as audit
from app.modules.identity import mfa, national_id, security
from app.modules.identity.models import User
from app.modules.identity.passkey_models import Passkey, PasskeyCeremony
from app.modules.identity.service import (
    AuthError,
    IdentityService,
    InvalidInput,
    InvalidToken,
    IssuedSession,
    NotFound,
    normalise_email,
)
from app.modules.identity.sso import GUID, SsoClient, SsoError, SsoIdentity
from app.modules.identity.sso_models import (
    MfaChallenge,
    MfaFactor,
    MfaRecoveryCode,
    SsoConnection,
    SsoLink,
    SsoState,
)
from app.modules.policy.catalogue_b4 import (
    NATIONAL_ID_COUNTS_AS_MFA,
    NATIONAL_ID_SIGN_IN,
    SSO_COUNTS_AS_MFA,
    STAFF_MFA_REQUIRED,
    STAFF_PASSWORD_SIGN_IN,
    STAFF_SESSION_HOURS,
)
from app.modules.policy.registry import SettingDef
from app.modules.schools.access import STAFF_ROLES
from app.modules.schools.models import MembershipRow, Organisation
from app.modules.schools.service import PUPIL_EMAIL_DOMAIN
from app.modules.schools.store import DbSettingStore, chain_for
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

log = logging.getLogger("rasikh.identity.sso")

STATE_TTL = timedelta(minutes=10)
CHALLENGE_TTL = timedelta(minutes=10)
MAX_ATTEMPTS = 5
PROVIDERS = ("microsoft", "google")
_STAFF = frozenset(r.value for r in STAFF_ROLES)


def now() -> datetime:
    return datetime.now(UTC)


class NotLinked(Exception):
    """A school account that no Rasikh staff account may use yet."""


class PasswordOff(Exception):
    """The person's school asks staff to use their school account instead of a password."""


@dataclass
class Challenge:
    token: str
    purpose: str  # "verify" (enter a code) or "enrol" (set up an authenticator first)
    expires_at: datetime
    passkey: bool = False  # verify: the person may answer with a passkey instead of a code


@dataclass
class SignInOutcome:
    session: IssuedSession | None = None
    challenge: Challenge | None = None


@dataclass
class Enrolment:
    secret: str  # base32, for typing into the app
    otpauth_uri: str  # for the QR code


@dataclass
class Confirmed:
    recovery_codes: list[str]
    session: IssuedSession | None = None


class StaffSignIn:
    def __init__(self, db: Session, identity: IdentityService, settings: Settings) -> None:
        self.db, self.identity, self.settings = db, identity, settings
        self.store = DbSettingStore(db)

    # ---- who is staff where, and what their schools require ------------------------------
    def _memberships(self, user_id: UUID) -> list[MembershipRow]:
        return list(self.db.scalars(select(MembershipRow).where(
            MembershipRow.person_id == user_id, MembershipRow.revoked_at.is_(None))))

    def staff_schools(self, user_id: UUID) -> set[UUID]:
        return {m.organisation_id for m in self._memberships(user_id) if m.role in _STAFF}

    def _sees_across_schools(self, user: User) -> bool:
        return user.role == "admin" or any(
            m.role == Role.AUTHORITY_ADMIN.value for m in self._memberships(user.id))

    def _school_values(self, d: SettingDef, schools: Iterable[UUID]) -> list[object]:
        return [self.store.resolve(d.key, chain_for(self.db, Level.SCHOOL, s)).value
                for s in schools]

    def mfa_required(self, user: User) -> bool:
        if not self.settings.staff_mfa_enforced:
            return False
        if self._sees_across_schools(user):
            return True
        return any(v is True for v in self._school_values(STAFF_MFA_REQUIRED,
                                                          self.staff_schools(user.id)))

    def _all_schools(self, user: User, d: SettingDef) -> bool:
        """True only for school staff whose every school has `d` on (never for people who see
        across schools)."""
        if self._sees_across_schools(user):
            return False
        schools = self.staff_schools(user.id)
        return bool(schools) and all(v is True for v in self._school_values(d, schools))

    def _sso_counts_as_mfa(self, user: User) -> bool:
        return self._all_schools(user, SSO_COUNTS_AS_MFA)

    def national_id_allowed(self, user: User) -> bool:
        return user.status == "active" and self._all_schools(user, NATIONAL_ID_SIGN_IN)

    def password_allowed(self, user: User) -> bool:
        return all(v is True for v in self._school_values(STAFF_PASSWORD_SIGN_IN,
                                                          self.staff_schools(user.id)))

    def session_lifetime(self, user: User) -> timedelta | None:
        """How long this person's sign-in lasts. Staff get the shortest time any of their
        schools has set (identity.staff_session_hours, one working day unless a school
        chooses otherwise); people who see across schools never get longer than the default.
        Parents and learners keep the usual length (None)."""
        hours = [int(str(v)) for v in self._school_values(STAFF_SESSION_HOURS,
                                                          self.staff_schools(user.id))]
        if self._sees_across_schools(user):
            hours.append(int(str(STAFF_SESSION_HOURS.default)))
        return timedelta(hours=min(hours)) if hours else None

    def start(self, user: User) -> IssuedSession:
        """Every staff sign-in ends here, so the school's sign-in length always applies."""
        return self.identity.start_session(user, lifetime=self.session_lifetime(user))

    # ---- first factor -> session or challenge -------------------------------------------
    def password_sign_in(self, email: str, password: str) -> SignInOutcome:
        user = self.identity.check_password(email, password)
        if not self.password_allowed(user):
            raise PasswordOff
        return self._after_first_factor(user, "password")

    def _has_passkey(self, user_id: UUID) -> bool:
        return self.db.scalar(select(Passkey.id).where(Passkey.user_id == user_id).limit(1)) \
            is not None

    def _has_second_factor(self, user_id: UUID) -> bool:
        return self._factor(user_id) is not None or self._has_passkey(user_id)

    def _after_first_factor(self, user: User, via: str) -> SignInOutcome:
        if (via in ("microsoft", "google") and self._sso_counts_as_mfa(user)) or (
                via == national_id.PROVIDER
                and self._all_schools(user, NATIONAL_ID_COUNTS_AS_MFA)):
            return SignInOutcome(session=self.start(user))
        if self._has_second_factor(user.id):
            return SignInOutcome(challenge=self._challenge(user, "verify", via))
        if self.mfa_required(user):
            return SignInOutcome(challenge=self._challenge(user, "enrol", via))
        return SignInOutcome(session=self.start(user))

    def gate(self, issued: IssuedSession, via: str) -> Challenge | None:
        """For a sign-in path that already made a session (Continue with Google, built for
        parents): if this person needs a second factor, revoke that session and return the
        challenge instead."""
        has = self._has_second_factor(issued.user.id)
        if not has and not self.mfa_required(issued.user):
            return None
        self.identity.logout(issued.token)
        self.db.flush()
        return self._challenge(issued.user, "verify" if has else "enrol", via)

    def _challenge(self, user: User, purpose: str, via: str) -> Challenge:
        token = security.new_token()
        expires = now() + CHALLENGE_TTL
        self.db.add(MfaChallenge(user_id=user.id, token_hash=security.token_hash(token),
                                 purpose=purpose, via=via, expires_at=expires))
        self.db.flush()
        return Challenge(token, purpose, expires,
                         passkey=purpose == "verify" and self._has_passkey(user.id))

    def _open_challenge(self, token: str, purpose: str) -> tuple[MfaChallenge, User]:
        row = self.db.scalar(select(MfaChallenge).where(
            MfaChallenge.token_hash == security.token_hash(token)).with_for_update())
        if (row is None or row.used_at is not None or row.expires_at <= now()
                or row.attempts >= MAX_ATTEMPTS or row.purpose != purpose):
            raise InvalidToken
        user = self.db.get(User, row.user_id)
        if user is None or user.status != "active":
            raise InvalidToken
        return row, user

    def _failed(self, row: MfaChallenge) -> None:
        row.attempts += 1
        self.db.flush()

    # ---- second factor ------------------------------------------------------------------
    def _factor(self, user_id: UUID, *, confirmed: bool = True) -> MfaFactor | None:
        stmt = select(MfaFactor).where(MfaFactor.user_id == user_id,
                                       MfaFactor.revoked_at.is_(None))
        stmt = stmt.where(MfaFactor.confirmed_at.is_not(None) if confirmed
                          else MfaFactor.confirmed_at.is_(None))
        return self.db.scalar(stmt.with_for_update())

    def _key(self) -> tuple[str, bytes]:
        return mfa.load_key(self.settings.mfa_encryption_key, self.settings.env)

    def _secret(self, f: MfaFactor) -> bytes:
        key_id, key = self._key()
        if f.key_id != key_id:
            raise mfa.MfaKeyError(f"authenticator secret was stored under key {f.key_id}")
        return mfa.decrypt(key, f.secret_encrypted, str(f.user_id))

    def _check_code(self, user_id: UUID, code: str) -> bool:
        """A current authenticator code, or an unused recovery code (used up here)."""
        f = self._factor(user_id)
        if f is None:
            return False
        step = mfa.matching_step(self._secret(f), code, now().timestamp(), f.last_step)
        if step is not None:
            f.last_step = step
            self.db.flush()
            return True
        rc = self.db.scalar(select(MfaRecoveryCode).where(
            MfaRecoveryCode.user_id == user_id,
            MfaRecoveryCode.code_hash == mfa.recovery_hash(code),
            MfaRecoveryCode.used_at.is_(None)).with_for_update())
        if rc is None:
            return False
        rc.used_at = now()
        audit.record(self.db, user_id, "mfa_recovery_code_used", "user", str(user_id), None)
        self.db.flush()
        return True

    def verify(self, token: str, code: str) -> IssuedSession:
        row, user = self._open_challenge(token, "verify")
        if not self._check_code(user.id, code):
            self._failed(row)
            raise AuthError
        row.used_at = now()
        return self.start(user)

    def _begin(self, user: User) -> Enrolment:
        key_id, key = self._key()
        old = self._factor(user.id, confirmed=False)
        if old is not None:
            old.revoked_at = now()
        secret = mfa.new_secret()
        self.db.add(MfaFactor(user_id=user.id, kind="totp", key_id=key_id,
                              secret_encrypted=mfa.encrypt(key, secret, str(user.id))))
        self.db.flush()
        return Enrolment(mfa.secret_b32(secret), mfa.otpauth_uri(secret, user.email))

    def _confirm(self, user: User, code: str) -> list[str] | None:
        pending = self._factor(user.id, confirmed=False)
        if pending is None:
            raise InvalidInput("Start again: scan the new code first.")
        step = mfa.matching_step(self._secret(pending), code, now().timestamp(), None)
        if step is None:
            return None
        current = self._factor(user.id)
        if current is not None:
            current.revoked_at = now()
            self.db.flush()
        pending.confirmed_at, pending.last_step = now(), step
        codes = self._new_recovery_codes(user.id)
        audit.record(self.db, user.id, "mfa_enrolled", "user", str(user.id), {"kind": "totp"})
        self.db.flush()
        return codes

    def _new_recovery_codes(self, user_id: UUID) -> list[str]:
        for rc in self.db.scalars(select(MfaRecoveryCode).where(
                MfaRecoveryCode.user_id == user_id, MfaRecoveryCode.used_at.is_(None))):
            rc.used_at = now()
        codes = mfa.new_recovery_codes()
        for c in codes:
            self.db.add(MfaRecoveryCode(user_id=user_id, code_hash=mfa.recovery_hash(c)))
        self.db.flush()
        return codes

    def enrol_start(self, token: str) -> Enrolment:
        _, user = self._open_challenge(token, "enrol")
        return self._begin(user)

    def enrol_confirm(self, token: str, code: str) -> Confirmed:
        row, user = self._open_challenge(token, "enrol")
        codes = self._confirm(user, code)
        if codes is None:
            self._failed(row)
            raise AuthError
        row.used_at = now()
        return Confirmed(codes, self.start(user))

    # ---- signed in: manage your own authenticator ---------------------------------------
    def status(self, user: User) -> dict[str, object]:
        f = self._factor(user.id)
        left = self.db.scalar(select(func.count()).select_from(MfaRecoveryCode).where(
            MfaRecoveryCode.user_id == user.id, MfaRecoveryCode.used_at.is_(None))) or 0
        links = self.db.scalars(select(SsoLink).where(SsoLink.user_id == user.id)
                                .order_by(SsoLink.created_at))
        return {"authenticator": f is not None,
                "since": f.confirmed_at.isoformat() if f and f.confirmed_at else None,
                "recovery_codes_left": int(left) if f else 0,
                "required": self.mfa_required(user),
                "password_sign_in": self.password_allowed(user),
                "passkeys": self._has_passkey(user.id),
                "school_accounts": [{"id": str(link.id), "provider": link.provider,
                                     "tenant": link.tenant} for link in links]}

    def _needs_current_code(self, user: User, code: str | None) -> None:
        if self._factor(user.id) is not None and not (code and self._check_code(user.id, code)):
            raise AuthError

    def start_own_enrolment(self, user: User, current_code: str | None) -> Enrolment:
        """Add an authenticator, or move to a new phone (needs a code from the old one)."""
        self._needs_current_code(user, current_code)
        return self._begin(user)

    def confirm_own_enrolment(self, user: User, code: str) -> list[str]:
        codes = self._confirm(user, code)
        if codes is None:
            raise AuthError
        return codes

    def regenerate_recovery_codes(self, user: User, code: str) -> list[str]:
        if self._factor(user.id) is None:
            raise InvalidInput("Add an authenticator app first.")
        self._needs_current_code(user, code)
        audit.record(self.db, user.id, "mfa_recovery_codes_renewed", "user", str(user.id), None)
        return self._new_recovery_codes(user.id)

    def remove_own_factor(self, user: User, code: str) -> None:
        if self.mfa_required(user) and not self._has_passkey(user.id):
            raise InvalidInput("Your school requires an authenticator. Move it to a new phone "
                               "instead of removing it.")
        self._needs_current_code(user, code)
        self._drop_factor(user.id)
        audit.record(self.db, user.id, "mfa_removed", "user", str(user.id), None)

    def _drop_factor(self, user_id: UUID) -> None:
        for f in self.db.scalars(select(MfaFactor).where(MfaFactor.user_id == user_id,
                                                         MfaFactor.revoked_at.is_(None))):
            f.revoked_at = now()
        for rc in self.db.scalars(select(MfaRecoveryCode).where(
                MfaRecoveryCode.user_id == user_id, MfaRecoveryCode.used_at.is_(None))):
            rc.used_at = now()
        self.db.flush()

    def admin_reset(self, admin: User, org_id: UUID, email: str) -> None:
        """A school admin clears a colleague's authenticator (lost phone). Only for a person
        whose every staff role is in schools this admin runs, so it cannot reach another school.
        Signs the person out everywhere; they set up a new one at their next sign-in."""
        mine = {m.organisation_id for m in self._memberships(admin.id)
                if m.role == Role.SCHOOL_ADMIN.value}
        person = self._by_email(email)
        if org_id not in mine or person is None:
            raise NotFound
        person_id = person.id
        theirs = self.staff_schools(person_id)
        if (not theirs or not theirs <= mine or person_id == admin.id
                or self._sees_across_schools(person)):
            raise NotFound
        self._drop_factor(person_id)
        for pk in self.db.scalars(select(Passkey).where(Passkey.user_id == person_id)):
            self.db.delete(pk)  # a lost phone may hold the passkey too
        self.identity.revoke_all_sessions(person_id)
        audit.record(self.db, admin.id, "mfa_reset_by_school_admin", "user", str(person_id),
                     {"organisation_id": str(org_id)})

    # ---- school SSO connections ---------------------------------------------------------
    def _admin_of(self, user: User, org_id: UUID) -> None:
        if self.db.get(Organisation, org_id) is None or not any(
                m.organisation_id == org_id and m.role == Role.SCHOOL_ADMIN.value
                for m in self._memberships(user.id)):
            raise NotFound

    def connections(self, user: User, org_id: UUID) -> list[SsoConnection]:
        self._admin_of(user, org_id)
        return list(self.db.scalars(select(SsoConnection).where(
            SsoConnection.organisation_id == org_id, SsoConnection.disabled_at.is_(None))
            .order_by(SsoConnection.created_at)))

    def add_connection(self, user: User, org_id: UUID, provider: str, tenant: str
                       ) -> SsoConnection:
        self._admin_of(user, org_id)
        tenant = tenant.strip().lower()
        if provider == "microsoft" and not GUID.match(tenant):
            raise InvalidInput("Enter the Microsoft Entra tenant ID (a GUID from the Entra "
                               "admin centre, Overview page).")
        if provider == "google" and ("." not in tenant or "@" in tenant or len(tenant) > 255):
            raise InvalidInput("Enter the school's Google Workspace domain, e.g. school.edu.qa.")
        if provider not in PROVIDERS:
            raise InvalidInput("Choose Microsoft or Google.")
        row = self.db.scalar(select(SsoConnection).where(
            SsoConnection.organisation_id == org_id, SsoConnection.provider == provider,
            SsoConnection.tenant == tenant, SsoConnection.disabled_at.is_(None)))
        if row is not None:
            return row  # idempotent
        row = SsoConnection(organisation_id=org_id, provider=provider, tenant=tenant,
                            created_by=user.id)
        self.db.add(row)
        self.db.flush()
        audit.record(self.db, user.id, "sso_connection_added", "identity_sso_connection",
                     str(row.id), {"provider": provider, "organisation_id": str(org_id)})
        return row

    def disable_connection(self, user: User, org_id: UUID, connection_id: UUID) -> None:
        self._admin_of(user, org_id)
        row = self.db.scalar(select(SsoConnection).where(
            SsoConnection.id == connection_id, SsoConnection.organisation_id == org_id))
        if row is None:
            raise NotFound
        if row.disabled_at is None:
            row.disabled_at, row.disabled_by = now(), user.id
            audit.record(self.db, user.id, "sso_connection_disabled", "identity_sso_connection",
                         str(row.id), None)
            self.db.flush()

    def _connected_schools(self, provider: str, tenant: str) -> set[UUID]:
        return set(self.db.scalars(select(SsoConnection.organisation_id).where(
            SsoConnection.provider == provider, SsoConnection.tenant == tenant,
            SsoConnection.disabled_at.is_(None))))

    # ---- SSO round trip -----------------------------------------------------------------
    def sso_start(self, client: SsoClient, redirect_uri: str, linking: User | None = None) -> str:
        state, nonce, verifier = security.new_token(), security.new_token(), security.new_token()
        self.db.add(SsoState(state_hash=security.token_hash(state), nonce=nonce,
                             code_verifier=verifier, provider=client.provider,
                             intent="link" if linking else "sign_in",
                             user_id=linking.id if linking else None,
                             expires_at=now() + STATE_TTL))
        self.db.flush()
        return client.auth_url(state, nonce, verifier, redirect_uri)

    def sso_finish(self, client: SsoClient, state: str, code: str, redirect_uri: str
                   ) -> SignInOutcome:
        row = self.db.scalar(select(SsoState).where(
            SsoState.state_hash == security.token_hash(state)).with_for_update())
        if (row is None or row.used_at is not None or row.expires_at <= now()
                or row.provider != client.provider):
            raise InvalidToken
        row.used_at = now()
        self.db.flush()
        try:
            ident = client.finish(code, row.code_verifier, row.nonce, redirect_uri)
        except SsoError as exc:
            log.info("sso finish failed: %s", exc)
            raise AuthError from exc
        if ident.provider == national_id.PROVIDER:
            return self._national_id_finish(row, ident)
        schools = self._connected_schools(ident.provider, ident.tenant)
        if row.intent == "link":
            user = self.db.get(User, row.user_id) if row.user_id else None
            if user is None or not (self.staff_schools(user.id) & schools):
                raise NotLinked
            self._link(user, ident)
            return SignInOutcome()
        user = self._sso_user(ident, schools)
        return self._after_first_factor(user, ident.provider)

    def _national_id_finish(self, row: SsoState, raw: SsoIdentity) -> SignInOutcome:
        """The raw national subject is hashed here and goes no further (module docstring of
        national_id)."""
        key = national_id.subject_key(self.settings)
        ident = SsoIdentity(raw.provider, raw.tenant,
                            national_id.subject_hash(key, raw.tenant, raw.subject), "")
        if row.intent == "link":
            user = self.db.get(User, row.user_id) if row.user_id else None
            if user is None or not self.national_id_allowed(user):
                raise NotLinked
            self._link(user, ident)
            return SignInOutcome()
        link = self.db.scalar(select(SsoLink).where(
            SsoLink.provider == ident.provider, SsoLink.tenant == ident.tenant,
            SsoLink.subject == ident.subject))
        user = self.db.get(User, link.user_id) if link is not None else None
        if link is None or user is None or not self.national_id_allowed(user):
            raise NotLinked
        link.last_used_at = now()
        return self._after_first_factor(user, national_id.PROVIDER)

    def _sso_user(self, ident: SsoIdentity, schools: set[UUID]) -> User:
        if not schools:
            raise NotLinked
        link = self.db.scalar(select(SsoLink).where(
            SsoLink.provider == ident.provider, SsoLink.tenant == ident.tenant,
            SsoLink.subject == ident.subject))
        if link is not None:
            user = self.db.get(User, link.user_id)
            if (user is None or user.status != "active"
                    or not (self.staff_schools(user.id) & schools)):
                raise NotLinked
            link.last_used_at = now()
            return user
        user = self._by_email(ident.email)
        if user is None or self._sees_across_schools(user):
            raise NotLinked
        theirs = self.staff_schools(user.id)
        if not theirs or not theirs <= schools:
            raise NotLinked
        self._link(user, ident)
        return user

    def _by_email(self, email: str) -> User | None:
        try:
            address = normalise_email(email)
        except InvalidInput:
            return None
        if address.endswith("@" + PUPIL_EMAIL_DOMAIN):
            return None
        user = self.db.scalar(select(User).where(func.lower(User.email) == address))
        return user if user is not None and user.status == "active" else None

    def _link(self, user: User, ident: SsoIdentity) -> None:
        existing = self.db.scalar(select(SsoLink).where(
            SsoLink.provider == ident.provider, SsoLink.tenant == ident.tenant,
            SsoLink.subject == ident.subject))
        if existing is not None:
            if existing.user_id != user.id:
                raise NotLinked  # that school account already belongs to someone else
            return
        link = SsoLink(user_id=user.id, provider=ident.provider, tenant=ident.tenant,
                       subject=ident.subject, last_used_at=now())
        self.db.add(link)
        self.db.flush()
        audit.record(self.db, user.id, "sso_account_linked", "identity_sso_link", str(link.id),
                     {"provider": ident.provider})

    def unlink(self, user: User, link_id: UUID) -> None:
        link = self.db.scalar(select(SsoLink).where(SsoLink.id == link_id,
                                                    SsoLink.user_id == user.id))
        if link is None:
            raise NotFound
        self.db.delete(link)
        audit.record(self.db, user.id, "sso_account_unlinked", "identity_sso_link",
                     str(link_id), None)
        self.db.flush()

    # ---- accounts made by a roster import ------------------------------------------------
    def provision_account(self, actor_id: UUID, email: str, kind: str) -> tuple[User, bool]:
        """The account for a teacher's or guardian's email from the school's roster: the
        existing one, or a new one with no password (staff sign in with the school account, or
        anyone sets a password through "forgot password", which also proves the mailbox).
        `kind` is "teacher" or "guardian", for the audit. Returns (user, created)."""
        address = normalise_email(email)
        if address.endswith("@" + PUPIL_EMAIL_DOMAIN):
            raise InvalidInput("A pupil sign-in cannot hold a staff or parent role.")
        user = self.db.scalar(select(User).where(func.lower(User.email) == address))
        if user is not None:
            if user.status in ("suspended", "closed"):
                raise InvalidInput("That staff account is closed.")
            return user, False
        user = User(email=address, password_hash=None, role="guardian", account_type="parent",
                    status="active")
        self.db.add(user)
        self.db.flush()
        audit.record(self.db, actor_id, "account_provisioned", "user", str(user.id),
                     {"via": "roster_import", "kind": kind})
        return user, True

    # ---- privacy: what B4 keeps about a person (for the B0 privacy hook) ----------------
    def export_person(self, user_id: UUID) -> dict[str, object]:
        links = self.db.scalars(select(SsoLink).where(SsoLink.user_id == user_id))
        f = self._factor(user_id)
        return {"school_accounts": [{"provider": x.provider, "tenant": x.tenant,
                                     "linked_at": x.created_at.isoformat()} for x in links],
                "authenticator_since": f.confirmed_at.isoformat() if f and f.confirmed_at
                else None}

    def erase_person(self, user_id: UUID) -> None:
        for model in (SsoLink, MfaFactor, MfaRecoveryCode, PasskeyCeremony, MfaChallenge,
                      SsoState, Passkey):
            for row in self.db.scalars(select(model).where(model.user_id == user_id)):
                self.db.delete(row)
        self.db.flush()


def housekeeping(db: Session, at: datetime) -> int:
    """Daily retention (app/privacy/job.py): sign-in round trips and MFA tickets a day after
    they expire, used or replaced recovery codes after 30 days, removed authenticators (their
    encrypted secrets) after 30 days. SSO links last as long as the account."""
    stale = at - timedelta(days=30)
    total = 0
    for stmt in (delete(SsoState).where(SsoState.expires_at < at - timedelta(days=1)),
                 delete(PasskeyCeremony).where(
                     PasskeyCeremony.expires_at < at - timedelta(days=1)),
                 delete(MfaChallenge).where(MfaChallenge.expires_at < at - timedelta(days=1)),
                 delete(MfaRecoveryCode).where(MfaRecoveryCode.used_at < stale),
                 delete(MfaFactor).where(MfaFactor.revoked_at < stale)):
        total += int(getattr(db.execute(stmt), "rowcount", 0) or 0)
    return total


def by_id(db: Session, user_id: UUID) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFound
    return user
