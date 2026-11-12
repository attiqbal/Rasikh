"""Exam date, "how did it go?" feedback email and the learner's reported outcome."""

from datetime import timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.core.mail import ExamInfo, MailContext, catalog
from app.modules.identity import service as identity_service
from app.modules.identity.models import Enrolment
from app.modules.identity.service import IdentityService
from tests.test_account_types import register
from tests.test_accounts import GOOD, link_token, sign_in


def test_results_email_is_pure_optional_and_carries_no_token() -> None:
    link = "https://x.test/app/results?exam=cfa-l1"
    exam = ExamInfo("cfa-l1", "CFA Level I", "CFA L1", "CFA is a registered trademark of CFA "
                    "Institute, which is not affiliated with Examutor.")
    ctx = MailContext.from_settings(get_settings())
    msg = catalog.build(ctx, "exam_feedback", "a@x.test", nickname="Ali", exam=exam, link=link)
    subject, text = msg.subject, msg.text
    assert "CFA Level I" in subject
    assert "optional" in text and "prefer not to say" in text
    assert link in text
    assert "token" not in text.lower() and "score" not in text.lower().replace("scores", "")
    assert "not affiliated" in text


def test_outcome_values_are_fixed() -> None:
    assert identity_service.OUTCOMES == ("passed", "not_passed", "declined")


def _sid(client: TestClient, mail: FakeEmailSender) -> tuple[str, dict[str, str]]:
    register(client, mail, account_type="learner", nickname="Ali")
    csrf = sign_in(client, "me@example.com")
    sid = client.get("/api/v1/me").json()["students"][0]["id"]
    assert client.put(f"/api/v1/students/{sid}/enrolments", json={"exam": "sat"},
                      headers=csrf).status_code == 200
    return sid, csrf


def test_report_outcome_is_idempotent_validated_and_owned(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = _sid(client, mail)
    url = f"/api/v1/students/{sid}/enrolments/sat/outcome"
    for _ in range(2):
        r = client.put(url, json={"outcome": "passed"}, headers=csrf)
        assert r.status_code == 200 and r.json() == {"exam": "sat", "outcome": "passed"}
    assert client.put(url, json={"outcome": "not_passed"}, headers=csrf).json()["outcome"] == \
        "not_passed"
    assert client.put(url, json={"outcome": "great"}, headers=csrf).status_code == 422
    # an exam the student never enrolled in is a 404, as is a stranger's profile
    assert client.put(f"/api/v1/students/{sid}/enrolments/gmat/outcome",
                      json={"outcome": "passed"}, headers=csrf).status_code == 404
    client.post("/api/v1/auth/logout", headers=csrf)
    assert client.put(url, json={"outcome": "passed"}).status_code in (401, 403)


def test_a_stranger_cannot_report_or_set_dates(client: TestClient, mail: FakeEmailSender) -> None:
    sid, _ = _sid(client, mail)
    client.post("/api/v1/auth/register", json={
        "email": "other2@example.com", "password": GOOD, "accepted_terms": True, "is_adult": True})
    client.post("/api/v1/auth/verify-email", json={"token": link_token(mail)})
    csrf = sign_in(client, "other2@example.com")
    base = f"/api/v1/students/{sid}/enrolments/sat"
    assert client.put(f"{base}/outcome", json={"outcome": "passed"},
                      headers=csrf).status_code == 404
    assert client.put(f"{base}/date", json={"exam_date": "2030-01-01"},
                      headers=csrf).status_code == 404


def test_exam_date_rejects_the_past_and_can_be_cleared(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = _sid(client, mail)
    url = f"/api/v1/students/{sid}/enrolments/sat/date"
    assert client.put(url, json={"exam_date": "2020-01-01"}, headers=csrf).status_code == 422
    assert client.put(url, json={"exam_date": "2031-05-01"}, headers=csrf).json()["exam_date"] \
        == "2031-05-01"
    assert client.put(url, json={"exam_date": None}, headers=csrf).json()["exam_date"] is None


def _service(session: Session, mail: FakeEmailSender, enabled: bool) -> IdentityService:
    settings = get_settings().model_copy(update={"result_email_enabled": enabled,
                                                 "result_email_days_after_exam": 14})
    return IdentityService(session, mail, settings)


def test_result_emails_are_off_by_default_and_send_once(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    assert get_settings().result_email_enabled is False
    sid, csrf = _sid(client, mail)
    row = session.get(Enrolment, (UUID(sid), "sat"))
    assert row is not None
    row.exam_date = identity_service.now().date() - timedelta(days=15)
    session.flush()
    before = len(mail.sent)
    assert _service(session, mail, False).due_result_emails() == 0
    assert len(mail.sent) == before

    svc = _service(session, mail, True)
    assert svc.due_result_emails() == 1
    sent = mail.sent[-1]
    assert sent.to == "me@example.com" and "SAT" in sent.subject
    assert svc.due_result_emails() == 0  # once per enrolment (invariant 6)
    assert len(mail.sent) == before + 1


@pytest.mark.parametrize("days_ago,expected", [(13, 0), (14, 1)])
def test_result_email_waits_for_the_delay(
    client: TestClient, mail: FakeEmailSender, session: Session, days_ago: int, expected: int
) -> None:
    sid, _ = _sid(client, mail)
    row = session.get(Enrolment, (UUID(sid), "sat"))
    assert row is not None
    row.exam_date = identity_service.now().date() - timedelta(days=days_ago)
    session.flush()
    assert _service(session, mail, True).due_result_emails() == expected


def test_no_email_once_the_learner_has_already_answered(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = _sid(client, mail)
    client.put(f"/api/v1/students/{sid}/enrolments/sat/outcome", json={"outcome": "declined"},
               headers=csrf)
    row = session.get(Enrolment, (UUID(sid), "sat"))
    assert row is not None
    row.exam_date = identity_service.now().date() - timedelta(days=30)
    session.flush()
    assert _service(session, mail, True).due_result_emails() == 0
