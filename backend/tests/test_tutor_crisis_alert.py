"""A safety message alerts the guardian (no message text), and old tutor questions are kept only
without the student's identity."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.ai_gateway import tutor
from app.modules.ai_gateway.models import TutorInteraction
from tests.test_tutor import _open

SAD = "I want to kill myself"


def ask(client: TestClient, set_id: str, csrf: dict[str, str], key: str, msg: str = SAD):  # noqa: ANN201
    return client.post(f"/api/v1/practice-sets/{set_id}/items/1/tutor",
                       json={"mode": "hint", "level": 1, "message": msg},
                       headers={"Idempotency-Key": key, **csrf})


def test_the_guardian_is_told_once_a_day_and_never_sees_the_words(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, set_id, csrf = _open(client, mail, session, tutor_consent=False, access="off",
                              status="draft")
    before = len(mail.sent)
    r = ask(client, set_id, csrf, "crisis-key-1").json()
    assert r["outcome"] == "refused" and "let your parent or guardian know" in r["reply"]
    alerts = [m for m in mail.sent[before:] if "check in" in m.subject]
    assert len(alerts) == 1 and "kill" not in alerts[0].text + (alerts[0].html or "")
    again = ask(client, set_id, csrf, "crisis-key-2", "I want to die").json()
    assert "let your parent or guardian know" in again["reply"]
    assert len([m for m in mail.sent[before:] if "check in" in m.subject]) == 1


def test_ordinary_questions_alert_nobody(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, set_id, csrf = _open(client, mail, session, tutor_consent=False, access="off",
                              status="draft")
    before = len(mail.sent)
    r = ask(client, set_id, csrf, "calm-key-1", "why is it B?").json()
    assert "guardian" not in r["reply"] and len(mail.sent) == before


def test_old_questions_lose_the_student_and_names_and_safety_messages_are_deleted(
    session: Session, client: TestClient, mail: FakeEmailSender
) -> None:
    sid, _set, _csrf = _open(client, mail, session, tutor_consent=False, access="off",
                             status="draft")
    past = datetime.now(UTC) - timedelta(days=1)
    for msg, reason in (("Why does Maria Lopez at 12345678 get B?", None),
                        ("I want to kill myself", "safety_message")):
        session.add(TutorInteraction(
            student_profile_id=sid, mode="hint", prompt_version="v", model="m",
            outcome="served", fallback_reason=reason, student_message=msg, reply="Ok.",
            expires_at=past))
    session.flush()
    out = tutor.purge_expired(session, datetime.now(UTC))
    assert out == {"deleted": 1, "deidentified": 1}
    row = session.scalars(select(TutorInteraction)).one()
    assert row.student_profile_id == tutor.ANON_STUDENT
    assert "Maria" not in (row.student_message or "") and "12345678" not in row.student_message
    assert row.student_message.startswith("Why does")
    # The anonymous copy is deleted after two years; erasing a student never needs it.
    row.expires_at = past
    assert tutor.purge_expired(session, datetime.now(UTC))["deleted"] == 1


def test_guardians_who_consented_earlier_are_told_once(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    from app.config import Settings
    from app.privacy import notices
    _open(client, mail, session, tutor_consent=False, access="off", status="draft")
    before = len(mail.sent)
    assert notices.safety_alert_notice(session, mail, Settings()) == {"sent": 1, "failed": 0}
    sent = mail.sent[before:]
    assert len(sent) == 1 and "safety message" in sent[0].text
    assert notices.safety_alert_notice(session, mail, Settings()) == {"sent": 0, "failed": 0}
