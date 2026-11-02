"""Spot the trap and "traps that catch me": answers and trap codes stay hidden until each step is
answered, both steps are final and idempotent, ownership is checked, no rounds during a mock."""

import json
import random
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.modules.learn import spot_trap, traps
from app.modules.question_bank.importer import DEFAULT_DIR, import_items, load_dir
from tests.test_accounts import sign_in, signup
from tests.test_practice import consented_student, new_set

HIDDEN_BEFORE_ANSWER = ("correct_answer", "distractor", "explanation", "menus", "results")
HIDDEN_BEFORE_NAMING = ("distractor", "explanation", "results", "feedback", "trap")


def _keys(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in _keys(v)}
    if isinstance(value, list):
        return {k for v in value for k in _keys(v)}
    return set()


def _leaks(payload: object, names: tuple[str, ...]) -> bool:
    """True if a hidden field appears in any JSON key. Keys, not text, so a passage that happens
    to say "results" or "explanation" does not fail the test."""
    return any(key.startswith(name) for key in _keys(payload) for name in names)


def _rw_bank(session: Session) -> None:
    items = [i for i in load_dir(DEFAULT_DIR)
             if i["section"] == "reading_writing" and i.get("distractor_traps")][:60]
    for item in items:
        item["status"] = "published"
    import_items(session, items)


@pytest.fixture
def private_testing() -> Iterator[None]:
    """Trap pages are drafts, so the game runs only with private testing on (until reviewed)."""
    from app.main import app
    app.dependency_overrides[get_settings] = lambda: Settings(serve_unreviewed_items=True)
    yield
    app.dependency_overrides.pop(get_settings, None)


def _start(client: TestClient, sid: str, csrf: dict[str, str], key: str = "spot-round-1") -> Any:
    return client.post(f"/api/v1/students/{sid}/spot-trap",
                       headers={"Idempotency-Key": key, **csrf})


def _key(session: Session, round_id: str) -> str:
    return str(session.execute(text(
        "select v.content->>'correct_answer' from learn_trap_rounds r join "
        "question_bank_question_versions v on v.id = r.question_version_id where r.id = :r"),
        {"r": round_id}).scalar_one())


def test_menus_hold_the_true_trap_and_marking_counts_matches() -> None:
    library = list(traps.load_all())
    codes = {"A": "ovr", "B": "punct", "D": "rev"}
    menus = spot_trap.build_menus(codes, library, random.Random(1))  # noqa: S311
    assert set(menus) == {"A", "B", "D"}
    for letter, menu in menus.items():
        assert codes[letter] in menu and len(menu) == len(set(menu)) == spot_trap.MENU_SIZE
        assert all(not c.startswith("m-") and not c.endswith("routine") for c in menu)
    assert spot_trap.mark(codes, {"A": "ovr", "B": "agr", "D": "rev"}) == 2


def test_math_menus_use_math_decoys_only() -> None:
    library = list(traps.load_all())
    codes = {"A": "m-sign", "C": "m-factor", "D": "m-stop"}
    menus = spot_trap.build_menus(codes, library, random.Random(2))  # noqa: S311
    for letter, menu in menus.items():
        assert codes[letter] in menu and len(menu) == len(set(menu)) == spot_trap.MENU_SIZE
        assert all(c.startswith("m-") for c in menu), menu


@pytest.mark.usefixtures("private_testing")
def test_math_rounds_skip_items_with_a_careless_slip_option(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    math = [i for i in load_dir(DEFAULT_DIR)
            if i["section"] == "math" and i.get("distractor_traps")]
    slip = [i for i in math if "m-slip" in i["distractor_traps"].values()][:3]
    clean = [i for i in math if "m-slip" not in i["distractor_traps"].values()][:3]
    assert slip and clean
    for item in slip + clean:
        item["status"] = "published"
    import_items(session, slip + clean)
    sid, csrf = consented_student(client, mail)
    picked = set()
    for n in range(len(clean)):
        r = _start(client, sid, csrf, key=f"spot-math-{n}")
        assert r.status_code == 201, r.text
        picked.add(r.json()["question"]["question_id"])
        rid = r.json()["id"]
        key = _key(session, rid)
        menus = client.put(f"/api/v1/spot-trap/{rid}/answer",
                           json={"answer": next(x for x in "ABCD" if x != key)},
                           headers=csrf).json().get("menus") or {}
        assert menus and all(c["code"].startswith("m-") for menu in menus.values() for c in menu)
    assert picked == {i["question_id"] for i in clean}


@pytest.mark.usefixtures("private_testing")
def test_a_round_hides_the_key_then_the_traps_until_each_step(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _rw_bank(session)
    sid, csrf = consented_student(client, mail)
    r = _start(client, sid, csrf)
    assert r.status_code == 201, r.text
    rnd = r.json()
    blob = json.dumps(rnd)
    assert not _leaks(rnd, HIDDEN_BEFORE_ANSWER), blob
    assert rnd["question"]["stem"] and rnd["method_version"] == "spot-trap-v1"
    assert _start(client, sid, csrf).json()["id"] == rnd["id"]  # same key, same round

    key = _key(session, rnd["id"])
    wrong = next(x for x in "ABCD" if x != key)
    got = client.put(f"/api/v1/spot-trap/{rnd['id']}/answer", json={"answer": wrong},
                     headers=csrf).json()
    assert got["correct"] is False and got["correct_answer"] == key
    assert set(got["menus"]) == set("ABCD") - {key}
    assert not _leaks(got, HIDDEN_BEFORE_NAMING)
    # first answer is final; the same answer again is fine
    assert client.put(f"/api/v1/spot-trap/{rnd['id']}/answer", json={"answer": wrong},
                      headers=csrf).status_code == 200
    assert client.put(f"/api/v1/spot-trap/{rnd['id']}/answer", json={"answer": key},
                      headers=csrf).status_code == 409

    true = dict(session.execute(text(
        "select e.key, e.value from learn_trap_rounds r join question_bank_question_versions v "
        "on v.id = r.question_version_id, jsonb_each_text(v.content->'distractor_traps') e "
        "where r.id = :r"), {"r": rnd["id"]}).all())
    first = sorted(got["menus"])[0]
    guesses = {letter: true[letter] for letter in got["menus"]}
    guesses[first] = next(o["code"] for o in got["menus"][first] if o["code"] != true[first])
    bad = client.put(f"/api/v1/spot-trap/{rnd['id']}/traps",
                     json={"traps": {first: "not-on-menu"}}, headers=csrf)
    assert bad.status_code == 422
    done = client.put(f"/api/v1/spot-trap/{rnd['id']}/traps", json={"traps": guesses},
                      headers=csrf).json()
    assert done["named"] and done["spotted"] == 2 and done["out_of"] == 3
    miss = done["results"][first]
    assert miss["right"] is False and miss["code"] == true[first]
    assert done["results"][first]["trap"]["checklist"]
    assert done["feedback"]["correct_answer"] == key
    again = client.put(f"/api/v1/spot-trap/{rnd['id']}/traps", json={"traps": guesses},
                       headers=csrf)
    assert again.status_code == 200
    changed = {**guesses, first: true[first]}
    assert client.put(f"/api/v1/spot-trap/{rnd['id']}/traps", json={"traps": changed},
                      headers=csrf).status_code == 409

    mine = client.get(f"/api/v1/students/{sid}/traps").json()
    row = next(t for t in mine["traps"] if t["code"] == true[first])
    assert row["spot_asked"] >= 1 and mine["method_version"] == "trap-profile-v1"


@pytest.mark.usefixtures("private_testing")
def test_naming_traps_needs_an_answer_first(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _rw_bank(session)
    sid, csrf = consented_student(client, mail)
    rnd = _start(client, sid, csrf).json()
    r = client.put(f"/api/v1/spot-trap/{rnd['id']}/traps", json={"traps": {"A": "ovr"}},
                   headers=csrf)
    assert r.status_code == 422


@pytest.mark.usefixtures("private_testing")
def test_rounds_belong_to_their_student(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _rw_bank(session)
    sid, csrf = consented_student(client, mail)
    rnd = _start(client, sid, csrf).json()
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    csrf_b = sign_in(client, "b@example.com")
    assert client.get(f"/api/v1/spot-trap/{rnd['id']}").status_code == 404
    assert client.put(f"/api/v1/spot-trap/{rnd['id']}/answer", json={"answer": "A"},
                      headers=csrf_b).status_code == 404
    assert client.get(f"/api/v1/students/{sid}/traps").status_code == 404
    assert _start(client, sid, csrf_b, key="spot-round-b").status_code == 404


@pytest.mark.usefixtures("private_testing")
def test_no_rounds_while_a_mock_is_open(
    client: TestClient, mail: FakeEmailSender, session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    _rw_bank(session)
    sid, csrf = consented_student(client, mail)
    monkeypatch.setattr(spot_trap, "has_active_mock", lambda db, student_id: True)
    assert _start(client, sid, csrf).status_code == 409


@pytest.mark.usefixtures("draft_traps")
def test_without_reviewed_trap_pages_the_game_is_not_offered(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _rw_bank(session)
    sid, csrf = consented_student(client, mail)
    assert _start(client, sid, csrf).status_code == 404


@pytest.mark.usefixtures("private_testing")
def test_consent_is_needed(client: TestClient, mail: FakeEmailSender, session: Session) -> None:
    _rw_bank(session)
    sid, csrf = consented_student(client, mail, confirm=False)
    assert _start(client, sid, csrf).status_code == 403


@pytest.mark.usefixtures("private_testing")
def test_traps_that_catch_me_counts_practice_misses(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _rw_bank(session)
    sid, csrf = consented_student(client, mail)
    pset = new_set(client, sid, csrf, section="reading_writing", count=5)
    caught: dict[str, int] = {}
    for item in pset["items"]:  # type: ignore[attr-defined]
        pos = item["position"]
        key, raw = session.execute(text(
            "select v.content->>'correct_answer', v.content->'distractor_traps' "
            "from assessment_practice_items i join question_bank_question_versions v "
            "on v.id = i.question_version_id where i.practice_set_id = :s and i.position = :p"),
            {"s": pset["id"], "p": pos}).one()
        wrong = next(x for x in "ABCD" if x != key)
        caught[raw[wrong]] = caught.get(raw[wrong], 0) + 1
        client.put(f"/api/v1/practice-sets/{pset['id']}/items/{pos}", json={"answer": wrong},
                   headers=csrf)
    mine = client.get(f"/api/v1/students/{sid}/traps").json()
    got = {t["code"]: t["caught"] for t in mine["traps"] if t["caught"]}
    assert got == caught and mine["misses_with_traps"] == 5
    for row in mine["traps"]:
        assert row["offered"] >= row["caught"] and row["name"]
    assert all(caught[c] >= mine["min_caught"] for c in mine["top"])


def _answer_first(client: TestClient, session: Session, sid: str, csrf: dict[str, str],
                  right: bool, **sel: object) -> tuple[str, str | None]:
    pset = new_set(client, sid, csrf, key=f"card-{right}-{sel}", count=1, **sel)
    key, raw, kind = session.execute(text(
        "select v.content->>'correct_answer', v.content->'distractor_traps', v.answer_type "
        "from assessment_practice_items i join question_bank_question_versions v "
        "on v.id = i.question_version_id where i.practice_set_id = :s and i.position = 1"),
        {"s": pset["id"]}).one()
    url = f"/api/v1/practice-sets/{pset['id']}/items/1/safety-card"
    assert client.get(url).json() == {"kind": None, "card": None}  # nothing before answering
    others = "ABCD" if kind == "multiple_choice" else ["0.123", "0.456"]
    pick = key if right else next(x for x in others if x != key)
    r = client.put(f"/api/v1/practice-sets/{pset['id']}/items/1", json={"answer": pick},
                   headers=csrf)
    assert r.status_code == 200 and r.json()["correct"] is right, r.text
    return url, (raw or {}).get(pick)


@pytest.mark.usefixtures("private_testing")
def test_a_miss_shows_the_safety_card_for_the_chosen_trap(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _rw_bank(session)
    sid, csrf = consented_student(client, mail)
    url, code = _answer_first(client, session, sid, csrf, right=False)
    got = client.get(url).json()
    assert got["kind"] == "trap" and got["card"]["code"] == code
    assert got["card"]["checklist"] and got["card"]["quick_check"]
    url, _ = _answer_first(client, session, sid, csrf, right=True)
    assert client.get(url).json() == {"kind": None, "card": None}


@pytest.mark.usefixtures("private_testing")
def test_a_math_miss_shows_its_trap_or_the_math_routine_and_others_cannot_see_it(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    from tests.test_practice import _bank
    _bank(session)
    sid, csrf = consented_student(client, mail)
    url, code = _answer_first(client, session, sid, csrf, right=False, section="math")
    got = client.get(url).json()
    if code:  # a tagged multiple-choice item: the card for the Math trap the student chose
        assert got["kind"] == "trap" and got["card"]["code"] == code and code.startswith("m-")
    else:  # a typed answer has no options, so no trap: the Math safe-answer routine
        assert got["kind"] == "routine" and got["card"]["code"] == "math-routine"
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    sign_in(client, "b@example.com")
    assert client.get(url).status_code == 404


@pytest.mark.usefixtures("draft_traps")
def test_no_card_while_trap_pages_are_unreviewed(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _rw_bank(session)
    sid, csrf = consented_student(client, mail)
    url, _ = _answer_first(client, session, sid, csrf, right=False)
    assert client.get(url).json() == {"kind": None, "card": None}


@pytest.mark.usefixtures("private_testing")
def test_no_card_while_a_mock_is_open(
    client: TestClient, mail: FakeEmailSender, session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.modules.learn import traps_api
    _rw_bank(session)
    sid, csrf = consented_student(client, mail)
    url, _ = _answer_first(client, session, sid, csrf, right=False)
    monkeypatch.setattr(traps_api, "has_active_mock", lambda db, student_id: True)
    assert client.get(url).json() == {"kind": None, "card": None}
