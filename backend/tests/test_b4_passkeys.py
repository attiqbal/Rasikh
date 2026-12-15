"""B4 part 2: passkeys (WebAuthn) and the national digital ID slot.

A small software authenticator below makes real WebAuthn answers (ES256, "none" attestation),
so the server-side checks of py_webauthn run unchanged. What these tests pin down: a passkey
needs user verification and Rasikh's own origin; a stolen session cannot add one without the
current code; a cloned key (sign counter going back) is refused; a passkey can stand in for the
code at the second step; national ID links keep only a keyed hash, are made only while signed
in, and are off until a school switches them on."""

import base64
import hashlib
import json
import os
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import cbor2
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.main import app
from app.modules.identity import mfa, national_id
from app.modules.identity.models import AuthSession
from app.modules.identity.passkey_models import Passkey
from app.modules.identity.sso import SsoError, SsoIdentity
from app.modules.identity.sso_models import SsoLink
from tests.test_b4_sso_mfa import (
    API,
    World,
    _set,
    admin_with_mfa,
    build_world,
    enrol,
    first_factor,
    plain_login,
)


@pytest.fixture
def world(client: TestClient, session: Session) -> World:
    return build_world(client, session)

ORIGIN = "http://localhost:3000"
RP_ID = "localhost"
HMAC_KEY = base64.b64encode(b"n" * 32).decode()


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def unb64u(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


@dataclass
class SoftKey:
    """One passkey on a pretend phone."""

    origin: str = ORIGIN
    rp_id: str = RP_ID
    verify_user: bool = True
    key: ec.EllipticCurvePrivateKey = field(
        default_factory=lambda: ec.generate_private_key(ec.SECP256R1()))
    cred_id: bytes = field(default_factory=lambda: os.urandom(16))
    user_handle: bytes = b""
    count: int = 0

    def _client_data(self, kind: str, challenge: str) -> bytes:
        return json.dumps({"type": kind, "challenge": challenge, "origin": self.origin,
                           "crossOrigin": False}).encode()

    def _flags(self, extra: int = 0) -> bytes:
        return bytes([0x01 | (0x04 if self.verify_user else 0) | extra])

    def create(self, options: dict[str, Any]) -> dict[str, Any]:
        self.user_handle = unb64u(options["user"]["id"])
        nums = self.key.public_key().public_numbers()
        cose = cbor2.dumps({1: 2, 3: -7, -1: 1, -2: nums.x.to_bytes(32, "big"),
                            -3: nums.y.to_bytes(32, "big")})
        auth = (hashlib.sha256(self.rp_id.encode()).digest() + self._flags(0x40)
                + self.count.to_bytes(4, "big") + b"\0" * 16
                + len(self.cred_id).to_bytes(2, "big") + self.cred_id + cose)
        att = cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": auth})
        cd = self._client_data("webauthn.create", options["challenge"])
        return {"id": b64u(self.cred_id), "rawId": b64u(self.cred_id), "type": "public-key",
                "response": {"clientDataJSON": b64u(cd), "attestationObject": b64u(att),
                             "transports": ["internal"]},
                "clientExtensionResults": {}}

    def get(self, options: dict[str, Any], count: int | None = None) -> dict[str, Any]:
        self.count = self.count + 1 if count is None else count
        auth = (hashlib.sha256(self.rp_id.encode()).digest() + self._flags()
                + self.count.to_bytes(4, "big"))
        cd = self._client_data("webauthn.get", options["challenge"])
        sig = self.key.sign(auth + hashlib.sha256(cd).digest(), ec.ECDSA(hashes.SHA256()))
        return {"id": b64u(self.cred_id), "rawId": b64u(self.cred_id), "type": "public-key",
                "response": {"clientDataJSON": b64u(cd), "authenticatorData": b64u(auth),
                             "signature": b64u(sig), "userHandle": b64u(self.user_handle)},
                "clientExtensionResults": {}}


def add_passkey(client: TestClient, h: dict[str, str], key: SoftKey,
                code: str | None = None) -> int:
    r = client.post(f"{API}/me/passkeys/start", headers=h, json={"code": code})
    if r.status_code != 200:
        return r.status_code
    out = r.json()
    r = client.post(f"{API}/me/passkeys/finish", headers=h, json={
        "ceremony": out["ceremony"], "credential": key.create(out["options"]),
        "name": "My   phone"})
    return r.status_code


def passkey_sign_in(client: TestClient, key: SoftKey, count: int | None = None) -> Any:
    client.cookies.clear()
    out = client.post(f"{API}/auth/passkey/start").json()
    assert out["options"]["userVerification"] == "required"
    assert out["options"]["rpId"] == RP_ID
    return client.post(f"{API}/auth/passkey/finish", json={
        "ceremony": out["ceremony"], "credential": key.get(out["options"], count)})


# ---- passkeys without enforcement (a parent) ----------------------------------------------------

def test_a_parent_adds_a_passkey_and_signs_in_with_it(client: TestClient, world: World,
                                                       session: Session) -> None:
    h = plain_login(client, "parent@home.example.com")
    key = SoftKey()
    assert add_passkey(client, h, key) == 200
    row = session.scalar(select(Passkey))
    assert row is not None and row.name == "My phone" and row.transports == ["internal"]
    listing = client.get(f"{API}/me/passkeys").json()
    assert listing["available"] is True and len(listing["passkeys"]) == 1

    r = passkey_sign_in(client, key)
    assert r.status_code == 200, r.text
    assert client.get(f"{API}/me").json()["email"] == "parent@home.example.com"

    # A replayed answer to an old ceremony, and a cloned key, are both refused.
    out = client.post(f"{API}/auth/passkey/start").json()
    answer = key.get(out["options"])
    assert client.post(f"{API}/auth/passkey/finish", json={
        "ceremony": out["ceremony"], "credential": answer}).status_code == 200
    assert client.post(f"{API}/auth/passkey/finish", json={
        "ceremony": out["ceremony"], "credential": answer}).status_code == 400
    assert passkey_sign_in(client, key, count=1).status_code == 401  # counter went back


def test_passkeys_need_user_verification_and_our_own_origin(client: TestClient,
                                                            world: World) -> None:
    h = plain_login(client, "parent@home.example.com")
    assert add_passkey(client, h, SoftKey(verify_user=False)) == 401
    assert add_passkey(client, h, SoftKey(origin="https://rasikh.example.evil")) == 401
    key = SoftKey()
    assert add_passkey(client, h, key) == 200
    key.verify_user = False
    assert passkey_sign_in(client, key).status_code == 401
    key.verify_user, key.origin = True, "https://phish.example"
    assert passkey_sign_in(client, key).status_code == 401
    unknown = SoftKey()
    unknown.user_handle = b"x" * 16
    assert passkey_sign_in(client, unknown).status_code == 401


def test_a_second_passkey_needs_a_fresh_sign_in(client: TestClient, world: World,
                                                session: Session) -> None:
    h = plain_login(client, "parent@home.example.com")
    assert add_passkey(client, h, SoftKey()) == 200
    for s in session.scalars(select(AuthSession)):
        s.created_at = datetime.now(UTC) - timedelta(hours=1)
    session.flush()
    assert add_passkey(client, h, SoftKey()) == 401  # an old (maybe stolen) session
    passkey_id = client.get(f"{API}/me/passkeys").json()["passkeys"][0]["id"]
    assert client.delete(f"{API}/me/passkeys/{passkey_id}", headers=h).status_code == 204
    assert client.get(f"{API}/me/passkeys").json()["passkeys"] == []


def test_pupils_cannot_use_passkeys(client: TestClient, world: World) -> None:
    h = plain_login(client, "admin.a@a.example.com")
    klass = client.post(f"{API}/schools/orgs/{world.a}/classes", headers={
        **h, "Idempotency-Key": "key-0001"}, json={"name": "KG 1", "grade": 0,
                                             "academic_year": "2026-2027"})
    assert klass.status_code == 201, klass.text
    klass = klass.json()
    slip = client.post(f"{API}/schools/classes/{klass['id']}/generated-pupils", headers={
        **h, "Idempotency-Key": "key-0002"}, json={"count": 1}).json()["sign_ins"][0]
    client.cookies.clear()
    r = client.post(f"{API}/schools/pupil-sign-in", json={"username": slip["username"],
                                                          "secret": slip["secret"]})
    ph = {"X-CSRF-Token": r.json()["csrf_token"]}
    assert client.get(f"{API}/me/passkeys").json()["available"] is False
    assert add_passkey(client, ph, SoftKey()) == 403


# ---- with staff MFA enforced -------------------------------------------------------------------

@pytest.fixture
def enforced(world: World) -> Iterator[None]:
    app.dependency_overrides[get_settings] = lambda: Settings(staff_mfa_enforced=True)
    yield
    app.dependency_overrides.pop(get_settings, None)


@pytest.mark.usefixtures("enforced")
def test_a_teacher_can_choose_a_passkey_instead_of_an_app(client: TestClient,
                                                          world: World) -> None:
    out = first_factor(client, "t1@a.example.com")
    assert out["mfa"] == "enrol"
    key = SoftKey()
    r = client.post(f"{API}/auth/mfa/enrol/passkey/start", json={"challenge": out["challenge"]})
    assert r.status_code == 200, r.text
    opts = r.json()
    r = client.post(f"{API}/auth/mfa/enrol/passkey/finish", json={
        "challenge": out["challenge"], "ceremony": opts["ceremony"],
        "credential": key.create(opts["options"]), "name": "Laptop"})
    assert r.status_code == 200, r.text
    codes = r.json()["recovery_codes"]
    assert len(codes) == 10

    # Password next time: the second step offers the passkey.
    out = first_factor(client, "t1@a.example.com")
    assert out["mfa"] == "verify" and out["passkey"] is True
    r = client.post(f"{API}/auth/mfa/passkey/start", json={"challenge": out["challenge"]})
    opts = r.json()
    assert [c["id"] for c in opts["options"]["allowCredentials"]] == [b64u(key.cred_id)]
    r = client.post(f"{API}/auth/mfa/passkey/finish", json={
        "challenge": out["challenge"], "ceremony": opts["ceremony"],
        "credential": key.get(opts["options"])})
    assert r.status_code == 200, r.text
    # Or no password at all.
    assert passkey_sign_in(client, key).status_code == 200
    # Their only second factor cannot be removed while the school requires one.
    h = {"X-CSRF-Token": passkey_sign_in(client, key).json()["csrf_token"]}
    pid = client.get(f"{API}/me/passkeys").json()["passkeys"][0]["id"]
    assert client.delete(f"{API}/me/passkeys/{pid}", headers=h).status_code == 422


@pytest.mark.usefixtures("enforced")
def test_adding_a_passkey_needs_the_current_code(client: TestClient, world: World) -> None:
    out = first_factor(client, "t1@a.example.com")
    secret, _, h = enrol(client, str(out["challenge"]))
    assert add_passkey(client, h, SoftKey()) == 401
    assert add_passkey(client, h, SoftKey(), code="000000") == 401
    code = mfa.code_for(secret, mfa.step_at(datetime.now(UTC).timestamp()) + 1)
    assert add_passkey(client, h, SoftKey(), code=code) == 200


@pytest.mark.usefixtures("enforced")
def test_a_school_can_switch_passkeys_off(client: TestClient, world: World) -> None:
    out = first_factor(client, "t1@a.example.com")
    r = client.post(f"{API}/auth/mfa/enrol/passkey/start", json={"challenge": out["challenge"]})
    opts = r.json()
    key = SoftKey()
    assert client.post(f"{API}/auth/mfa/enrol/passkey/finish", json={
        "challenge": out["challenge"], "ceremony": opts["ceremony"],
        "credential": key.create(opts["options"])}).status_code == 200
    h = admin_with_mfa(client, "admin.a@a.example.com")
    _set(client, h, "school", world.a, "identity.staff_passkeys", False)
    assert passkey_sign_in(client, key).status_code == 401


@pytest.mark.usefixtures("enforced")
def test_a_school_admin_reset_also_removes_passkeys(client: TestClient, world: World,
                                                    session: Session) -> None:
    out = first_factor(client, "t1@a.example.com")
    opts = client.post(f"{API}/auth/mfa/enrol/passkey/start",
                       json={"challenge": out["challenge"]}).json()
    assert client.post(f"{API}/auth/mfa/enrol/passkey/finish", json={
        "challenge": out["challenge"], "ceremony": opts["ceremony"],
        "credential": SoftKey().create(opts["options"])}).status_code == 200
    h = admin_with_mfa(client, "admin.a@a.example.com")
    assert client.post(f"{API}/schools/orgs/{world.a}/staff-mfa-reset", headers=h,
                       json={"email": "t1@a.example.com"}).status_code == 204
    assert session.scalar(select(Passkey)) is None
    assert first_factor(client, "t1@a.example.com")["mfa"] == "enrol"


# ---- national digital ID -------------------------------------------------------------------

def _id_token(claims: dict[str, object]) -> str:
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"x.{body}.y"


def test_national_id_token_checks() -> None:
    at = datetime.now(UTC)
    good = {"iss": "https://nas.example.qa", "aud": ["rasikh"], "sub": "28463400000",
            "nonce": "n", "exp": int((at + timedelta(minutes=5)).timestamp())}
    ident = national_id.read_id_token(_id_token(good), "https://nas.example.qa", "rasikh", "n",
                                      at)
    assert (ident.provider, ident.subject, ident.email) == ("national_id", "28463400000", "")
    for bad in ({"iss": "https://other.example"}, {"aud": "someone-else"}, {"nonce": "x"},
                {"sub": ""}, {"exp": int((at - timedelta(seconds=1)).timestamp())}):
        with pytest.raises(SsoError):
            national_id.read_id_token(_id_token(good | bad), "https://nas.example.qa",
                                      "rasikh", "n", at)


class FakeNationalId:
    provider = "national_id"

    def __init__(self) -> None:
        self.subject = "28463400000"

    def auth_url(self, state: str, nonce: str, verifier: str, redirect_uri: str) -> str:
        self.state = state
        return f"https://nas.example.qa/authorize?state={state}"

    def finish(self, code: str, verifier: str, nonce: str, redirect_uri: str) -> SsoIdentity:
        return SsoIdentity("national_id", "https://nas.example.qa", self.subject, "")


@pytest.fixture
def nas(world: World) -> Iterator[FakeNationalId]:
    fake = FakeNationalId()
    app.dependency_overrides[get_settings] = lambda: Settings(
        staff_mfa_enforced=False, national_id_hmac_key=HMAC_KEY)
    with national_id.CLIENT.override(fake):
        yield fake
    app.dependency_overrides.pop(get_settings, None)


def test_national_id_is_off_until_the_school_allows_it_and_keeps_only_a_hash(
        client: TestClient, world: World, nas: FakeNationalId, session: Session) -> None:
    assert client.get(f"{API}/auth/sso").json()["national_id"] is True
    h = plain_login(client, "t1@a.example.com")
    assert client.post(f"{API}/me/national-id/start", headers=h).status_code == 403

    # Not linked: sign-in refused (never matched by name or email).
    client.cookies.clear()
    client.post(f"{API}/auth/national-id/start")
    r = client.post(f"{API}/auth/national-id/finish", json={"state": nas.state, "code": "c"})
    assert r.status_code == 403 and r.json()["detail"]["error"] == "not_linked"

    ha = plain_login(client, "admin.a@a.example.com")
    _set(client, ha, "school", world.a, "identity.national_id_sign_in", True)
    h = plain_login(client, "t1@a.example.com")
    assert client.post(f"{API}/me/national-id/start", headers=h).status_code == 200
    r = client.post(f"{API}/auth/national-id/finish", json={"state": nas.state, "code": "c"})
    assert r.json() == {"linked": True}
    link = session.scalar(select(SsoLink).where(SsoLink.provider == "national_id"))
    assert link is not None and nas.subject not in link.subject and len(link.subject) == 64

    client.cookies.clear()
    client.post(f"{API}/auth/national-id/start")
    r = client.post(f"{API}/auth/national-id/finish", json={"state": nas.state, "code": "c"})
    assert r.status_code == 200 and "csrf_token" in r.json(), r.text

    # Someone else's national ID does not reach this account.
    nas.subject = "28463411111"
    client.cookies.clear()
    client.post(f"{API}/auth/national-id/start")
    assert client.post(f"{API}/auth/national-id/finish", json={
        "state": nas.state, "code": "c"}).status_code == 403


def test_national_id_button_hidden_when_not_set_up(client: TestClient) -> None:
    assert client.get(f"{API}/auth/sso").json()["national_id"] is False
    assert client.post(f"{API}/auth/national-id/start").status_code == 404
    with pytest.raises(national_id.NationalIdKeyError):
        national_id.subject_key(Settings(national_id_hmac_key="c2hvcnQ="))
