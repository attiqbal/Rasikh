"""Fixes from the accounts audit (2026-12-03): consent page, resend links, account settings,
emails that were never sent, sign-in lock-out, password rules and the closing check."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.billing.models import Grant
from app.modules.identity.retention import AccountRetention
from app.modules.identity.security import PasswordPolicyError, check_password_policy
from app.modules.identity.service import IdentityService
from tests.test_accounts import GOOD, OTHER, link_token, sign_in, signup

KEY = {"Idempotency-Key": "audit-fixes-add-child"}


def add_child(client: TestClient, csrf: dict[str, str], **extra: object) -> dict[str, object]:
    body = {"nickname": "Sam", "age_band": "16-17", **extra}
    r = client.post("/api/v1/students", json=body, headers={**KEY, **csrf})
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


def kinds(mail: FakeEmailSender) -> list[str]:
    return [m.subject for m in mail.sent]


# ---- 5: no adult children -----------------------------------------------------------------
def test_a_parent_cannot_add_an_adult_child(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    r = client.post("/api/v1/students", json={"nickname": "Old", "age_band": "18+"},
                    headers={**KEY, **csrf})
    assert r.status_code == 422 and "13 to 17" in r.text


# ---- 1: the consent page names the student ------------------------------------------------
def test_consent_peek_names_the_student_and_does_not_use_the_link(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    add_child(client, csrf)
    token = link_token(mail)
    peek = client.post("/api/v1/students/consent/peek", json={"token": token})
    assert peek.status_code == 200
    assert peek.json()["student"] == "Sam" and peek.json()["age_band"] == "16-17"
    assert peek.json()["status"] == "waiting"
    assert client.post("/api/v1/students/consent/peek", json={"token": token}).status_code == 200
    assert client.post("/api/v1/students/consent/confirm", json={"token": token}).status_code == 200
    # A second click after consent was recorded says so instead of "expired".
    again = client.post("/api/v1/students/consent/peek", json={"token": token})
    assert again.status_code == 200 and again.json()["status"] == "already_confirmed"
    assert client.post("/api/v1/students/consent/peek",
                       json={"token": "not-a-real-token-at-all"}).status_code == 400


def test_confirming_consent_emails_the_parent_a_receipt(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    add_child(client, sign_in(client))
    client.post("/api/v1/students/consent/confirm", json={"token": link_token(mail)})
    assert any("Consent recorded for Sam" in s for s in kinds(mail))


# ---- 3: resend, remove, reminder ----------------------------------------------------------
def test_resend_consent_replaces_the_old_link(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    child = add_child(client, csrf)
    old = link_token(mail)
    r = client.post(f"/api/v1/students/{child['id']}/consent/resend", headers=csrf)
    assert r.status_code == 202
    new = link_token(mail)
    assert new != old
    assert client.post("/api/v1/students/consent/confirm", json={"token": old}).status_code == 400
    assert client.post("/api/v1/students/consent/confirm", json={"token": new}).status_code == 200
    again = client.post(f"/api/v1/students/{child['id']}/consent/resend", headers=csrf)
    assert again.status_code == 422  # already confirmed


def test_resend_consent_is_the_parents_only(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    child = add_child(client, csrf)
    client.post("/api/v1/auth/logout", headers=csrf)
    signup(client, mail, "other@example.com")
    other = sign_in(client, "other@example.com")
    r = client.post(f"/api/v1/students/{child['id']}/consent/resend", headers=other)
    assert r.status_code == 404


def test_a_reminder_goes_out_once_before_the_waiting_student_is_removed(
        client: TestClient, mail: FakeEmailSender, session: Session) -> None:
    signup(client, mail)
    add_child(client, sign_in(client))
    session.execute(text("update identity_student_profiles "
                         "set created_at = now() - interval '5 days 1 hour'"))
    session.flush()
    accounts = AccountRetention(IdentityService(session, mail, get_settings()))
    before = len(mail.sent)
    assert accounts.remind_unconfirmed_students(datetime.now(UTC)) == 1
    assert len(mail.sent) == before + 1 and "still waiting" in mail.sent[-1].subject
    assert accounts.remind_unconfirmed_students(datetime.now(UTC)) == 0  # only once
    new = link_token(mail)
    assert client.post("/api/v1/students/consent/confirm", json={"token": new}).status_code == 200


# ---- 8: resend the sign-up confirmation ---------------------------------------------------
def test_resend_sign_up_confirmation_and_register_again_sends_a_fresh_link(
        client: TestClient, mail: FakeEmailSender) -> None:
    body = {"email": "late@example.com", "password": GOOD, "accepted_terms": True,
            "is_adult": True}
    assert client.post("/api/v1/auth/register", json=body).status_code == 202
    first = link_token(mail)
    r = client.post("/api/v1/auth/verify-email/resend", json={"email": "late@example.com"})
    assert r.status_code == 202
    second = link_token(mail)
    assert second != first
    assert client.post("/api/v1/auth/verify-email", json={"token": first}).status_code == 400
    # Registering again (no click yet) sends yet another confirmation, not "you have an account".
    body["password"] = OTHER
    assert client.post("/api/v1/auth/register", json=body).status_code == 202
    third = link_token(mail)
    assert "Confirm" in mail.sent[-1].subject or "email" in mail.sent[-1].subject.lower()
    assert client.post("/api/v1/auth/verify-email", json={"token": third}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": "late@example.com",
                                                   "password": OTHER}).status_code == 200
    # An unknown email gets the same answer and no mail.
    sent = len(mail.sent)
    r = client.post("/api/v1/auth/verify-email/resend", json={"email": "nobody@example.com"})
    assert r.status_code == 202 and len(mail.sent) == sent


def test_register_for_a_closed_account_says_how_to_reopen(
        client: TestClient, mail: FakeEmailSender, session: Session) -> None:
    signup(client, mail, "closed@example.com")
    session.execute(text("update identity_users set status='closed', closed_at=now() "
                         "where email='closed@example.com'"))
    session.flush()
    client.post("/api/v1/auth/register", json={
        "email": "closed@example.com", "password": GOOD, "accepted_terms": True,
        "is_adult": True})
    assert "closed" in mail.sent[-1].subject.lower()


# ---- 6, 7: password and email settings ----------------------------------------------------
def test_change_password_signs_out_other_devices_and_sends_a_notice(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    other = TestClient(client.app)
    other_csrf = sign_in(other)  # a second device
    bad = client.post("/api/v1/me/password", headers=csrf,
                      json={"current_password": "wrong password here!", "new_password": OTHER})
    assert bad.status_code == 403
    weak = client.post("/api/v1/me/password", headers=csrf,
                       json={"current_password": GOOD, "new_password": "qwertyuiopasdfg"})
    assert weak.status_code == 422
    ok = client.post("/api/v1/me/password", headers=csrf,
                     json={"current_password": GOOD, "new_password": OTHER})
    assert ok.status_code == 200
    assert "password was changed" in mail.sent[-1].subject
    assert client.get("/api/v1/me").status_code == 200  # this device stays signed in
    assert other.get("/api/v1/me", headers=other_csrf).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "g@example.com",
                                                   "password": OTHER}).status_code == 200


def test_password_reset_sends_the_password_changed_email(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    client.post("/api/v1/auth/password-reset/request", json={"email": "g@example.com"})
    r = client.post("/api/v1/auth/password-reset/confirm",
                    json={"token": link_token(mail), "new_password": OTHER})
    assert r.status_code == 200
    assert "password was changed" in mail.sent[-1].subject
    assert "/reset-password" in mail.sent[-1].text


def test_change_email_needs_the_new_address_to_confirm(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    wrong = client.post("/api/v1/me/email", headers=csrf,
                        json={"new_email": "new@example.com", "password": "nope nope nope nope"})
    assert wrong.status_code == 403
    ok = client.post("/api/v1/me/email", headers=csrf,
                     json={"new_email": "new@example.com", "password": GOOD})
    assert ok.status_code == 202 and mail.sent[-1].to == "new@example.com"
    assert client.post("/api/v1/auth/login", json={"email": "new@example.com",
                                                   "password": GOOD}).status_code == 401
    r = client.post("/api/v1/auth/verify-email", json={"token": link_token(mail)})
    assert r.json()["status"] == "email_changed"
    assert mail.sent[-1].to == "g@example.com"  # the old address is told
    assert client.post("/api/v1/auth/login", json={"email": "new@example.com",
                                                   "password": GOOD}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": "g@example.com",
                                                   "password": GOOD}).status_code == 401


def test_change_email_to_a_taken_address_looks_the_same(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail, "a@example.com")
    signup(client, mail, "b@example.com")
    csrf = sign_in(client, "a@example.com")
    r = client.post("/api/v1/me/email", headers=csrf,
                    json={"new_email": "b@example.com", "password": GOOD})
    assert r.status_code == 202
    assert "already have an Examutor account" in mail.sent[-1].subject
    assert mail.sent[-1].to == "b@example.com"


def test_edit_a_child_profile(client: TestClient, mail: FakeEmailSender,
                              session: Session) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    child = add_child(client, csrf)
    url = f"/api/v1/students/{child['id']}"
    r = client.patch(url, headers=csrf, json={
        "nickname": "Sammy", "timing_profile": "time_and_half", "age_band": "13-15"})
    assert r.status_code == 200
    body = r.json()
    assert (body["nickname"], body["timing_profile"], body["age_band"]) == (
        "Sammy", "time_and_half", "13-15")
    assert client.patch(url, headers=csrf, json={"age_band": "18+"}).status_code == 422
    assert client.patch(url, headers=csrf, json={"nickname": "<b>"}).status_code == 422
    other = TestClient(client.app)
    signup(other, mail, "o@example.com")
    assert other.patch(url, headers=sign_in(other, "o@example.com"),
                       json={"nickname": "X"}).status_code == 404


# ---- 11: lock-out ------------------------------------------------------------------------
def test_ten_bad_guesses_from_one_place_do_not_lock_the_owner_out_elsewhere(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    attacker = TestClient(client.app, client=("6.6.6.6", 50000))
    owner = TestClient(client.app, client=("7.7.7.7", 50000))
    for _ in range(10):
        attacker.post("/api/v1/auth/login",
                      json={"email": "g@example.com", "password": "wrong wrong wrong"})
    blocked = attacker.post("/api/v1/auth/login",
                            json={"email": "g@example.com", "password": "wrong wrong wrong"})
    assert blocked.status_code == 429
    assert "minutes" in blocked.json()["detail"] and blocked.headers["Retry-After"]
    ok = owner.post("/api/v1/auth/login", json={"email": "g@example.com", "password": GOOD})
    assert ok.status_code == 200


# ---- 10: password rules -------------------------------------------------------------------
@pytest.mark.parametrize("password", ["qwertyuiopasdfg", "1234567890abcde", "asdfghjkl123456",
                                      "abcabcabcabcabcabc"])
def test_obvious_patterns_are_refused(password: str) -> None:
    with pytest.raises(PasswordPolicyError):
        check_password_policy(password)


def test_a_password_holding_the_whole_email_or_short_name_is_refused() -> None:
    with pytest.raises(PasswordPolicyError):
        check_password_policy("mia@example.com1234", "mia@example.com")
    with pytest.raises(PasswordPolicyError):
        check_password_policy("my name is miranda99", "miranda@example.com")
    check_password_policy("amiable people win prizes", "mia@example.com")


# ---- 12, 13: export summary and the closing check -----------------------------------------
def test_exports_start_with_a_readable_summary(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    child = add_child(client, csrf)
    s = client.get(f"/api/v1/students/{child['id']}/export").json()
    assert s["summary"]["who"]["nickname"] == "Sam"
    assert s["summary"]["counts"]["answers_given"] == 0
    assert "guardian_consent" in s["summary"]["consents_now"] or s["summary"]["consents_now"] == {}
    a = client.get("/api/v1/account/export").json()
    assert a["summary"]["students"][0]["who"]["nickname"] == "Sam"


def test_close_check_lists_paid_access_and_explains_staff(
        client: TestClient, mail: FakeEmailSender, session: Session) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    child = add_child(client, csrf)
    r = client.get("/api/v1/account/close-check", headers=csrf).json()
    assert r["can_close"] is True and r["active_packages"] == [] and r["has_paid"] is False
    now = datetime.now(UTC)
    session.execute(text("insert into billing_packages (id, kind, name, price_cents) "
                         "values ('t-pass', 'plan', 'Test pass', 9900) on conflict do nothing"))
    session.add(Grant(student_profile_id=child["id"], package_id="t-pass",
                      package_name="Test pass", features=[], source="payment", paid_cents=9900,
                      starts_at=now, ends_at=now + timedelta(days=60)))
    session.flush()
    r = client.get("/api/v1/account/close-check", headers=csrf).json()
    assert r["has_paid"] is True and r["active_packages"][0]["name"] == "Test pass"


# ---- 9, 18: the profile shows its exam dates ----------------------------------------------
def test_me_lists_exam_dates(client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    child = add_child(client, csrf)
    soon = (datetime.now(UTC) + timedelta(days=30)).date().isoformat()
    r = client.put(f"/api/v1/students/{child['id']}/enrolments/sat/date", headers=csrf,
                   json={"exam_date": soon})
    assert r.status_code == 200
    me = client.get("/api/v1/me").json()
    assert me["students"][0]["exam_dates"] == {"sat": soon}


def test_consent_screen_switches_are_off_unless_ticked(
        client: TestClient, mail: FakeEmailSender) -> None:
    signup(client, mail)
    csrf = sign_in(client)
    child = add_child(client, csrf)
    token = link_token(mail)
    assert client.post("/api/v1/students/consent/confirm",
                       json={"token": token, "research": True}).status_code == 200
    consents = client.get("/api/v1/me").json()["students"][0]["consents"]
    assert consents == {"guardian_consent": True, "ai_tutor": False, "research": True,
                        "marketing": False}
    assert child["consents"]["guardian_consent"] is False
