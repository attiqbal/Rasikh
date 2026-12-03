"""Practice sets: server-side marking, hidden keys, consent gate, ownership, idempotency."""

import json
import re
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.modules.question_bank.importer import DEFAULT_DIR, import_items, load_dir
from tests.test_accounts import link_token, sign_in, signup

SECRET_FIELDS = ("correct_answer", "accepted_answers", "explanation", "distractor_rationales",
                 "validation_results")
KEY = "make-practice-set"  # Idempotency-Key value


def _bank(session: Session, status: str = "published", basis: str = "reviewed") -> None:
    items = [i for i in load_dir(DEFAULT_DIR) if i["skill_id"] in ("MATH-ALG-01", "RW-SEC-01")]
    chosen = [i for i in items if i["section"] == "math"][:40]
    chosen += [i for i in items if i["section"] == "reading_writing"][:40]
    for item in chosen:
        item["status"] = status
        item.setdefault("validation_results", {})["difficulty_basis"] = basis
    import_items(session, chosen)


@pytest.fixture
def bank(session: Session) -> None:
    _bank(session)


def consented_student(client: TestClient, mail: FakeEmailSender, email: str = "g@example.com",
                      confirm: bool = True) -> tuple[str, dict[str, str]]:
    signup(client, mail, email)
    csrf = sign_in(client, email)
    r = client.post("/api/v1/students", json={"nickname": "Sam", "age_band": "16-17"},
                    headers={"Idempotency-Key": f"student-{email}", **csrf})
    sid = r.json()["id"]
    if confirm:
        client.post("/api/v1/students/consent/confirm", json={"token": link_token(mail)})
    return sid, csrf


def new_set(client: TestClient, sid: str, csrf: dict[str, str], key: str = KEY,
            **body: object) -> dict[str, object]:
    r = client.post(f"/api/v1/students/{sid}/practice-sets", json=body,
                    headers={"Idempotency-Key": key, **csrf})
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


@pytest.mark.usefixtures("bank")
def test_practice_needs_guardian_consent(client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail, confirm=False)
    r = client.post(f"/api/v1/students/{sid}/practice-sets", json={"count": 3},
                    headers={"Idempotency-Key": KEY, **csrf})
    assert r.status_code == 403


@pytest.mark.usefixtures("bank")
def test_questions_are_served_without_keys_or_explanations(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    pset = new_set(client, sid, csrf, section="math", count=5)
    text = json.dumps(pset)
    for field in SECRET_FIELDS:
        assert f'"{field}"' not in text
    assert len(pset["items"]) == 5  # type: ignore[arg-type]
    first = pset["items"][0]  # type: ignore[index]
    assert first["question"]["stem"] and first["answered"] is False


@pytest.mark.usefixtures("bank")
def test_creating_a_set_twice_with_the_same_key_gives_one_set(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    a = new_set(client, sid, csrf, count=4)
    b = new_set(client, sid, csrf, count=4)
    assert a == b
    other = client.post(f"/api/v1/students/{sid}/practice-sets", json={"count": 5},
                        headers={"Idempotency-Key": KEY, **csrf})
    assert other.status_code == 409


def _key_for(client: TestClient, session: Session, set_id: str, position: int) -> tuple[str, str]:
    from sqlalchemy import text
    row = session.execute(text(
        "select v.content->>'correct_answer', v.answer_type from assessment_practice_items i "
        "join question_bank_question_versions v on v.id = i.question_version_id "
        "where i.practice_set_id = :s and i.position = :p"), {"s": set_id, "p": position}).one()
    return row[0], row[1]


@pytest.mark.usefixtures("bank")
def test_answers_are_marked_by_the_server_and_feedback_follows(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail)
    pset = new_set(client, sid, csrf, section="reading_writing", count=2)
    set_id = str(pset["id"])
    key, kind = _key_for(client, session, set_id, 1)
    assert kind == "multiple_choice"
    right = client.put(f"/api/v1/practice-sets/{set_id}/items/1", json={"answer": key.lower()},
                       headers=csrf)
    assert right.status_code == 200 and right.json()["correct"] is True
    assert right.json()["feedback"]["correct_answer"] == key
    assert right.json()["feedback"]["explanation"]
    key2 = _key_for(client, session, set_id, 2)[0]
    wrong = next(x for x in "ABCD" if x not in (key, key2))
    miss = client.put(f"/api/v1/practice-sets/{set_id}/items/2", json={"answer": wrong},
                      headers=csrf)
    assert miss.json()["correct"] is False
    again = client.put(f"/api/v1/practice-sets/{set_id}/items/1", json={"answer": key},
                       headers=csrf)
    assert again.status_code == 200 and again.json() == right.json()  # retry is harmless
    final = client.put(f"/api/v1/practice-sets/{set_id}/items/1", json={"answer": wrong},
                       headers=csrf)
    assert final.status_code == 409  # the first answer is final
    shown = client.get(f"/api/v1/practice-sets/{set_id}").json()["items"][0]
    assert shown["answered"] and shown["feedback"]["explanation"]


@pytest.mark.usefixtures("bank")
def test_typed_answers_accept_equivalent_forms_and_reject_bad_entries(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail)
    for _ in range(6):  # find a typed item among random picks
        pset = new_set(client, sid, csrf, key=f"typed-{_}-attempt", section="math", count=20)
        for item in pset["items"]:  # type: ignore[attr-defined]
            if item["question"]["answer_type"] == "student_produced_response":
                set_id, pos = str(pset["id"]), item["position"]
                key, _kind = _key_for(client, session, set_id, pos)
                bad = client.put(f"/api/v1/practice-sets/{set_id}/items/{pos}",
                                 json={"answer": "12abc"}, headers=csrf)
                assert bad.status_code == 422
                ok = client.put(f"/api/v1/practice-sets/{set_id}/items/{pos}",
                                json={"answer": key}, headers=csrf)
                assert ok.json()["correct"] is True
                return
    pytest.fail("no typed item found in the test bank")


@pytest.mark.usefixtures("bank")
def test_multiple_choice_rejects_letters_outside_a_to_d(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    pset = new_set(client, sid, csrf, section="reading_writing", count=1)
    r = client.put(f"/api/v1/practice-sets/{pset['id']}/items/1", json={"answer": "E"},
                   headers=csrf)
    assert r.status_code == 422


@pytest.mark.usefixtures("bank")
def test_finishing_summarises_by_skill(client: TestClient, mail: FakeEmailSender,
                                       session: Session) -> None:
    sid, csrf = consented_student(client, mail)
    pset = new_set(client, sid, csrf, section="reading_writing", count=3)
    set_id = str(pset["id"])
    key, _ = _key_for(client, session, set_id, 1)
    client.put(f"/api/v1/practice-sets/{set_id}/items/1", json={"answer": key}, headers=csrf)
    done = client.post(f"/api/v1/practice-sets/{set_id}/finish", headers=csrf).json()
    assert (done["total"], done["answered"], done["correct"]) == (3, 1, 1)
    assert done["by_skill"]["RW-SEC-01"] == {"answered": 1, "correct": 1, "total": 3}
    late = client.put(f"/api/v1/practice-sets/{set_id}/items/2", json={"answer": "A"},
                      headers=csrf)
    assert late.status_code == 409  # a finished set takes no more answers


@pytest.mark.usefixtures("bank")
def test_a_second_set_prefers_questions_not_seen_before(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    ids: list[set[str]] = []
    for n in (1, 2):
        pset = new_set(client, sid, csrf, key=f"set-number-{n}", section="reading_writing",
                       count=15)
        ids.append({i["question"]["question_id"] for i in pset["items"]})  # type: ignore[attr-defined]
    assert not ids[0] & ids[1]


@pytest.mark.usefixtures("bank")
def test_no_two_near_clones_in_one_set(client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail)
    pset = new_set(client, sid, csrf, section="math", count=20)
    stems = []
    for i in pset["items"]:  # type: ignore[attr-defined]
        q = i["question"]
        stems.append(re.sub(r"\d+", "#", f'{q.get("stimulus", "")} {q["stem"]}')[:160])
    assert len(stems) == len(set(stems))


@pytest.mark.usefixtures("bank")
def test_another_guardian_cannot_reach_the_set_or_the_student(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf_a = consented_student(client, mail, "a@example.com")
    pset = new_set(client, sid, csrf_a, count=2)
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    csrf_b = sign_in(client, "b@example.com")
    set_id = pset["id"]
    assert client.get(f"/api/v1/practice-sets/{set_id}").status_code == 404
    assert client.put(f"/api/v1/practice-sets/{set_id}/items/1", json={"answer": "A"},
                      headers=csrf_b).status_code == 404
    assert client.post(f"/api/v1/practice-sets/{set_id}/finish", headers=csrf_b).status_code == 404
    r = client.post(f"/api/v1/students/{sid}/practice-sets", json={"count": 2},
                    headers={"Idempotency-Key": "stolen-attempt", **csrf_b})
    assert r.status_code == 404


def test_unreviewed_items_are_not_served_by_default(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _bank(session, status="draft", basis="reviewed")
    sid, csrf = consented_student(client, mail)
    r = client.post(f"/api/v1/students/{sid}/practice-sets", json={"count": 3},
                    headers={"Idempotency-Key": KEY, **csrf})
    assert r.status_code == 404  # nothing approved yet


@pytest.fixture
def unreviewed_ok() -> Iterator[None]:
    app_settings = Settings(serve_unreviewed_items=True)
    from app.main import app
    app.dependency_overrides[get_settings] = lambda: app_settings
    yield
    app.dependency_overrides.pop(get_settings, None)


@pytest.mark.usefixtures("unreviewed_ok")
def test_private_test_mode_serves_only_drafts_with_a_reviewed_band_and_labels_them(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _bank(session, status="draft", basis="reviewed")
    sid, csrf = consented_student(client, mail)
    pset = new_set(client, sid, csrf, count=3)
    assert all(i["question"]["unreviewed"] for i in pset["items"])  # type: ignore[attr-defined]


def test_author_only_drafts_are_never_served(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _bank(session, status="draft", basis="author")
    app_settings = Settings(serve_unreviewed_items=True)
    from app.main import app
    app.dependency_overrides[get_settings] = lambda: app_settings
    sid, csrf = consented_student(client, mail)
    r = client.post(f"/api/v1/students/{sid}/practice-sets", json={"count": 3},
                    headers={"Idempotency-Key": KEY, **csrf})
    assert r.status_code == 404


@pytest.mark.usefixtures("bank")
def test_fields_added_to_items_later_stay_hidden_until_released(session: Session) -> None:
    from sqlalchemy import select

    from app.modules.question_bank import service as qb
    from app.modules.question_bank.models import QuestionVersion
    qv = session.scalars(select(QuestionVersion).limit(1)).one()
    qv.content = {**qv.content, "hints": ["h1"], "steps": ["s1"], "evidence_span": "x",
                  "trap_type": "t"}
    view = qb.public_view(qv)
    for hidden in ("hints", "steps", "evidence_span", "trap_type", "correct_answer", "explanation"):
        assert hidden not in view
    assert view["stem"]


@pytest.mark.usefixtures("bank")
def test_a_question_says_which_section_it_belongs_to(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    for section in ("math", "reading_writing"):
        pset = new_set(client, sid, csrf, key=f"section-{section}", section=section, count=2)
        got = client.get(f"/api/v1/practice-sets/{pset['id']}").json()["items"]
        assert {i["question"]["section"] for i in got} == {section}


def _levels(session: Session, pset: dict[str, object]) -> list[int]:
    """Difficulty band (1-7) of each question in a set, read from the bank."""
    ids = [i["question"]["question_id"] for i in pset["items"]]  # type: ignore[union-attr,index]
    rows = dict(session.execute(text(
        "select question_id, max(difficulty) from question_bank_question_versions "
        "where question_id = any(:ids) group by question_id"), {"ids": ids}).all())
    return [int(rows[q]) for q in ids]


@pytest.mark.usefixtures("bank")
def test_the_set_builder_serves_the_level_asked_for(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail)
    for n, (level, low, high) in enumerate((("easy", 1, 3), ("medium", 4, 5))):
        pset = new_set(client, sid, csrf, key=f"builder-{n}", section="math",
                       skill_id="MATH-ALG-01", level=level, count=3)
        sel = pset["selection"]
        assert sel["level"] == level and sel["level_version"] == "practice-level-v1"  # type: ignore[index]
        assert sel["difficulty"] == [low, high]  # type: ignore[index]
        bands = _levels(session, pset)
        assert sel["in_level"] == sum(low <= b <= high for b in bands)  # type: ignore[index]
        if sel["in_level"] == 3:  # type: ignore[index]
            assert all(low <= b <= high for b in bands)


@pytest.mark.usefixtures("bank")
def test_a_level_that_runs_short_is_topped_up_and_the_set_says_so(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail)
    # The test bank holds easy and medium questions only, so "harder" cannot be filled.
    pset = new_set(client, sid, csrf, section="math", level="hard", count=4)
    assert all(b <= 5 for b in _levels(session, pset))
    assert len(pset["items"]) == 4  # type: ignore[arg-type]
    assert pset["selection"]["in_level"] == 0  # type: ignore[index]


@pytest.mark.usefixtures("bank")
def test_the_set_builder_rejects_an_unknown_level(client: TestClient,
                                                  mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail)
    r = client.post(f"/api/v1/students/{sid}/practice-sets", json={"level": "expert"},
                    headers={"Idempotency-Key": "builder-bad", **csrf})
    assert r.status_code == 422
