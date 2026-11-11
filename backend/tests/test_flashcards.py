"""Flashcards: Leitner schedule, cards built from misses, ownership."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.learn import leitner
from tests.test_accounts import sign_in, signup
from tests.test_practice import _bank, consented_student, new_set

NOW = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)


def test_recalling_moves_up_and_waits_longer() -> None:
    box, due = leitner.next_state(1, True, NOW)
    assert (box, due) == (2, NOW + timedelta(days=1))
    assert leitner.next_state(4, True, NOW) == (5, NOW + timedelta(days=21))
    assert leitner.next_state(5, True, NOW)[0] == 5  # the top box stays the top box


def test_missing_goes_back_to_box_one_and_is_due_now() -> None:
    assert leitner.next_state(5, False, NOW) == (1, NOW)


def _miss_one(client: TestClient, session: Session,
              mail: FakeEmailSender) -> tuple[str, dict[str, str]]:
    from sqlalchemy import text
    _bank(session)
    sid, csrf = consented_student(client, mail)
    pset = new_set(client, sid, csrf, section="reading_writing", count=2)
    set_id = str(pset["id"])
    key = session.execute(text(
        "select v.content->>'correct_answer' from assessment_practice_items i join "
        "question_bank_question_versions v on v.id = i.question_version_id "
        "where i.practice_set_id = :s and i.position = 1"), {"s": set_id}).scalar_one()
    wrong = next(x for x in "ABCD" if x != key)
    client.put(f"/api/v1/practice-sets/{set_id}/items/1", json={"answer": wrong}, headers=csrf)
    return sid, csrf


@pytest.mark.usefixtures("session")
def test_misses_become_cards_that_follow_the_schedule(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = _miss_one(client, session, mail)
    first = client.post(f"/api/v1/students/{sid}/flashcards/sync", headers=csrf).json()
    again = client.post(f"/api/v1/students/{sid}/flashcards/sync", headers=csrf).json()
    assert first == {"added": 1, "total": 1} and again == {"added": 0, "total": 1}
    due = client.get(f"/api/v1/students/{sid}/flashcards/due").json()
    card = due["cards"][0]
    assert due["schedule_version"] == "leitner-v1" and card["box"] == 1
    assert card["front"]["stem"] and "correct_answer" not in card["front"]
    assert card["back"]["correct_answer"] and card["back"]["explanation"]
    got = client.post(f"/api/v1/flashcards/{card['id']}/review", json={"recalled": True},
                      headers=csrf).json()
    assert got["box"] == 2
    assert client.get(f"/api/v1/students/{sid}/flashcards/due").json()["cards"] == []
    missed = client.post(f"/api/v1/flashcards/{card['id']}/review", json={"recalled": False},
                         headers=csrf).json()
    assert missed["box"] == 1
    assert len(client.get(f"/api/v1/students/{sid}/flashcards/due").json()["cards"]) == 1


def test_another_guardian_cannot_see_or_review_the_cards(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = _miss_one(client, session, mail)
    client.post(f"/api/v1/students/{sid}/flashcards/sync", headers=csrf)
    card = client.get(f"/api/v1/students/{sid}/flashcards/due").json()["cards"][0]
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    csrf_b = sign_in(client, "b@example.com")
    assert client.get(f"/api/v1/students/{sid}/flashcards/due").status_code == 404
    assert client.post(f"/api/v1/students/{sid}/flashcards/sync", headers=csrf_b).status_code == 404
    assert client.post(f"/api/v1/flashcards/{card['id']}/review", json={"recalled": True},
                       headers=csrf_b).status_code == 404


@pytest.mark.usefixtures("session")
def test_a_card_added_by_a_concurrent_sync_is_not_inserted_twice(
    client: TestClient, mail: FakeEmailSender, session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two syncs at once (double tap, React's dev double effect) must not crash on the deck."""
    from app.modules.learn import flashcards
    from app.modules.learn.models import CardState

    sid, csrf = _miss_one(client, session, mail)
    real = flashcards.missed_versions

    def missed_then_raced(db: Session, profile_id: object) -> list[object]:
        found = list(real(db, profile_id))  # type: ignore[arg-type]
        for vid in found:  # the other request adds the card after this one read the deck
            db.add(CardState(student_profile_id=profile_id, question_version_id=vid, box=1,
                             reviews=0, lapses=0, due_at=datetime.now(UTC),
                             schedule_version=leitner.SCHEDULE_VERSION))
        db.flush()
        return found

    monkeypatch.setattr(flashcards, "missed_versions", missed_then_raced)
    r = client.post(f"/api/v1/students/{sid}/flashcards/sync", headers=csrf)
    assert r.status_code == 200 and r.json() == {"added": 0, "total": 1}


@pytest.mark.usefixtures("session")
def test_offline_review_resent_with_the_same_key_counts_once(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    """The installed app replays reviews made offline; a resend must not move the card twice."""
    sid, csrf = _miss_one(client, session, mail)
    client.post(f"/api/v1/students/{sid}/flashcards/sync", headers=csrf)
    card = client.get(f"/api/v1/students/{sid}/flashcards/due").json()["cards"][0]
    url = f"/api/v1/flashcards/{card['id']}/review"
    keyed = {**csrf, "Idempotency-Key": "offline-review-1"}
    first = client.post(url, json={"recalled": True}, headers=keyed).json()
    again = client.post(url, json={"recalled": True}, headers=keyed).json()
    assert first == again and first["box"] == 2
    # The same key for a different rating is a conflict, not a second review.
    assert client.post(url, json={"recalled": False}, headers=keyed).status_code == 409
    # Another student's card id with a key is still refused by ownership.
    client.cookies.clear()
    signup(client, mail, "c@example.com")
    csrf_c = sign_in(client, "c@example.com")
    assert client.post(url, json={"recalled": True},
                       headers={**csrf_c, "Idempotency-Key": "offline-review-2"}).status_code == 404
