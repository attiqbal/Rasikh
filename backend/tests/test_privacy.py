"""Privacy promises kept by code: a full copy of a student's data for whoever decides about it
(invariant 7), closing and erasing an account, the retention schedule, the handover at 18, and
no personal data in the retention job's output or the server's email log (invariant 8)."""

import json
import logging
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.email import ConsoleEmailSender, EmailMessage, FakeEmailSender
from app.db import Base
from app.main import app
from app.modules.admin_audit import service as audit
from app.modules.admin_audit.models import AuditEvent
from app.modules.ai_gateway.models import TutorInteraction
from app.modules.billing.models import Order
from app.modules.identity.models import AuthSession, ConsentRecord, StudentProfile, User
from app.modules.identity.retention import AccountRetention
from app.modules.identity.service import IdentityService
from app.privacy import export, job
from tests.test_accounts import GOOD, link_token, sign_in, signup
from tests.test_family_access import KID, OTHER_PW, parent_with_child
from tests.test_payments import FakeStripe, buy, completed, send, stripe
from tests.test_practice import consented_student

__all__ = ["stripe"]  # the fixture
PARENT = "parent@example.com"
SETTINGS = Settings()


def run(session: Session, mail: FakeEmailSender, days: float = 0) -> dict[str, Any]:
    return job.run(session, mail, SETTINGS, datetime.now(UTC) + timedelta(days=days))


def user(session: Session, email: str) -> User:
    session.expire_all()
    return session.scalars(select(User).where(User.email == email)).one()


def tutor_row(session: Session, sid: str, days_left: int = 90) -> None:
    session.add(TutorInteraction(
        student_profile_id=sid, mode="hint", prompt_version="v", model="m", outcome="served",
        student_message="why is it B?", reply="Look at the slope.",
        expires_at=datetime.now(UTC) + timedelta(days=days_left)))
    session.flush()


# ------------------------------------------------------------------------------ the copy
def test_every_table_that_holds_a_student_is_part_of_the_export() -> None:
    reached = {export.STUDENTS}

    def walk(table: Any) -> None:
        for child, _, _ in export._children(table):
            if child.name not in reached and child.name not in (export.STUDENTS, export.USERS):
                reached.add(child.name)
                walk(child)

    walk(Base.metadata.tables[export.STUDENTS])
    holding = {t.name for t in Base.metadata.tables.values()
               if "student_profile_id" in t.c and t.name not in export.SKIP_TABLES}
    loose = {t.name for t in Base.metadata.tables.values()
             if "student_profile_id" in t.c and not t.c.student_profile_id.foreign_keys}
    assert holding - reached - loose == set()
    assert {"ai_gateway_interactions", "identity_consent_records"} <= loose  # added by column


def test_the_export_is_complete_private_and_only_for_who_decides(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail, PARENT)
    client.put(f"/api/v1/students/{sid}/consents/ai_tutor", json={"granted": True}, headers=csrf)
    tutor_row(session, sid)
    r = client.get(f"/api/v1/students/{sid}/export")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert r.headers["cache-control"] == "no-store"
    data = r.json()
    assert data["format"] == "examutor-data-export-v1"
    tables = data["tables"]
    assert tables["identity_student_profiles"][0]["nickname"] == "Sam"
    assert tables["ai_gateway_interactions"][0]["student_message"] == "why is it B?"
    assert [c["kind"] for c in tables["identity_consent_records"]] == [
        "guardian_consent", "ai_tutor"]
    assert tables["identity_enrolments"][0]["exam_code"] == "sat"
    assert "hash" not in json.dumps(tables) and "@" not in json.dumps(tables)

    whole = client.get("/api/v1/account/export").json()
    assert whole["account"]["identity_users"][0]["email"] == PARENT
    assert "password_hash" not in whole["account"]["identity_users"][0]
    assert len(whole["students"]) == 1
    assert {c["kind"] for c in whole["account"]["identity_consent_records"]} >= {
        "terms", "privacy"}

    client.post("/api/v1/auth/logout", headers=csrf)
    assert client.get(f"/api/v1/students/{sid}/export").status_code == 401
    consented_student(client, mail, "other@example.com")
    assert client.get(f"/api/v1/students/{sid}/export").status_code == 404
    assert client.get("/api/v1/account/export").json()["account"]["identity_users"][0][
        "email"] == "other@example.com"


def test_marks_and_keys_of_unfinished_work_are_not_in_the_export() -> None:
    data: dict[str, list[dict[str, Any]]] = {
        "assessment_exam_attempts": [{"id": "a1", "submitted_at": None},
                                     {"id": "a2", "submitted_at": "2026-11-01"}],
        "assessment_module_attempts": [
            {"id": "m1", "exam_attempt_id": "a1", "routing_inputs": {"raw": 9}},
            {"id": "m2", "exam_attempt_id": "a2", "routing_inputs": {"raw": 7}}],
        "assessment_responses": [
            {"module_attempt_id": "m1", "answer": "B", "is_correct": True},
            {"module_attempt_id": "m2", "answer": "C", "is_correct": False}],
        "learn_deck_quizzes": [{"finished_at": None, "questions": [{"key": "A"}]},
                               {"finished_at": "2026-11-01", "questions": [{"key": "B"}]}],
        "learn_trap_rounds": [{"guessed_at": None, "menus": {"A": ["T1"]}}],
    }
    export.hide_open_work(data)
    live, done = data["assessment_responses"]
    assert live == {"module_attempt_id": "m1", "answer": "B", "is_correct": None}
    assert done["is_correct"] is False
    assert [m["routing_inputs"] for m in data["assessment_module_attempts"]] == [None, {"raw": 7}]
    assert [q["questions"] for q in data["learn_deck_quizzes"]] == [None, [{"key": "B"}]]
    assert data["learn_trap_rounds"][0]["menus"] is None


# ------------------------------------------------------------------- closing and erasing
def test_closing_needs_the_password_locks_the_family_and_is_erased_after_14_days(
    client: TestClient, mail: FakeEmailSender, stripe: FakeStripe, session: Session
) -> None:
    csrf, child = parent_with_child(client, mail)
    sid = str(child["id"])
    invite = link_token(mail)
    with TestClient(app) as kid:
        assert kid.post("/api/v1/invites/accept", json={
            "token": invite, "password": OTHER_PW, "accepted_terms": True}).status_code == 200
        kcsrf = sign_in(kid, KID, OTHER_PW)
        r = kid.post("/api/v1/account/close", json={"password": OTHER_PW, "confirm": "CLOSE"},
                     headers=kcsrf)
        assert r.status_code == 409 and "parent" in r.json()["detail"]

        order = buy(client, sid, csrf, "prep").json()
        send(client, completed("cs_test_1", order["order_id"], 9900))
        tutor_row(session, sid)

        bad = client.post("/api/v1/account/close", json={"password": "wrong", "confirm": "CLOSE"},
                          headers=csrf)
        assert bad.status_code == 403
        assert client.post("/api/v1/account/close", json={"password": GOOD, "confirm": "yes"},
                           headers=csrf).status_code == 422
        r = client.post("/api/v1/account/close", json={"password": GOOD, "confirm": "CLOSE"},
                        headers=csrf)
        assert r.status_code == 200 and r.json()["status"] == "closed"
        assert mail.sent[-1].to == "g@example.com"
        assert mail.sent[-1].subject == "Your Examutor account is closed"
        # Everyone is signed out and nobody can sign in again.
        assert client.get("/api/v1/me").status_code == 401
        assert kid.get("/api/v1/me").status_code == 401
    assert client.post("/api/v1/auth/login",
                       json={"email": "g@example.com", "password": GOOD}).status_code == 401

    assert run(session, mail, days=13)["closed_accounts_erased"] == 0
    assert session.get(StudentProfile, sid) is not None
    out = run(session, mail, days=14.1)
    assert out["closed_accounts_erased"] == 1 and out["failed"] == []
    session.expire_all()
    assert session.get(StudentProfile, sid) is None
    assert session.scalar(select(func.count()).select_from(TutorInteraction)) == 0
    assert mail.sent[-1].subject == "Your Examutor data has been deleted"
    emails = set(session.scalars(select(User.email)))
    assert all(e.endswith("@deleted.invalid") for e in emails) and len(emails) == 2
    assert all(u.password_hash is None and u.purged_at for u in session.scalars(select(User)))
    assert session.scalar(select(func.count()).select_from(AuthSession)) == 0
    # Kept on purpose: the consent history and the payment record (ids only, no email).
    assert session.scalar(select(func.count()).select_from(ConsentRecord)) >= 3
    kept = session.scalars(select(Order)).one()
    assert kept.status == "paid" and kept.student_profile_id is None
    # The job's own record names ids only, and a second run finds nothing left to do.
    event = session.scalars(select(AuditEvent).where(AuditEvent.action == "account_purged")).one()
    assert event.detail == {"students": [sid], "child_logins": 1} and "@" not in str(event.detail)
    again = run(session, mail, days=15)
    assert again["closed_accounts_erased"] == 0
    # The address is free again: the same person can sign up afresh.
    signup(client, mail, "g@example.com")


def test_a_closed_account_can_be_reopened_until_it_is_erased(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail, PARENT)
    client.post("/api/v1/account/close", json={"password": GOOD, "confirm": "CLOSE"},
                headers=csrf)
    accounts = AccountRetention(IdentityService(session, mail, SETTINGS))
    accounts.reopen(user(session, PARENT))
    csrf = sign_in(client, PARENT)
    assert client.get(f"/api/v1/students/{sid}/export").status_code == 200
    assert run(session, mail, days=20)["closed_accounts_erased"] == 0
    with pytest.raises(ValueError, match="reopened"):
        accounts.reopen(user(session, PARENT))


def test_unconfirmed_sign_ups_and_students_go_after_seven_days(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    client.post("/api/v1/auth/register", json={
        "email": "never@example.com", "password": GOOD, "accepted_terms": True,
        "is_adult": True})
    confirmed, csrf = consented_student(client, mail, PARENT)
    r = client.post("/api/v1/students", json={"nickname": "Noor", "age_band": "13-15"},
                    headers={"Idempotency-Key": "student-noor", **csrf})
    waiting = r.json()["id"]

    early = run(session, mail, days=6)
    assert (early["unverified_signups_deleted"], early["unconfirmed_students_deleted"]) == (0, 0)
    late = run(session, mail, days=7.1)
    assert (late["unverified_signups_deleted"], late["unconfirmed_students_deleted"]) == (1, 1)
    session.expire_all()
    assert session.get(StudentProfile, waiting) is None
    assert session.get(StudentProfile, confirmed) is not None
    assert session.scalar(select(func.count()).select_from(User).where(
        User.email == "never@example.com")) == 0
    assert user(session, PARENT).status == "active"


def test_unused_accounts_are_warned_then_closed_and_signing_in_keeps_them(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    consented_student(client, mail, PARENT)
    consented_student(client, mail, "busy@example.com")
    assert run(session, mail, days=699)["inactive_warned_closed"] == [0, 0]
    # 701 days on: both get the warning, once.
    assert run(session, mail, days=701)["inactive_warned_closed"] == [2, 0]
    assert run(session, mail, days=702)["inactive_warned_closed"] == [0, 0]
    warning = [m for m in mail.sent if "closes soon" in m.subject]
    assert {m.to for m in warning} == {PARENT, "busy@example.com"}
    # One of them signs in: the warning is cancelled and the clock starts again.
    sign_in(client, "busy@example.com")
    assert user(session, "busy@example.com").inactivity_warned_at is None
    session.execute(update(User).where(User.email == "busy@example.com").values(
        last_active_at=datetime.now(UTC) + timedelta(days=701)))
    session.execute(update(User).where(User.email == PARENT).values(
        inactivity_warned_at=datetime.now(UTC) + timedelta(days=701)))
    assert run(session, mail, days=720)["inactive_warned_closed"] == [0, 0]  # not yet 24 months
    out = run(session, mail, days=731)
    assert out["inactive_warned_closed"] == [0, 1]
    assert user(session, PARENT).status == "closed"
    assert user(session, "busy@example.com").status == "active"
    assert mail.sent[-1].to == PARENT and "not been used for 24 months" in mail.sent[-1].text


# ------------------------------------------------------------------------------ turning 18
def turns_18(session: Session, sid: object, on: date) -> None:
    session.execute(update(StudentProfile).where(StudentProfile.id == sid).values(
        turns_18_on=on, turning_18_notified_at=None))


def kid_session(mail: FakeEmailSender, invite: str) -> tuple[TestClient, dict[str, str]]:
    kid = TestClient(app)
    kid.post("/api/v1/invites/accept",
             json={"token": invite, "password": OTHER_PW, "accepted_terms": True})
    return kid, sign_in(kid, KID, OTHER_PW)


def test_at_18_both_are_told_and_the_student_takes_over(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    csrf, child = parent_with_child(client, mail)
    sid = child["id"]
    kid, kcsrf = kid_session(mail, link_token(mail))
    today = datetime.now(UTC).date()
    this_month = today.replace(day=1)
    turns_18(session, sid, (this_month + timedelta(days=45)).replace(day=1))
    before = len(mail.sent)
    out = run(session, mail, days=((this_month + timedelta(days=45)).replace(day=1)
                                   - today).days - 20)
    assert out["turning_18_notices_handovers"] == [1, 0]
    assert {m.to for m in mail.sent[before:]} == {"g@example.com", KID}
    assert run(session, mail)["turning_18_notices_handovers"] == [0, 0]  # told once

    # Still under 18: the student cannot manage their own data yet.
    assert kid.get(f"/api/v1/students/{sid}/export").status_code == 404
    out = run(session, mail, days=100)  # the month they turned 18 has passed
    assert out["turning_18_notices_handovers"] == [0, 1]
    kcsrf, csrf = sign_in(kid, KID, OTHER_PW), sign_in(client)  # 100 days on, both sign in again
    me = kid.get("/api/v1/me").json()
    assert me["role"] == "guardian" and me["account_type"] == "learner"
    assert me["students"][0]["is_self"] is True and me["students"][0]["age_band"] == "18+"
    assert kid.get(f"/api/v1/students/{sid}/export").status_code == 200
    assert kid.put(f"/api/v1/students/{sid}/consents/research", json={"granted": True},
                   headers=kcsrf).status_code == 200
    # Guardian control has ended.
    assert client.get("/api/v1/me").json()["students"] == []
    assert client.get(f"/api/v1/students/{sid}/export").status_code == 404
    assert client.delete(f"/api/v1/students/{sid}", headers=csrf).status_code == 404
    kid.close()


def test_a_student_can_keep_the_guardian_linked_and_end_it_later(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    csrf, child = parent_with_child(client, mail)
    sid = child["id"]
    kid, kcsrf = kid_session(mail, link_token(mail))
    # Only the student decides this; the parent cannot tick it for them.
    assert client.put(f"/api/v1/students/{sid}/guardian-link", json={"keep": True},
                      headers=csrf).status_code == 404
    assert kid.delete(f"/api/v1/students/{sid}/guardian-link",
                      headers=kcsrf).status_code == 409  # not before 18
    for _ in range(2):
        r = kid.put(f"/api/v1/students/{sid}/guardian-link", json={"keep": True}, headers=kcsrf)
        assert r.json() == {"keep_guardian_linked": True}
    turns_18(session, sid, date(2020, 1, 1))
    assert run(session, mail)["turning_18_notices_handovers"] == [0, 1]
    # Both can now manage the data; the parent still sees the student.
    assert kid.get(f"/api/v1/students/{sid}/export").status_code == 200
    assert client.get(f"/api/v1/students/{sid}/export").status_code == 200
    assert kid.get("/api/v1/me").json()["students"][0]["controlled_by_me"] is True
    for _ in range(2):  # ending it twice is fine
        assert kid.delete(f"/api/v1/students/{sid}/guardian-link",
                          headers=kcsrf).status_code == 204
    assert client.get(f"/api/v1/students/{sid}/export").status_code == 404
    assert kid.get("/api/v1/me").json()["students"][0]["is_self"] is True
    kid.close()


# ---------------------------------------------------------------------- the rest of the job
def test_tutor_conversations_go_after_90_days_and_old_audit_events_after_24_months(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, _ = consented_student(client, mail, PARENT)
    tutor_row(session, sid, days_left=90)
    tutor_row(session, sid, days_left=-1)
    out = run(session, mail)
    # At 90 days a tutor record is de-identified (it loses the student), not deleted.
    assert out["tutor_conversations"] == {"deleted": 0, "deidentified": 1} and out["failed"] == []
    assert session.scalar(select(func.count()).select_from(TutorInteraction)) == 2
    assert session.scalar(select(func.count()).select_from(TutorInteraction).where(
        TutorInteraction.student_profile_id == str(sid))) == 1

    # History stays tamper-proof: a young audit event cannot be deleted or edited by anyone.
    for stmt in ("delete from admin_audit_events", "update admin_audit_events set action = 'x'",
                 "delete from identity_consent_records"):
        point = session.begin_nested()
        with pytest.raises(DBAPIError, match="append-only"):
            session.execute(text(stmt))
        point.rollback()
    # Even the retention code cannot remove a young event: the database checks the age itself.
    point = session.begin_nested()
    with pytest.raises(DBAPIError, match="append-only"):
        audit.purge_old(session, datetime.now(UTC) + timedelta(days=740))
    point.rollback()
    session.add(AuditEvent(action="old_event", target_type="user", target_id="x",
                           at=datetime.now(UTC) - timedelta(days=760)))
    session.flush()
    before = session.scalar(select(func.count()).select_from(AuditEvent))
    assert run(session, mail)["audit_events_deleted"] == 1
    assert session.scalar(select(func.count()).select_from(AuditEvent)) == before - 1


def test_deleted_data_is_deleted_again_after_a_restore(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail, PARENT)
    assert client.delete(f"/api/v1/students/{sid}", headers=csrf).status_code == 204
    ledger = job.deletions(session)
    assert [e["student"] for e in ledger] == [sid] and "@" not in json.dumps(ledger)
    # A restore brings the student back; replaying the ledger removes them again, once.
    session.execute(text(
        "insert into identity_student_profiles (id, guardian_user_id, nickname, age_band) "
        "select :id, id, 'Sam', '16-17' from identity_users where email = :email"),
        {"id": sid, "email": PARENT})
    assert job.redelete(session, mail, SETTINGS, ledger) == {
        "students_deleted_again": 1, "accounts_erased_again": 0}
    assert job.redelete(session, mail, SETTINGS, ledger) == {
        "students_deleted_again": 0, "accounts_erased_again": 0}
    session.expire_all()
    assert session.get(StudentProfile, sid) is None


def test_the_server_log_never_shows_who_an_email_was_for(
    caplog: pytest.LogCaptureFixture
) -> None:
    message = EmailMessage(to="someone@example.com", subject="Sam is turning 18", text="x")
    with caplog.at_level(logging.INFO, logger="examutor.email"):
        ConsoleEmailSender(show_details=False).send(message)
    assert "someone@example.com" not in caplog.text and "Sam" not in caplog.text


def test_the_job_only_reports_until_the_owner_switches_deleting_on() -> None:
    assert job.report_only(Settings(), []) is True
    assert job.report_only(Settings(retention_enabled=True), []) is False
    assert job.report_only(Settings(retention_enabled=True), ["--dry-run"]) is True
