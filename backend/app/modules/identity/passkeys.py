"""Passkeys (WebAuthn Level 3) for staff and parents. Rasikh 2031, stream B4 part 2.

A passkey is a key pair made on the person's own phone, tablet or laptop and unlocked there with
Face ID, a fingerprint or the device PIN. Rasikh keeps the public key only. Because the device
checks the person (user verification is required) and a passkey only answers to Rasikh's own web
address, a passkey sign-in counts as both steps: it cannot be phished, and nothing reusable is
typed.

Rules (each has a test in tests/test_b4_passkeys.py):
- Pupils never use passkeys here (school-issued sign-ins, or pictures for the youngest).
- Adding a passkey while signed in needs the current authenticator code if the person has an
  authenticator, or a sign-in from the last 15 minutes if they only have passkeys. A stolen
  session alone cannot add a lasting way in.
- At the second step of sign-in, a passkey may stand in for the authenticator code; a person who
  must set up a second factor may choose a passkey instead of an authenticator app.
- A sign counter that goes backwards (a cloned key) is refused and audited.
- `identity.staff_passkeys` off at any of a person's schools turns passkeys off for them.
"""

import json
import logging
import secrets
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import parse_authentication_credential_json
from webauthn.helpers.exceptions import (
    InvalidAuthenticationResponse,
    InvalidJSONStructure,
    InvalidRegistrationResponse,
)
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    AuthenticatorTransport,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from app.config import Settings
from app.modules.admin_audit import service as audit
from app.modules.identity import security
from app.modules.identity.models import AuthSession, User
from app.modules.identity.passkey_models import Passkey, PasskeyCeremony
from app.modules.identity.service import (
    AuthError,
    InvalidInput,
    InvalidToken,
    IssuedSession,
    NotFound,
)
from app.modules.identity.sso_service import Confirmed, StaffSignIn, now
from app.modules.policy.catalogue_b4 import STAFF_PASSKEYS

log = logging.getLogger("rasikh.identity.passkeys")

CEREMONY_TTL = timedelta(minutes=10)
FRESH_SIGN_IN = timedelta(minutes=15)
MAX_PASSKEYS = 10
TIMEOUT_MS = 120_000
RP_NAME = "Rasikh"


class PasskeysOff(Exception):
    """Passkeys are switched off for this person (a school setting), or they are a pupil."""


@dataclass
class Ceremony:
    token: str
    options: dict[str, Any]  # PublicKeyCredential{Creation,Request}Options as JSON


def rp_id(settings: Settings) -> str:
    return settings.webauthn_rp_id or (urlsplit(settings.public_base_url).hostname or "localhost")


def _transports(raw: object) -> list[str]:
    known = {t.value for t in AuthenticatorTransport}
    return [t for t in raw if isinstance(t, str) and t in known][:8] \
        if isinstance(raw, list) else []


class Passkeys:
    def __init__(self, staff: StaffSignIn) -> None:
        self.staff = staff
        self.db: Session = staff.db
        self.settings: Settings = staff.settings

    # ---- who may use passkeys -----------------------------------------------------------
    def allowed(self, user: User) -> bool:
        if user.role == "student" or user.status != "active":
            return False
        return all(v is True for v in self.staff._school_values(
            STAFF_PASSKEYS, self.staff.staff_schools(user.id)))

    def _require_allowed(self, user: User) -> None:
        if not self.allowed(user):
            raise PasskeysOff

    def of(self, user_id: UUID) -> list[Passkey]:
        return list(self.db.scalars(select(Passkey).where(Passkey.user_id == user_id)
                                    .order_by(Passkey.created_at)))

    def count(self, user_id: UUID) -> int:
        return int(self.db.scalar(select(func.count()).select_from(Passkey).where(
            Passkey.user_id == user_id)) or 0)

    # ---- ceremonies -----------------------------------------------------------------------
    def _ceremony(self, purpose: str, user_id: UUID | None, options_json: str,
                  challenge: bytes, mfa_challenge_id: UUID | None = None) -> Ceremony:
        token = security.new_token()
        self.db.add(PasskeyCeremony(token_hash=security.token_hash(token), purpose=purpose,
                                    challenge=challenge, user_id=user_id,
                                    mfa_challenge_id=mfa_challenge_id,
                                    expires_at=now() + CEREMONY_TTL))
        self.db.flush()
        return Ceremony(token, json.loads(options_json))

    def _open(self, token: str, purpose: str) -> PasskeyCeremony:
        row = self.db.scalar(select(PasskeyCeremony).where(
            PasskeyCeremony.token_hash == security.token_hash(token)).with_for_update())
        if row is None or row.used_at is not None or row.expires_at <= now() \
                or row.purpose != purpose:
            raise InvalidToken
        row.used_at = now()  # single use, whatever the answer
        self.db.flush()
        return row

    # ---- add a passkey ------------------------------------------------------------------
    def _registration_options(self, user: User, purpose: str,
                              mfa_challenge_id: UUID | None = None) -> Ceremony:
        self._require_allowed(user)
        if self.count(user.id) >= MAX_PASSKEYS:
            raise InvalidInput(f"You already have {MAX_PASSKEYS} passkeys. Remove one first.")
        challenge = secrets.token_bytes(32)
        opts = generate_registration_options(
            rp_id=rp_id(self.settings), rp_name=RP_NAME, user_id=user.id.bytes,
            user_name=user.email, user_display_name=user.email,
            challenge=challenge, timeout=TIMEOUT_MS,
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.REQUIRED,
                user_verification=UserVerificationRequirement.REQUIRED),
            exclude_credentials=[PublicKeyCredentialDescriptor(id=p.credential_id)
                                 for p in self.of(user.id)])
        return self._ceremony(purpose, user.id, options_to_json(opts), challenge,
                              mfa_challenge_id)

    def _fresh(self, session: AuthSession) -> bool:
        return session.created_at >= now() - FRESH_SIGN_IN

    def start_registration(self, user: User, session: AuthSession,
                           current_code: str | None) -> Ceremony:
        """Signed in: add a passkey on this device."""
        if self.staff._factor(user.id) is not None:
            if not (current_code and self.staff._check_code(user.id, current_code)):
                raise AuthError
        elif self.count(user.id) and not self._fresh(session):
            raise AuthError
        return self._registration_options(user, "register")

    def _store(self, user: User, row: PasskeyCeremony, credential: dict[str, Any],
               name: str) -> Passkey:
        try:
            v = verify_registration_response(
                credential=credential, expected_challenge=row.challenge,
                expected_rp_id=rp_id(self.settings), expected_origin=self.settings.public_base_url,
                require_user_verification=True)
        except (InvalidRegistrationResponse, InvalidJSONStructure, ValueError, KeyError) as exc:
            log.info("passkey registration refused: %s", type(exc).__name__)
            raise AuthError from exc
        if self.db.scalar(select(Passkey.id).where(Passkey.credential_id == v.credential_id)):
            raise AuthError
        label = " ".join(name.split())[:60] or "Passkey"
        pk = Passkey(user_id=user.id, credential_id=v.credential_id,
                     public_key=v.credential_public_key, sign_count=v.sign_count,
                     transports=_transports(credential.get("response", {}).get("transports")
                                            if isinstance(credential.get("response"), dict)
                                            else None),
                     backed_up=v.credential_backed_up, name=label)
        self.db.add(pk)
        self.db.flush()
        audit.record(self.db, user.id, "passkey_added", "identity_passkey", str(pk.id), None)
        return pk

    def finish_registration(self, user: User, token: str, credential: dict[str, Any],
                            name: str) -> Passkey:
        row = self._open(token, "register")
        if row.user_id != user.id:
            raise InvalidToken
        return self._store(user, row, credential, name)

    # At the second step: "set up a passkey" instead of an authenticator app.
    def start_enrolment(self, challenge_token: str) -> Ceremony:
        mc, user = self.staff._open_challenge(challenge_token, "enrol")
        return self._registration_options(user, "register", mc.id)

    def finish_enrolment(self, challenge_token: str, token: str, credential: dict[str, Any],
                         name: str) -> Confirmed:
        mc, user = self.staff._open_challenge(challenge_token, "enrol")
        row = self._open(token, "register")
        if row.user_id != user.id or row.mfa_challenge_id != mc.id:
            raise InvalidToken
        try:
            self._store(user, row, credential, name)
        except AuthError:
            self.staff._failed(mc)
            raise
        mc.used_at = now()
        # Recovery codes too: a lost phone must not lock a teacher out on a school morning.
        codes = self.staff._new_recovery_codes(user.id)
        return Confirmed(codes, self.staff.identity.start_session(user))

    # ---- sign in with a passkey ---------------------------------------------------------
    def _request_options(self, purpose: str, user: User | None,
                         mfa_challenge_id: UUID | None = None) -> Ceremony:
        challenge = secrets.token_bytes(32)
        allow = [PublicKeyCredentialDescriptor(id=p.credential_id)
                 for p in self.of(user.id)] if user is not None else None
        opts = generate_authentication_options(
            rp_id=rp_id(self.settings), challenge=challenge, timeout=TIMEOUT_MS,
            allow_credentials=allow, user_verification=UserVerificationRequirement.REQUIRED)
        return self._ceremony(purpose, user.id if user else None, options_to_json(opts),
                              challenge, mfa_challenge_id)

    def start_sign_in(self) -> Ceremony:
        """No email first: the device offers the passkeys it holds for Rasikh."""
        return self._request_options("sign_in", None)

    def _check(self, row: PasskeyCeremony, credential: dict[str, Any]) -> User:
        try:
            parsed = parse_authentication_credential_json(credential)
        except (InvalidJSONStructure, ValueError, KeyError) as exc:
            raise AuthError from exc
        pk = self.db.scalar(select(Passkey).where(
            Passkey.credential_id == parsed.raw_id).with_for_update())
        if pk is None or (row.user_id is not None and pk.user_id != row.user_id):
            raise AuthError
        try:
            v = verify_authentication_response(
                credential=parsed, expected_challenge=row.challenge,
                expected_rp_id=rp_id(self.settings), expected_origin=self.settings.public_base_url,
                credential_public_key=pk.public_key, credential_current_sign_count=pk.sign_count,
                require_user_verification=True)
        except InvalidAuthenticationResponse as exc:
            if "sign count" in str(exc).lower():
                audit.record(self.db, pk.user_id, "passkey_clone_suspected", "identity_passkey",
                             str(pk.id), None)
            log.info("passkey sign-in refused")
            raise AuthError from exc
        user = self.db.get(User, pk.user_id)
        if user is None or not self.allowed(user):
            raise AuthError
        pk.sign_count, pk.backed_up, pk.last_used_at = (v.new_sign_count,
                                                        v.credential_backed_up, now())
        self.db.flush()
        return user

    def finish_sign_in(self, token: str, credential: dict[str, Any]) -> IssuedSession:
        row = self._open(token, "sign_in")
        user = self._check(row, credential)
        audit.record(self.db, user.id, "passkey_sign_in", "user", str(user.id), None)
        return self.staff.identity.start_session(user)

    # At the second step: a passkey instead of the six-digit code.
    def start_verify(self, challenge_token: str) -> Ceremony:
        mc, user = self.staff._open_challenge(challenge_token, "verify")
        if not self.count(user.id):
            raise InvalidToken
        return self._request_options("verify", user, mc.id)

    def finish_verify(self, challenge_token: str, token: str,
                      credential: dict[str, Any]) -> IssuedSession:
        mc, user = self.staff._open_challenge(challenge_token, "verify")
        row = self._open(token, "verify")
        if row.user_id != user.id or row.mfa_challenge_id != mc.id:
            raise InvalidToken
        try:
            self._check(row, credential)
        except AuthError:
            self.staff._failed(mc)
            raise
        mc.used_at = now()
        return self.staff.identity.start_session(user)

    # ---- manage -----------------------------------------------------------------------------
    def listing(self, user: User) -> list[dict[str, Any]]:
        return [{"id": str(p.id), "name": p.name, "added_at": p.created_at.isoformat(),
                 "last_used_at": p.last_used_at.isoformat() if p.last_used_at else None,
                 "synced": p.backed_up} for p in self.of(user.id)]

    def remove(self, user: User, passkey_id: UUID) -> None:
        pk = self.db.scalar(select(Passkey).where(Passkey.id == passkey_id,
                                                  Passkey.user_id == user.id))
        if pk is None:
            raise NotFound
        last = self.count(user.id) == 1 and self.staff._factor(user.id) is None
        if last and self.staff.mfa_required(user):
            raise InvalidInput("Your school requires a second step. Add an authenticator app "
                               "or another passkey before removing this one.")
        self.db.delete(pk)
        audit.record(self.db, user.id, "passkey_removed", "identity_passkey", str(passkey_id),
                     None)
        self.db.flush()
