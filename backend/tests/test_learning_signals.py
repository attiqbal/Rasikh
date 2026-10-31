"""Practice learning signals (PERSONALIZED_LEARNING 5): an optional confidence tap with the
answer, the highest hint level used before answering, and whether the AI tutor was used. They are
study aids: correctness never depends on them."""

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from tests.test_tutor import _open, ask


def _key(session: Session, set_id: str, position: int = 1) -> str:
    return str(session.execute(text(
        "select v.content->>'correct_answer' from assessment_practice_items i join "
        "question_bank_question_versions v on v.id = i.question_version_id "
        "where i.practice_set_id = :s and i.position = :p"),
        {"s": set_id, "p": position}).scalar_one())


def _signals(session: Session, set_id: str, position: int = 1) -> tuple[object, ...]:
    return tuple(session.execute(text(
        "select confidence, hint_level_used, tutor_used from assessment_practice_items "
        "where practice_set_id = :s and position = :p"), {"s": set_id, "p": position}).one())


def test_confidence_is_stored_and_shown_and_does_not_change_marking(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _sid, set_id, csrf = _open(client, mail, session, tutor_consent=False, access="off")
    r = client.put(f"/api/v1/practice-sets/{set_id}/items/1",
                   json={"answer": _key(session, set_id), "confidence": "guess"}, headers=csrf)
    assert r.status_code == 200 and r.json()["correct"] is True
    assert r.json()["confidence"] == "guess"
    assert client.get(f"/api/v1/practice-sets/{set_id}").json()["items"][0]["confidence"] == "guess"
    plain = client.put(f"/api/v1/practice-sets/{set_id}/items/2",
                       json={"answer": _key(session, set_id, 2)}, headers=csrf)
    assert plain.status_code == 200 and plain.json()["confidence"] is None  # optional
    assert _signals(session, set_id) == ("guess", 0, False)


def test_an_unknown_confidence_is_rejected(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _sid, set_id, csrf = _open(client, mail, session, tutor_consent=False, access="off")
    r = client.put(f"/api/v1/practice-sets/{set_id}/items/1",
                   json={"answer": _key(session, set_id), "confidence": "very"}, headers=csrf)
    assert r.status_code == 422
    assert _signals(session, set_id) == (None, 0, False)


def test_the_highest_stored_hint_level_before_answering_is_kept(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _sid, set_id, csrf = _open(client, mail, session, tutor_consent=False, access="off")
    for level in (2, 1, 2):
        assert client.get(
            f"/api/v1/practice-sets/{set_id}/items/1/hint?level={level}").status_code == 200
    assert _signals(session, set_id) == (None, 2, False)
    view = client.get(f"/api/v1/practice-sets/{set_id}").json()["items"]
    assert view[0]["hint_level_used"] == 2 and view[1]["hint_level_used"] == 0


def test_using_the_ai_tutor_is_recorded(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _sid, set_id, csrf = _open(client, mail, session)
    assert ask(client, set_id, csrf).status_code == 200  # type: ignore[attr-defined]
    assert _signals(session, set_id) == (None, 1, True)
    client.put(f"/api/v1/practice-sets/{set_id}/items/1", json={"answer": _key(session, set_id)},
               headers=csrf)
    assert ask(client, set_id, csrf, "explain", "tutor-explain-1").status_code == 200  # type: ignore[attr-defined]
    assert _signals(session, set_id) == (None, 1, True)
