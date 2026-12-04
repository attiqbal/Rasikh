"""Accounts: password policy, email adapters, rate limits and the full HTTP flows."""

import json
import re

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.email import (
    ConsoleEmailSender,
    EmailDeliveryError,
    EmailMessage,
    FakeEmailSender,
    PostmarkEmailSender,
    ResendEmailSender,
    build_email_sender,
)
from app.core.ratelimit import MemoryRateLimiter
from app.main import app
from app.modules.identity.security import (
    PasswordPolicyError,
    check_password_policy,
    hash_password,
    verify_password,
)

GOOD = "correct horse battery staple"
ONCE = "create-student-once"  # an Idempotency-Key value, not a credential
TWICE = "create-student-twice"
OTHER = "a different long passphrase"


# ---- units --------------------------------------------------------------------------------
def test_password_policy_follows_nist_rules() -> None:
    with pytest.raises(PasswordPolicyError):
        check_password_policy("short1!")  # under 15
    with pytest.raises(PasswordPolicyError):
        check_password_policy("passwordpassword123")  # blocklisted
    with pytest.raises(PasswordPolicyError):
        check_password_policy("aaaaaaaaaaaaaaaaaaaa")  # repeated characters
    with pytest.raises(PasswordPolicyError):
        check_password_policy("mynameisalexander99", "alexander@example.com")
    check_password_policy(GOOD)  # spaces fine, no composition rules
    check_password_policy("пароль-очень-длинный-123")  # any Unicode


def test_hashing_is_argon2id_and_verifies() -> None:
    h = hash_password(GOOD)
    assert h.startswith("$argon2id$") and "m=47104,t=1,p=1" in h
    assert verify_password(h, GOOD) and not verify_password(h, OTHER)
    assert not verify_password(None, GOOD)


def test_console_sender_never_logs_the_body(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("INFO", logger="examutor.email")
    ConsoleEmailSender().send(EmailMessage("a@b.com", "Hi", "secret-link-token"))
    assert "secret-link-token" not in caplog.text and "a@b.com" in caplog.text


def test_postmark_sender_and_provider_selection() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["token"] = request.headers["X-Postmark-Server-Token"]
        seen["body"] = request.read()
        return httpx.Response(200, json={})

    sender = PostmarkEmailSender("tok", "Examutor <n@x.com>",
                                 httpx.Client(transport=httpx.MockTransport(handler)))
    sender.send(EmailMessage("a@b.com", "Hi", "text"))
    assert seen["token"] == "tok"  # noqa: S105
    assert b'"To":"a@b.com"' in seen["body"]  # type: ignore[operator]
    bad = PostmarkEmailSender("tok", "x", httpx.Client(
        transport=httpx.MockTransport(lambda r: httpx.Response(422))))
    with pytest.raises(EmailDeliveryError):
        bad.send(EmailMessage("a@b.com", "Hi", "text"))
    with pytest.raises(RuntimeError):
        build_email_sender(Settings(email_provider="postmark", postmark_server_token=""))
    assert isinstance(build_email_sender(Settings(email_provider="console")), ConsoleEmailSender)


def test_resend_sender_and_provider_selection() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["Authorization"]
        seen["body"] = json.loads(request.read())
        return httpx.Response(200, json={"id": "x"})

    sender = ResendEmailSender("re_key", "Examutor <n@x.com>",
                               httpx.Client(transport=httpx.MockTransport(handler)))
    sender.send(EmailMessage("a@b.com", "Hi", "text", html="<p>text</p>"))
    assert seen["url"] == "https://api.resend.com/emails"
    assert seen["auth"] == "Bearer re_key"
    assert seen["body"] == {"from": "Examutor <n@x.com>", "to": ["a@b.com"], "subject": "Hi",
                            "text": "text", "html": "<p>text</p>"}
    sender.send(EmailMessage("a@b.com", "Hi", "text", reply_to="support@examutor.com"))
    assert seen["body"]["reply_to"] == "support@examutor.com"  # type: ignore[index]
    bad = ResendEmailSender("re_key", "x", httpx.Client(
        transport=httpx.MockTransport(lambda r: httpx.Response(403))))
    with pytest.raises(EmailDeliveryError):
        bad.send(EmailMessage("a@b.com", "Hi", "text"))
    with pytest.raises(RuntimeError):
        build_email_sender(Settings(email_provider="resend", resend_api_key=""))
    built = build_email_sender(Settings(email_provider="resend", resend_api_key="re_key"))
    assert isinstance(built, ResendEmailSender)


def test_memory_rate_limiter_blocks_after_limit() -> None:
    rl = MemoryRateLimiter()
    assert [rl.allow("k", 3, 60) for _ in range(4)] == [True, True, True, False]
    assert rl.allow("other", 3, 60)


# ---- HTTP flows ---------------------------------------------------------------------------
def link_token(mail: FakeEmailSender, index: int = -1) -> str:
    match = re.search(r"token=([\w-]+)", mail.sent[index].text)
    assert match, mail.sent[index].text
    return match.group(1)


def signup(client: TestClient, mail: FakeEmailSender, email: str = "g@example.com",
           password: str = GOOD) -> None:
    r = client.post("/api/v1/auth/register", json={
        "email": email, "password": password, "accepted_terms": True, "is_adult": True})
    assert r.status_code == 202, r.text
    verify = client.post("/api/v1/auth/verify-email", json={"token": link_token(mail)})
    assert verify.status_code == 200


def sign_in(
    client: TestClient, email: str = "g@example.com", password: str = GOOD
) -> dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


def test_register_verify_login_me(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    me = client.get("/api/v1/me").json()
    assert me["email"] == "g@example.com" and me["role"] == "guardian" and me["students"] == []
    assert csrf["X-CSRF-Token"]


def test_registration_records_terms_and_privacy_consent(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    signup(client, mail)
    rows = session.execute(text(
        "select kind, document_version, granted, method from identity_consent_records order by kind"
    )).all()
    assert [(r.kind, r.granted, r.method) for r in rows] == [
        ("privacy", True, "in_app"), ("terms", True, "in_app")]


def test_register_requires_adult_and_terms_and_a_good_password(client: TestClient) -> None:
    base = {"email": "g@example.com", "password": GOOD, "accepted_terms": True, "is_adult": True}
    for bad in ({"is_adult": False}, {"accepted_terms": False}, {"password": "short"},
                {"email": "not-an-email"}):
        assert client.post("/api/v1/auth/register", json={**base, **bad}).status_code == 422


def test_registering_an_existing_email_looks_identical(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail)
    before = len(mail.sent)
    r = client.post("/api/v1/auth/register", json={
        "email": "G@Example.com", "password": OTHER, "accepted_terms": True, "is_adult": True})
    assert r.status_code == 202 and r.json() == {"status": "check_your_email"}
    assert len(mail.sent) == before + 1 and "already have" in mail.sent[-1].subject
    assert "token=" not in mail.sent[-1].text


def test_login_errors_do_not_reveal_which_part_was_wrong(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail)
    wrong = client.post("/api/v1/auth/login", json={"email": "g@example.com", "password": OTHER})
    unknown = client.post("/api/v1/auth/login", json={"email": "no@example.com", "password": GOOD})
    assert (wrong.status_code, wrong.json()) == (unknown.status_code, unknown.json()) == (
        401, {"detail": "Email or password is wrong."})


def test_unverified_email_cannot_sign_in(client: TestClient, mail: FakeEmailSender) -> None:
    client.post("/api/v1/auth/register", json={
        "email": "g@example.com", "password": GOOD, "accepted_terms": True, "is_adult": True})
    r = client.post("/api/v1/auth/login", json={"email": "g@example.com", "password": GOOD})
    assert r.status_code == 403


def test_verification_link_works_once(client: TestClient, mail: FakeEmailSender) -> None:
    client.post("/api/v1/auth/register", json={
        "email": "g@example.com", "password": GOOD, "accepted_terms": True, "is_adult": True})
    token = link_token(mail)
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 400


def test_session_cookie_flags(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    r = client.post("/api/v1/auth/login", json={"email": "g@example.com", "password": GOOD})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
    app.dependency_overrides[get_settings] = lambda: Settings(env="production")
    r = client.post("/api/v1/auth/login", json={"email": "g@example.com", "password": GOOD})
    assert "secure" in r.headers["set-cookie"].lower()


def test_state_changing_requests_need_the_csrf_token(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    body = {"nickname": "Sam", "age_band": "16-17"}
    key = {"Idempotency-Key": ONCE}
    assert client.post("/api/v1/students", json=body, headers=key).status_code == 403
    assert client.post("/api/v1/students", json=body,
                       headers={**key, "X-CSRF-Token": "wrong"}).status_code == 403
    assert client.post("/api/v1/students", json=body, headers={**key, **csrf}).status_code == 201


def test_requests_from_another_origin_are_refused(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    r = client.post("/api/v1/auth/logout", headers={**csrf, "Origin": "https://evil.example"})
    assert r.status_code == 403


def test_signed_out_requests_get_401(client: TestClient) -> None:
    assert client.get("/api/v1/me").status_code == 401


def test_logout_revokes_the_session(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    stolen = client.cookies.get("examutor_session")
    assert client.post("/api/v1/auth/logout", headers=csrf).status_code == 204
    client.cookies.set("examutor_session", stolen or "")
    assert client.get("/api/v1/me").status_code == 401


def test_password_reset_flow(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    sign_in(client)
    unknown = client.post("/api/v1/auth/password-reset/request", json={"email": "no@example.com"})
    n = len(mail.sent)
    assert unknown.status_code == 202 and len(mail.sent) == n  # no email, same answer
    client.post("/api/v1/auth/password-reset/request", json={"email": "g@example.com"})
    token = link_token(mail)
    weak = client.post("/api/v1/auth/password-reset/confirm",
                       json={"token": token, "new_password": "short"})
    assert weak.status_code == 422  # does not burn the token
    ok = client.post("/api/v1/auth/password-reset/confirm",
                     json={"token": token, "new_password": OTHER})
    assert ok.status_code == 200
    assert mail.sent[-1].subject == "Your Examutor password was changed"  # a security notice
    again = client.post("/api/v1/auth/password-reset/confirm",
                        json={"token": token, "new_password": GOOD})
    assert again.status_code == 400
    assert client.get("/api/v1/me").status_code == 401  # old sessions revoked
    sign_in(client, password=OTHER)


def test_login_is_rate_limited(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    codes = [client.post("/api/v1/auth/login",
                         json={"email": "g@example.com", "password": OTHER}).status_code
             for _ in range(12)]
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]


def test_login_lockout_is_per_email_and_address(client: TestClient, mail: FakeEmailSender) -> None:
    """An attacker hammering the owner's email from one address must not lock the owner out."""
    signup(client, mail)
    for _ in range(11):
        client.post("/api/v1/auth/login", json={"email": "g@example.com", "password": OTHER})
    owner = TestClient(app, client=("203.0.113.9", 5000))
    r = owner.post("/api/v1/auth/login", json={"email": "g@example.com", "password": OTHER})
    assert r.status_code == 401  # wrong password, but not rate limited


def make_student(client: TestClient, csrf: dict[str, str], key: str = ONCE,
                 nickname: str = "Sam") -> dict[str, object]:
    r = client.post("/api/v1/students", json={"nickname": nickname, "age_band": "16-17"},
                    headers={"Idempotency-Key": key, **csrf})
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


def test_student_creation_is_idempotent_and_asks_the_guardian_to_confirm(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    first = make_student(client, csrf)
    sent = len(mail.sent)
    again = make_student(client, csrf)
    assert again == first and len(mail.sent) == sent  # no second profile, no second email
    assert len(client.get("/api/v1/me").json()["students"]) == 1
    clash = client.post("/api/v1/students", json={"nickname": "Other", "age_band": "16-17"},
                        headers={"Idempotency-Key": ONCE, **csrf})
    assert clash.status_code == 409
    assert first["consents"]["guardian_consent"] is False  # type: ignore[index]


def test_guardian_consent_by_email_link(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    student = make_student(client, csrf)
    token = link_token(mail)
    assert str(student["id"]) in mail.sent[-1].text
    assert client.post("/api/v1/students/consent/confirm", json={"token": token}).status_code == 200
    assert client.post("/api/v1/students/consent/confirm", json={"token": token}).status_code == 400
    listed = client.get("/api/v1/me").json()["students"][0]
    assert listed["consents"] == {"guardian_consent": True, "ai_tutor": False,
                                  "research": False, "marketing": False}


def test_ai_tutor_consent_needs_guardian_consent_and_is_withdrawable(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    sid = make_student(client, csrf)["id"]
    url = f"/api/v1/students/{sid}/consents/ai_tutor"
    assert client.put(url, json={"granted": True}, headers=csrf).status_code == 422
    client.post("/api/v1/students/consent/confirm", json={"token": link_token(mail)})
    assert client.put(url, json={"granted": True}, headers=csrf).json()["consents"]["ai_tutor"]
    off = client.put(url, json={"granted": False}, headers=csrf).json()["consents"]["ai_tutor"]
    assert off is False
    assert client.put(f"/api/v1/students/{sid}/consents/nonsense", json={"granted": True},
                      headers=csrf).status_code == 422


def test_students_must_be_13_or_older_with_a_plain_nickname(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    for body in ({"nickname": "Sam", "age_band": "9-12"}, {"nickname": "", "age_band": "16-17"},
                 {"nickname": "<script>", "age_band": "16-17"}):
        r = client.post("/api/v1/students", json=body,
                        headers={"Idempotency-Key": TWICE, **csrf})
        assert r.status_code == 422, body


def test_one_guardian_cannot_see_or_touch_another_guardians_student(
    client: TestClient, mail: FakeEmailSender
) -> None:
    signup(client, mail, "a@example.com")
    sid = make_student(client, sign_in(client, "a@example.com"))["id"]
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    csrf_b = sign_in(client, "b@example.com")
    assert client.get("/api/v1/me").json()["students"] == []
    for method, url in (("GET", f"/api/v1/students/{sid}/export"),
                        ("DELETE", f"/api/v1/students/{sid}"),
                        ("PUT", f"/api/v1/students/{sid}/consents/marketing")):
        payload = {"granted": True} if method == "PUT" else None
        r = client.request(method, url, headers=csrf_b, json=payload)
        assert r.status_code == 404, (method, r.status_code)


def test_export_and_delete_keep_consent_history(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    sid = make_student(client, csrf)["id"]
    client.post("/api/v1/students/consent/confirm", json={"token": link_token(mail)})
    export = client.get(f"/api/v1/students/{sid}/export").json()
    assert export["profile"]["nickname"] == "Sam"
    assert [c["kind"] for c in export["consents"]] == ["guardian_consent"]
    assert "@" not in str(export)  # the guardian's address is not part of the student export
    assert client.delete(f"/api/v1/students/{sid}", headers=csrf).status_code == 204
    assert client.get("/api/v1/me").json()["students"] == []
    kept = session.scalar(text("select count(*) from identity_consent_records "
                               "where student_profile_id = :i"), {"i": sid})
    assert kept == 1
    actions = [r[0] for r in session.execute(text(
        "select action from admin_audit_events order by id"))]
    assert actions == ["student_created", "student_deleted"]


def test_deleting_a_student_also_erases_their_tutor_records(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    from datetime import UTC, datetime, timedelta
    from uuid import UUID

    from app.modules.ai_gateway.models import TutorInteraction

    signup(client, mail)
    csrf = sign_in(client)
    sid = make_student(client, csrf)["id"]
    session.add(TutorInteraction(
        student_profile_id=UUID(sid), mode="hint", prompt_version="t", model="stub",
        outcome="served", student_message="masked", reply="r",
        expires_at=datetime.now(UTC) + timedelta(days=30)))
    session.flush()
    assert client.delete(f"/api/v1/students/{sid}", headers=csrf).status_code == 204
    left = session.scalar(text("select count(*) from ai_gateway_interactions "
                               "where student_profile_id = :i"), {"i": sid})
    assert left == 0


def test_sign_in_cookie_survives_a_browser_restart(
    client: TestClient, mail: FakeEmailSender
) -> None:
    """The session cookie is persistent (Max-Age), not a browser-session cookie, so closing and
    reopening the browser keeps you signed in until the session's own expiry."""
    signup(client, mail)
    r = client.post("/api/v1/auth/login", json={"email": "g@example.com", "password": GOOD})
    header = r.headers["set-cookie"].lower()
    days = get_settings().session_ttl_days
    assert f"max-age={days * 86400}" in header
    assert "httponly" in header and "samesite=lax" in header and "path=/" in header
