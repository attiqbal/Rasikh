"""B4: staff MFA and school-account sign-in (Microsoft Entra, Google Workspace).

What these tests pin down: a first factor alone never gives a staff session when a second factor
is due; codes are not replayable; only tenants a school connected are accepted, and only for that
school's staff; one school cannot reach another's connections or staff (invariant 7)."""

import base64
import json
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.main import app
from app.modules.identity import mfa, security
from app.modules.identity.models import AuthSession, User
from app.modules.identity.sso import SsoError, SsoIdentity, read_microsoft_id_token
from app.modules.identity.sso_api import get_sso_clients
from app.modules.identity.sso_models import MfaFactor
from app.modules.schools import service as schools_service

API = "/api/v1"
S = f"{API}/schools"
PASSWORD = "correct horse battery staple"  # noqa: S105 - test password
TENANT = "11111111-2222-3333-4444-555555555555"
OTHER_TENANT = "99999999-2222-3333-4444-555555555555"


# ---- pure: TOTP, recovery codes, encryption, Microsoft ID tokens ------------------------------

def test_totp_matches_rfc_6238_and_refuses_replay() -> None:
    secret = b"12345678901234567890"
    assert mfa.code_for(secret, mfa.step_at(59)) == "287082"  # RFC 6238 vector, 6 digits
    assert mfa.code_for(secret, mfa.step_at(1111111109)) == "081804"
    step = mfa.matching_step(secret, "287082", 59, None)
    assert step == 1
    assert mfa.matching_step(secret, "287082", 59, last_step=1) is None  # used once only
    assert mfa.matching_step(secret, "287082", 59 + 30, None) == 1  # one step of drift
    assert mfa.matching_step(secret, "287082", 59 + 90, None) is None
    assert mfa.matching_step(secret, "28708", 59, None) is None


def test_secrets_are_encrypted_bound_to_the_user_and_need_a_real_key_outside_dev() -> None:
    key_id, key = mfa.load_key("", "development")
    assert key_id == mfa.DEV_KEY_ID
    blob = mfa.encrypt(key, b"s" * 20, "user-a")
    assert b"s" * 20 not in blob
    assert mfa.decrypt(key, blob, "user-a") == b"s" * 20
    with pytest.raises(Exception):  # noqa: B017 - InvalidTag: copied to another user
        mfa.decrypt(key, blob, "user-b")
    with pytest.raises(mfa.MfaKeyError):
        mfa.load_key("", "production")
    real = "k1:" + base64.b64encode(b"k" * 32).decode()
    assert mfa.load_key(real, "production") == ("k1", b"k" * 32)
    with pytest.raises(mfa.MfaKeyError):
        mfa.load_key("k1:" + base64.b64encode(b"short").decode(), "production")


def test_recovery_codes_are_random_and_hashed_ignoring_format() -> None:
    codes = mfa.new_recovery_codes()
    assert len(set(codes)) == mfa.RECOVERY_CODE_COUNT
    assert mfa.recovery_hash(codes[0]) == mfa.recovery_hash(codes[0].upper().replace("-", " "))


def _token(claims: dict[str, object]) -> str:
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"x.{body}.y"


def test_microsoft_id_token_checks() -> None:
    at = datetime.now(UTC)
    good = {"iss": f"https://login.microsoftonline.com/{TENANT}/v2.0", "aud": "app",
            "tid": TENANT, "oid": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", "nonce": "n",
            "exp": int((at + timedelta(minutes=5)).timestamp()),
            "preferred_username": "T@School.QA"}
    ident = read_microsoft_id_token(_token(good), "app", "n", at)
    assert (ident.tenant, ident.email) == (TENANT, "t@school.qa")
    for bad in ({"nonce": "other"}, {"aud": "other-app"},
                {"iss": f"https://login.microsoftonline.com/{OTHER_TENANT}/v2.0"},
                {"exp": int((at - timedelta(minutes=1)).timestamp())},
                {"tid": "9188040d-6c67-4c5b-b112-36a304b66dad",  # personal accounts
                 "iss": "https://login.microsoftonline.com/"
                        "9188040d-6c67-4c5b-b112-36a304b66dad/v2.0"}):
        with pytest.raises(SsoError):
            read_microsoft_id_token(_token(good | bad), "app", "n", at)


# ---- API world -----------------------------------------------------------------------------

def _user(session: Session, email: str, role: str = "guardian") -> User:
    u = User(email=email, password_hash=security.hash_password(PASSWORD), role=role,
             account_type="parent", status="active", email_verified_at=schools_service._now())
    session.add(u)
    session.flush()
    return u


def idem(h: dict[str, str]) -> dict[str, str]:
    return {**h, "Idempotency-Key": uuid.uuid4().hex}


def staff_settings() -> Settings:
    return Settings(staff_mfa_enforced=True)


@pytest.fixture
def enforced(world: "World") -> Iterator[None]:
    """Switched on once the world is built (building it signs admins in with a password)."""
    app.dependency_overrides[get_settings] = staff_settings
    yield
    app.dependency_overrides.pop(get_settings, None)


def plain_login(client: TestClient, email: str) -> dict[str, str]:
    """For setting the world up: Rasikh staff and admins before enforcement is switched on."""
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200 and "csrf_token" in r.json(), r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


@dataclass
class World:
    nation: str
    a: str
    b: str


@pytest.fixture
def world(client: TestClient, session: Session) -> World:
    return build_world(client, session)


def build_world(client: TestClient, session: Session) -> World:
    """Two schools (A, B), their admins, a teacher of A, a teacher of both, and a parent."""
    _user(session, "staff@rasikh.example.com", "admin")
    for email in ("admin.a@a.example.com", "admin.b@b.example.com", "t1@a.example.com",
                  "both@a.example.com", "parent@home.example.com"):
        _user(session, email)
    h = plain_login(client, "staff@rasikh.example.com")
    nation = client.post(f"{S}/admin/authorities", headers=idem(h), json={
        "level": "nation", "kind": "nation", "name": "Qatar"}).json()["id"]
    a, b = (client.post(f"{S}/admin/organisations", headers=idem(h), json={
        "name": n, "nation_id": nation, "curriculum_type": "british",
        "controller_name": f"{n} LLC"}).json()["id"] for n in ("School A", "School B"))
    for org, email in ((a, "admin.a@a.example.com"), (b, "admin.b@b.example.com")):
        assert client.put(f"{S}/orgs/{org}/staff", headers=h,
                          json={"email": email, "role": "school_admin"}).status_code == 200
    h = plain_login(client, "admin.a@a.example.com")
    for email in ("t1@a.example.com", "both@a.example.com"):
        assert client.put(f"{S}/orgs/{a}/staff", headers=h,
                          json={"email": email, "role": "teacher"}).status_code == 200
    h = plain_login(client, "admin.b@b.example.com")
    assert client.put(f"{S}/orgs/{b}/staff", headers=h,
                      json={"email": "both@a.example.com", "role": "teacher"}).status_code == 200
    client.cookies.clear()
    return World(nation, a, b)


def first_factor(client: TestClient, email: str) -> dict[str, object]:
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return dict(r.json())


def enrol(client: TestClient, challenge: str) -> tuple[bytes, list[str], dict[str, str]]:
    r = client.post(f"{API}/auth/mfa/enrol/start", json={"challenge": challenge})
    assert r.status_code == 200, r.text
    secret = base64.b32decode(r.json()["secret"] + "=" * (-len(r.json()["secret"]) % 8))
    assert r.json()["otpauth_uri"].startswith("otpauth://totp/Rasikh:")
    code = mfa.code_for(secret, mfa.step_at(datetime.now(UTC).timestamp()))
    r = client.post(f"{API}/auth/mfa/enrol/confirm", json={"challenge": challenge, "code": code})
    assert r.status_code == 200, r.text
    return secret, r.json()["recovery_codes"], {"X-CSRF-Token": r.json()["csrf_token"]}


_SPARE: dict[str, list[str]] = {}


def admin_with_mfa(client: TestClient, email: str) -> dict[str, str]:
    """Sign a school admin in: set up an authenticator the first time, then use a recovery code
    (a TOTP code cannot be used twice in the same 30 seconds)."""
    out = first_factor(client, email)
    if out["mfa"] == "enrol":
        _, codes, h = enrol(client, str(out["challenge"]))
        _SPARE[email] = codes
        return h
    r = client.post(f"{API}/auth/mfa/verify", json={"challenge": out["challenge"],
                                                    "code": _SPARE[email].pop()})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


# ---- MFA -----------------------------------------------------------------------------------

@pytest.mark.usefixtures("enforced")
def test_teacher_must_set_up_an_authenticator_before_any_session(
        client: TestClient, world: World, session: Session) -> None:
    out = first_factor(client, "t1@a.example.com")
    assert out["mfa"] == "enrol" and "csrf_token" not in out
    assert client.cookies.get("examutor_session") is None
    assert client.get(f"{API}/me").status_code == 401
    secret, codes, h = enrol(client, str(out["challenge"]))
    assert len(codes) == 10
    assert client.get(f"{API}/me").status_code == 200
    row = session.scalar(select(MfaFactor).where(MfaFactor.confirmed_at.is_not(None)))
    assert row is not None and secret not in row.secret_encrypted
    # The same enrolment ticket cannot be used again.
    assert client.post(f"{API}/auth/mfa/enrol/start",
                       json={"challenge": out["challenge"]}).status_code == 400

    # Next sign-in: a code is asked for. Wrong code, then right code, then no replay.
    out = first_factor(client, "t1@a.example.com")
    assert out["mfa"] == "verify"
    assert client.post(f"{API}/auth/mfa/verify", json={
        "challenge": out["challenge"], "code": "000000"}).status_code == 401
    now_step = mfa.step_at(datetime.now(UTC).timestamp())
    fresh = next(mfa.code_for(secret, s) for s in (now_step + 1, now_step))  # newer than enrol
    r = client.post(f"{API}/auth/mfa/verify", json={"challenge": out["challenge"],
                                                    "code": fresh})
    assert r.status_code == 200, r.text
    out = first_factor(client, "t1@a.example.com")
    assert client.post(f"{API}/auth/mfa/verify", json={
        "challenge": out["challenge"], "code": fresh}).status_code == 401
    # A recovery code works once.
    assert client.post(f"{API}/auth/mfa/verify", json={
        "challenge": out["challenge"], "code": codes[0]}).status_code == 200
    out = first_factor(client, "t1@a.example.com")
    assert client.post(f"{API}/auth/mfa/verify", json={
        "challenge": out["challenge"], "code": codes[0]}).status_code == 401
    assert client.get(f"{API}/me/security").status_code == 401  # not signed in yet
    assert client.post(f"{API}/auth/mfa/verify", json={
        "challenge": out["challenge"], "code": codes[1]}).status_code == 200
    sec = client.get(f"{API}/me/security").json()
    assert sec["authenticator"] is True and sec["recovery_codes_left"] == 8
    assert sec["required"] is True


@pytest.mark.usefixtures("enforced")
def test_a_challenge_dies_after_five_wrong_codes(client: TestClient, world: World) -> None:
    out = first_factor(client, "t1@a.example.com")
    secret, _, _ = enrol(client, str(out["challenge"]))
    out = first_factor(client, "t1@a.example.com")
    for _ in range(5):
        client.post(f"{API}/auth/mfa/verify", json={"challenge": out["challenge"],
                                                    "code": "000000"})
    code = mfa.code_for(secret, mfa.step_at(datetime.now(UTC).timestamp()) + 1)
    assert client.post(f"{API}/auth/mfa/verify", json={
        "challenge": out["challenge"], "code": code}).status_code == 400


def _set(client: TestClient, h: dict[str, str], level: str, scope: str, key: str,
         value: object) -> None:
    r = client.put(f"{S}/settings/{level}/{scope}/{key}", headers=h,
                   json={"value": value, "locked": False, "reason": "test"})
    assert r.status_code == 200, r.text


@pytest.mark.usefixtures("enforced")
def test_school_setting_off_means_no_second_factor_but_parents_and_rasikh_staff_differ(
        client: TestClient, world: World) -> None:
    out = first_factor(client, "parent@home.example.com")
    assert "csrf_token" in out  # not staff anywhere: no second factor
    h = admin_with_mfa(client, "admin.a@a.example.com")
    _set(client, h, "school", world.a, "identity.staff_mfa_required", False)
    assert "csrf_token" in first_factor(client, "t1@a.example.com")
    # Staff of two schools: the strictest wins (B still requires it).
    assert first_factor(client, "both@a.example.com")["mfa"] == "enrol"
    # Rasikh staff see across schools: always a second factor.
    assert first_factor(client, "staff@rasikh.example.com")["mfa"] == "enrol"


def _session_hours(session: Session, email: str) -> float:
    """How long the newest sign-in of this person lasts, in hours."""
    from app.modules.identity.models import AuthSession
    user = session.scalar(select(User).where(User.email == email))
    assert user is not None
    row = session.scalars(select(AuthSession).where(AuthSession.user_id == user.id)
                          .order_by(AuthSession.created_at.desc())).first()
    assert row is not None
    return (row.expires_at - row.created_at).total_seconds() / 3600


def _cookie_seconds(client: TestClient, email: str) -> int:
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200 and "csrf_token" in r.json(), r.text
    cookie = next(c for c in r.headers.get_list("set-cookie")
                  if c.startswith("examutor_session="))
    return int(cookie.split("Max-Age=")[1].split(";")[0])


def test_staff_are_signed_out_after_a_working_day_and_parents_are_not(
        client: TestClient, world: World, session: Session) -> None:
    """Audit of 26 Dec 2026: a member of staff stayed signed in for 30 days, so a laptop left
    open or lost stayed inside pupils' records. Staff now get one working day unless the school
    chooses otherwise (identity.staff_session_hours); parents keep the usual length."""
    assert _cookie_seconds(client, "t1@a.example.com") <= 12 * 3600
    assert 11.9 < _session_hours(session, "t1@a.example.com") < 12.1
    assert _cookie_seconds(client, "admin.a@a.example.com") <= 12 * 3600
    assert _cookie_seconds(client, "staff@rasikh.example.com") <= 12 * 3600
    assert _cookie_seconds(client, "parent@home.example.com") > 29 * 86400
    assert _session_hours(session, "parent@home.example.com") > 29 * 24

    # A school may choose its own length, up to a week and never zero.
    h = plain_login(client, "admin.a@a.example.com")
    _set(client, h, "school", world.a, "identity.staff_session_hours", 72)
    for bad in (0, 169, 720):
        r = client.put(f"{S}/settings/school/{world.a}/identity.staff_session_hours", headers=h,
                       json={"value": bad, "locked": False, "reason": "test"})
        assert r.status_code in (400, 422), r.text
    assert 71.9 < _cookie_seconds(client, "t1@a.example.com") / 3600 <= 72
    # Staff of two schools: the shorter time wins (school B kept one day).
    assert _cookie_seconds(client, "both@a.example.com") <= 12 * 3600
    # People who see across schools never get longer than the default.
    assert _cookie_seconds(client, "staff@rasikh.example.com") <= 12 * 3600


@pytest.mark.usefixtures("enforced")
def test_school_can_turn_staff_passwords_off(client: TestClient, world: World) -> None:
    h = admin_with_mfa(client, "admin.a@a.example.com")
    _set(client, h, "school", world.a, "identity.staff_password_sign_in", False)
    client.cookies.clear()
    r = client.post(f"{API}/auth/login", json={"email": "t1@a.example.com",
                                               "password": PASSWORD})
    assert r.status_code == 403 and r.json()["detail"]["error"] == "use_school_account"
    # A wrong password still answers like any wrong password (nothing learnt about the school).
    r = client.post(f"{API}/auth/login", json={"email": "t1@a.example.com", "password": "nope"})
    assert r.status_code == 401


@pytest.mark.usefixtures("enforced")
def test_school_admin_resets_a_lost_authenticator_only_inside_their_school(
        client: TestClient, world: World, session: Session) -> None:
    out = first_factor(client, "t1@a.example.com")
    _, _, _ = enrol(client, str(out["challenge"]))
    teacher = session.scalar(select(User).where(User.email == "t1@a.example.com"))
    assert teacher is not None
    hb = admin_with_mfa(client, "admin.b@b.example.com")
    assert client.post(f"{S}/orgs/{world.b}/staff-mfa-reset", headers=hb,
                       json={"email": "t1@a.example.com"}).status_code == 404
    ha = admin_with_mfa(client, "admin.a@a.example.com")
    # A teacher who also works at School B: School A's admin alone cannot reset them.
    assert client.post(f"{S}/orgs/{world.a}/staff-mfa-reset", headers=ha,
                       json={"email": "both@a.example.com"}).status_code == 404
    assert client.post(f"{S}/orgs/{world.a}/staff-mfa-reset", headers=ha,
                       json={"email": "t1@a.example.com"}).status_code == 204
    live = session.scalars(select(AuthSession).where(AuthSession.user_id == teacher.id,
                                                     AuthSession.revoked_at.is_(None))).all()
    assert live == []
    assert first_factor(client, "t1@a.example.com")["mfa"] == "enrol"


# ---- school-account sign-in ----------------------------------------------------------------

class FakeSso:
    def __init__(self, provider: str) -> None:
        self.provider = provider
        self.next: SsoIdentity | None = None

    def auth_url(self, state: str, nonce: str, verifier: str, redirect_uri: str) -> str:
        return f"https://idp.example/authorize?state={state}"

    def finish(self, code: str, verifier: str, nonce: str, redirect_uri: str) -> SsoIdentity:
        if self.next is None:
            raise SsoError("no identity")
        return self.next


@pytest.fixture
def ms() -> Iterator[FakeSso]:
    fake = FakeSso("microsoft")
    app.dependency_overrides[get_sso_clients] = lambda: {"microsoft": fake}
    yield fake
    app.dependency_overrides.pop(get_sso_clients, None)


def sso(client: TestClient, ms: FakeSso, email: str, oid: str = "o1", tenant: str = TENANT,
        start: str = "auth/sso/microsoft/start", h: dict[str, str] | None = None
        ) -> tuple[int, dict[str, object]]:
    if h is None:
        client.cookies.clear()
    url = client.post(f"{API}/{start}", headers=h or {}).json()["url"]
    ms.next = SsoIdentity("microsoft", tenant, oid, email)
    r = client.post(f"{API}/auth/sso/microsoft/finish",
                    json={"state": url.split("state=")[1], "code": "c"})
    return r.status_code, r.json()


@pytest.mark.usefixtures("enforced")
def test_school_sso_only_for_connected_tenants_and_that_schools_staff(
        client: TestClient, world: World, ms: FakeSso) -> None:
    assert client.get(f"{API}/auth/sso").json() == {"microsoft": True, "google": False,
                                                     "national_id": False}
    code, body = sso(client, ms, "t1@a.example.com")
    assert code == 403 and body["detail"]["error"] == "not_linked"  # type: ignore[index]

    ha = admin_with_mfa(client, "admin.a@a.example.com")
    assert client.put(f"{S}/orgs/{world.a}/sso-connections", headers=ha,
                      json={"provider": "microsoft", "tenant": "not-a-guid"}).status_code == 422
    r = client.put(f"{S}/orgs/{world.a}/sso-connections", headers=ha,
                   json={"provider": "microsoft", "tenant": TENANT.upper()})
    assert r.status_code == 200 and r.json()["tenant"] == TENANT
    conn = r.json()["id"]
    hb = admin_with_mfa(client, "admin.b@b.example.com")
    assert client.get(f"{S}/orgs/{world.a}/sso-connections", headers=hb).status_code == 404

    # Only School A's staff, found by email the first time, then by tenant + object id.
    code, body = sso(client, ms, "t1@a.example.com")
    assert code == 200 and body["mfa"] == "enrol"  # SSO does not replace MFA by default
    code, body = sso(client, ms, "renamed@a.example.com")  # same oid: the link, not the email
    assert code == 200 and body["mfa"] == "enrol"
    code, _ = sso(client, ms, "t1@a.example.com", tenant=OTHER_TENANT)
    assert code == 403
    code, _ = sso(client, ms, "parent@home.example.com", oid="o2")
    assert code == 403
    code, _ = sso(client, ms, "staff@rasikh.example.com", oid="o3")
    assert code == 403  # Rasikh staff never sign in through a school's tenant
    # Works at A and B, only A connected: no first link by email.
    code, _ = sso(client, ms, "both@a.example.com", oid="o4")
    assert code == 403

    # The school attests its tenant enforces MFA: SSO alone signs in.
    ha = admin_with_mfa(client, "admin.a@a.example.com")
    _set(client, ha, "school", world.a, "identity.sso_counts_as_mfa", True)
    code, body = sso(client, ms, "t1@a.example.com")
    assert code == 200 and "csrf_token" in body
    # Disconnecting the tenant stops it at once, link or not.
    ha = admin_with_mfa(client, "admin.a@a.example.com")
    assert client.delete(f"{S}/orgs/{world.a}/sso-connections/{conn}",
                         headers=ha).status_code == 204
    code, _ = sso(client, ms, "t1@a.example.com")
    assert code == 403


def test_signed_in_staff_link_their_school_account_themselves(
        client: TestClient, world: World, ms: FakeSso) -> None:
    ha = plain_login(client, "admin.a@a.example.com")
    client.put(f"{S}/orgs/{world.a}/sso-connections", headers=ha,
               json={"provider": "microsoft", "tenant": TENANT})
    hboth = plain_login(client, "both@a.example.com")
    code, body = sso(client, ms, "whatever@a.example.com", oid="o4",
                     start="me/sso-links/microsoft/start", h=hboth)
    assert code == 200 and body == {"linked": True}
    links = client.get(f"{API}/me/security").json()["school_accounts"]
    assert [x["provider"] for x in links] == ["microsoft"]
    code, body = sso(client, ms, "whatever@a.example.com", oid="o4")
    assert code == 200 and "csrf_token" in body  # enforcement off here: straight in
    # Someone else cannot link the same school account.
    ht = plain_login(client, "t1@a.example.com")
    code, _ = sso(client, ms, "x@a.example.com", oid="o4", start="me/sso-links/microsoft/start",
                  h=ht)
    assert code == 403


def test_continue_with_google_cannot_skip_the_second_factor(
        world: World, session: Session) -> None:
    """The parents' Google button makes a session first; for staff, B4 takes it back and asks
    for the second factor instead."""
    from app.core.email import FakeEmailSender
    from app.modules.identity.service import IdentityService
    from app.modules.identity.sso_service import StaffSignIn

    settings = staff_settings()
    identity = IdentityService(session, FakeEmailSender(), settings)
    staff = StaffSignIn(session, identity, settings)
    teacher = session.scalar(select(User).where(User.email == "t1@a.example.com"))
    parent = session.scalar(select(User).where(User.email == "parent@home.example.com"))
    assert teacher is not None and parent is not None
    issued = identity.start_session(teacher)
    challenge = staff.gate(issued, "google")
    assert challenge is not None and challenge.purpose == "enrol"
    with pytest.raises(Exception):  # noqa: B017 - AuthError: the session was revoked
        identity.resolve_session(issued.token)
    assert staff.gate(identity.start_session(parent), "google") is None
