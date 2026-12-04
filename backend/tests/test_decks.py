"""Study decks: the deck files, the spaced-v1 schedule, deck quizzes and the API rules
(drafts hidden, ownership, enrolment, idempotent reviews, final quiz answers, no help in a mock)."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.main import app
from app.modules.curriculum import exams
from app.modules.learn import decks, spaced
from tests.test_practice import consented_student

NOW = datetime(2026, 11, 11, 9, 0, tzinfo=UTC)


# -- content ---------------------------------------------------------------------------------

@pytest.mark.parametrize("exam", ["sat", "gre", "gmat"])
def test_every_live_exam_has_released_original_decks_that_parse(exam: str) -> None:
    found = decks.all_decks(exam)
    assert len(found) >= 3
    kinds = {d.kind for d in found}
    assert len(kinds) >= 2  # more than one kind of deck per exam
    for d in found:
        assert d.exam == exam and len(d.cards) >= 10
        # Released on Atif's approval of 2026-12-03 (content/<exam>/review/release-2026-12-03.json).
        assert d.status == "approved"
    assert decks.visible(exam, False) == found


@pytest.mark.parametrize("exam", ["cfa-l1", "cfa-l2", "cfa-l3"])
def test_cfa_levels_have_draft_study_decks_hidden_until_reviewed(exam: str) -> None:
    found = decks.all_decks(exam)
    assert found, f"{exam} showed 'No decks yet'"
    assert all(d.status == "draft" and len(d.cards) >= 4 for d in found)
    assert decks.visible(exam, False) == () and decks.visible(exam, True) == found


def test_card_ids_are_unique_across_all_exams() -> None:
    ids = [c.id for e in exams.all_exams() for d in decks.all_decks(e.id) for c in d.cards]
    assert ids and len(ids) == len(set(ids))


def test_parse_rejects_bad_decks() -> None:
    good = {"id": "x", "exam": "sat", "kind": "vocab", "status": "draft", "source": "original",
            "title": "T", "blurb": "B", "version": 1, "skills": ["RW-CAS-01"],
            "cards": [{"id": f"X-{i}", "v": 1, "level": "easy", "skill": "RW-CAS-01",
                       "front": f"w{i}", "back": f"m{i}"} for i in range(4)]}
    assert len(decks.parse(good, "sat", {"RW-CAS-01"}).cards) == 4
    for change, msg in [({"source": "copied"}, "original"), ({"kind": "poem"}, "kind"),
                        ({"status": "approved"}, "reviewed_by"),
                        ({"cards": good["cards"][:3]}, "at least")]:
        with pytest.raises(decks.DeckError, match=msg):
            decks.parse({**good, **change}, "sat", {"RW-CAS-01"})
    twin = [*good["cards"][:3], {**good["cards"][3], "back": "m0"}]
    with pytest.raises(decks.DeckError, match="same answer"):
        decks.parse({**good, "cards": twin}, "sat", {"RW-CAS-01"})
    with pytest.raises(decks.DeckError, match="unknown skill"):
        decks.parse(good, "sat", {"MATH-ALG-01"})


# -- schedule ----------------------------------------------------------------------------------

def test_new_card_intervals() -> None:
    assert spaced.next_state(spaced.NEW, "again", NOW)[1] == NOW + timedelta(minutes=10)
    assert spaced.next_state(spaced.NEW, "good", NOW)[0].interval_days == 1.0
    assert spaced.next_state(spaced.NEW, "easy", NOW)[0].interval_days == 4.0


def test_intervals_grow_and_again_resets() -> None:
    s = spaced.NEW
    days = []
    for _ in range(4):
        s, _due = spaced.next_state(s, "good", NOW)
        days.append(s.interval_days)
    assert days == sorted(days) and days[-1] > 7
    lapsed, due = spaced.next_state(s, "again", NOW)
    assert lapsed.interval_days == 0 and lapsed.ease < s.ease and due < NOW + timedelta(hours=1)
    assert spaced.stage(None) == "new" and spaced.stage(lapsed) == "learning"
    assert spaced.stage(spaced.CardSchedule(30, 2.5)) == "mastered"


def test_ease_and_interval_are_bounded() -> None:
    s = spaced.CardSchedule(150, 3.0)
    assert spaced.next_state(s, "easy", NOW)[0] == spaced.CardSchedule(180, 3.0)
    low = spaced.CardSchedule(1, 1.3)
    assert spaced.next_state(low, "again", NOW)[0].ease == 1.3
    assert spaced.preview(spaced.NEW, NOW) == {"again": "10 min", "hard": "1 d", "good": "1 d",
                                               "easy": "4 d"}


# -- quiz building -----------------------------------------------------------------------------

def test_quiz_is_deterministic_and_every_option_is_explained() -> None:
    deck = decks.all_decks("gre")[0] if decks.all_decks("gre")[0].kind == "vocab" else next(
        d for d in decks.all_decks("gre") if d.kind == "vocab")
    picks = list(deck.cards[:6])
    a = decks.build_quiz(deck, picks, "seed")
    assert a == decks.build_quiz(deck, picks, "seed")
    for q in a:
        texts = [o["text"] for o in q["options"]]
        assert len(set(texts)) == 4
        right = next(o for o in q["options"] if o["key"] == q["answer"])
        assert right["card_id"] == q["card_id"]
        pub = decks.public_question(q)
        assert "answer" not in pub and all(set(o) == {"key", "text"} for o in pub["options"])
        assert all(e["why"] for e in decks.explain(deck, q))
    assert {q["direction"] for q in a} == {"forward", "reverse"}  # vocab asks both ways


# -- API ---------------------------------------------------------------------------------------

@pytest.fixture
def drafts_on() -> Iterator[None]:
    app.dependency_overrides[get_settings] = lambda: Settings(show_draft_decks=True)
    yield
    app.dependency_overrides.pop(get_settings, None)


@pytest.mark.usefixtures("session")
def test_released_decks_show_by_default(client: TestClient, mail: FakeEmailSender) -> None:
    # Drafts stay hidden (see the CFA test above); the SAT decks are released, so they show
    # without the private-test switch, and none is labelled a draft.
    sid, _ = consented_student(client, mail)
    r = client.get(f"/api/v1/students/{sid}/decks").json()
    assert r["exam"] == "sat" and r["decks"] and not any(d["draft"] for d in r["decks"])


@pytest.mark.usefixtures("session", "drafts_on")
def test_study_review_and_progress(client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail)
    listing = client.get(f"/api/v1/students/{sid}/decks").json()
    assert {d["id"] for d in listing["decks"]} >= {"sat-words", "sat-math-facts"}
    assert not any(d["draft"] for d in listing["decks"])  # released 2026-12-03
    session = client.get(f"/api/v1/students/{sid}/study", params={"deck": "sat-words"}).json()
    assert len(session["cards"]) == 10  # new cards are capped per session
    card = session["cards"][0]
    assert card["stage"] == "new" and card["next"]["again"] == "10 min"
    url = f"/api/v1/students/{sid}/decks/sat-words/cards/{card['id']}/review"
    headers = {"Idempotency-Key": "review-key-1", **csrf}
    first = client.post(url, json={"rating": "good"}, headers=headers)
    again = client.post(url, json={"rating": "good"}, headers=headers)
    assert first.status_code == 200 and first.json() == again.json()
    assert first.json()["interval_days"] == 1.0
    deck = client.get(f"/api/v1/students/{sid}/decks/sat-words").json()
    assert deck["learning"] == 1 and deck["new"] == deck["count"] - 1
    # A retry with the same key did not count twice.
    nxt = client.get(f"/api/v1/students/{sid}/study", params={"deck": "sat-words"}).json()
    assert card["id"] not in {c["id"] for c in nxt["cards"]}
    cram = client.get(f"/api/v1/students/{sid}/study",
                      params={"deck": "sat-words", "mode": "all", "limit": 60}).json()
    assert len(cram["cards"]) == min(deck["count"], 60)


@pytest.mark.usefixtures("session", "drafts_on")
def test_only_owner_and_only_enrolled_exams(client: TestClient, mail: FakeEmailSender) -> None:
    sid, _ = consented_student(client, mail)
    assert client.get(f"/api/v1/students/{sid}/decks", params={"exam": "gre"}).status_code == 404
    client.post("/api/v1/auth/logout")
    other, _ = consented_student(client, mail, email="other@example.com")
    assert client.get(f"/api/v1/students/{sid}/decks").status_code == 404
    assert client.get(f"/api/v1/students/{other}/decks").status_code == 200


@pytest.mark.usefixtures("drafts_on")
def test_gre_student_sees_gre_decks(client: TestClient, mail: FakeEmailSender,
                                    session: Session) -> None:
    sid, _ = consented_student(client, mail)
    session.execute(text("insert into identity_enrolments (student_profile_id, exam_code) "
                         "values (:s, 'gre')"), {"s": sid})
    r = client.get(f"/api/v1/students/{sid}/decks", params={"exam": "gre"}).json()
    assert r["exam"] == "gre" and {e["id"] for e in r["exams"]} >= {"gre"}
    assert all(d["exam"] == "gre" for d in r["decks"]) and r["decks"]


@pytest.mark.usefixtures("session", "drafts_on")
def test_quiz_marks_on_the_server_and_answers_are_final(
        client: TestClient, mail: FakeEmailSender, session: Session) -> None:
    sid, csrf = consented_student(client, mail)
    r = client.post(f"/api/v1/students/{sid}/decks/sat-transitions/quizzes", json={"size": 5},
                    headers={"Idempotency-Key": "quiz-key-1", **csrf})
    assert r.status_code == 201, r.text
    quiz = r.json()
    assert len(quiz["questions"]) == 5 and "answer" not in quiz["questions"][0]
    key = session.execute(text("select questions->0->>'answer' from learn_deck_quizzes "
                               "where id = :q"), {"q": quiz["id"]}).scalar_one()
    wrong = next(x for x in "ABCD" if x != key)
    url = f"/api/v1/deck-quizzes/{quiz['id']}/answers"
    got = client.post(url, json={"position": 1, "choice": key}, headers=csrf).json()
    assert got["correct"] and got["answer"] == key and len(got["explanations"]) == 4
    retry = client.post(url, json={"position": 1, "choice": wrong}, headers=csrf).json()
    assert retry["correct"] and retry["choice"] == key  # the first answer stands
    assert got["score"] == {"correct": 1, "answered": 1, "total": 5}
    state = session.execute(text("select last_rating, schedule_version from "
                                 "learn_deck_card_state where card_id = :c"),
                            {"c": got["card"]["id"]}).one()
    assert tuple(state) == ("good", "spaced-v1")
    saved = client.get(f"/api/v1/deck-quizzes/{quiz['id']}").json()
    assert saved["method_version"] == "deck-quiz-v1" and len(saved["answered"]) == 1


@pytest.mark.usefixtures("session", "drafts_on")
def test_writes_need_guardian_consent(client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail, confirm=False)
    r = client.post(f"/api/v1/students/{sid}/decks/sat-words/cards/SAT-WIC-001/review",
                    json={"rating": "good"}, headers={"Idempotency-Key": "review-key-2", **csrf})
    assert r.status_code == 403
