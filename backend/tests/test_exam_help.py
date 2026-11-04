""""Ask examiner": procedural help during a mock. Stored for staff, never an AI, never the clock."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.assessment import exam_help
from tests import test_exam
from tests.test_accounts import sign_in, signup
from tests.test_exam import Clock, begin, finish

# The exam fixtures (fake clock, bank, service) are shared with the exam engine tests.
clock = test_exam.clock
exam_env = test_exam.exam_env


def ask(client: TestClient, aid: str, csrf: dict[str, str], key: str, topic: str = "calculator",
        message: str = "The calculator will not open.") -> object:
    return client.post(f"/api/v1/exams/{aid}/help", json={"topic": topic, "message": message},
                       headers={"Idempotency-Key": key, **csrf})


@pytest.mark.usefixtures("exam_env")
def test_a_student_can_ask_the_examiner_and_the_server_records_time_left(
    client: TestClient, mail: FakeEmailSender, session: Session,
    clock: Clock,  # noqa: F811
) -> None:
    _sid, aid, csrf, state = begin(client, mail)
    deadline_before = state["module"]["deadline_at"]
    clock.advance(minutes=5)
    r = ask(client, aid, csrf, "help-first")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["topic"] == "calculator" and body["status"] == "open"
    assert (body["section"], body["module_no"]) == ("reading_writing", 1)
    assert body["seconds_left"] == 27 * 60  # 32-minute module, 5 gone, by the server's clock
    # Asking never moves the clock (invariant 5).
    after = client.get(f"/api/v1/exams/{aid}").json()
    assert after["module"]["deadline_at"] == deadline_before
    assert [h["id"] for h in client.get(f"/api/v1/exams/{aid}/help").json()] == [body["id"]]


@pytest.mark.usefixtures("exam_env")
def test_asking_is_idempotent(client: TestClient, mail: FakeEmailSender, session: Session) -> None:
    _sid, aid, csrf, _state = begin(client, mail)
    first = ask(client, aid, csrf, "help-same")
    again = ask(client, aid, csrf, "help-same")
    assert again.json()["id"] == first.json()["id"]
    assert session.scalar(text("select count(*) from assessment_exam_help_requests")) == 1
    clash = ask(client, aid, csrf, "help-same", message="Something else")
    assert clash.status_code == 409


@pytest.mark.usefixtures("exam_env")
def test_the_break_can_ask_too_with_no_module(
    client: TestClient, mail: FakeEmailSender
) -> None:
    _sid, aid, csrf, state = begin(client, mail)
    for _ in range(2):
        state = finish(client, aid, csrf, state).json()
    assert state["status"] == "break"
    r = ask(client, aid, csrf, "help-break", topic="unwell", message="I feel sick.")
    assert r.status_code == 201
    assert r.json()["section"] is None and r.json()["seconds_left"] is None


@pytest.mark.usefixtures("exam_env")
def test_no_examiner_after_the_exam_and_bad_input_is_refused(
    client: TestClient, mail: FakeEmailSender
) -> None:
    _sid, aid, csrf, _state = begin(client, mail)
    assert ask(client, aid, csrf, "help-bad-topic", topic="answer").status_code == 422
    assert ask(client, aid, csrf, "help-blank", message="   ").status_code == 422
    assert ask(client, aid, csrf, "help-long", message="x" * 501).status_code == 422
    client.post(f"/api/v1/exams/{aid}/restart", headers=csrf)  # the old attempt is over
    assert ask(client, aid, csrf, "help-late").status_code == 409


@pytest.mark.usefixtures("exam_env")
def test_there_is_a_cap_per_exam(client: TestClient, mail: FakeEmailSender,
                                 monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(exam_help, "MAX_PER_ATTEMPT", 2)
    _sid, aid, csrf, _state = begin(client, mail)
    assert ask(client, aid, csrf, "help-cap-1").status_code == 201
    assert ask(client, aid, csrf, "help-cap-2").status_code == 201
    assert ask(client, aid, csrf, "help-cap-3").status_code == 409


@pytest.mark.usefixtures("exam_env")
def test_another_guardian_cannot_ask_or_read(client: TestClient, mail: FakeEmailSender) -> None:
    _sid, aid, csrf, _state = begin(client, mail)
    ask(client, aid, csrf, "help-mine")
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    csrf_b = sign_in(client, "b@example.com")
    assert ask(client, aid, csrf_b, "help-theirs").status_code == 404
    assert client.get(f"/api/v1/exams/{aid}/help").status_code == 404
