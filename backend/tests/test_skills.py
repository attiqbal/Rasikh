"""Skill map: mastery levels, the skill to practise next, ownership."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.learn import mastery, skills
from tests.test_accounts import sign_in, signup
from tests.test_practice import _bank, consented_student, new_set


def test_levels_follow_the_last_ten_answers() -> None:
    assert mastery.level([]) == "not_started"
    assert mastery.level([True, True, True, True]) == "building"  # too few answers
    assert mastery.level([True] * 4 + [False]) == "solid"  # 5 answers, 80%
    assert mastery.level([False] * 6 + [True] * 4) == "building"
    assert mastery.level([False] * 20 + [True] * 8 + [False] * 2) == "solid"  # last 10 only
    assert mastery.level([False] * 5 + [True] * 10) == "mastered"
    assert mastery.accuracy([True, False]) == 0.5 and mastery.accuracy([]) is None


def test_the_catalogue_lists_every_skill_once() -> None:
    ids = [s.skill_id for s in skills.catalogue()]
    assert len(ids) == len(set(ids)) >= 20


@pytest.mark.usefixtures("session")
def test_answers_move_a_skill_up_the_map(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _bank(session)
    sid, csrf = consented_student(client, mail)
    fresh = client.get(f"/api/v1/students/{sid}/skills").json()
    assert fresh["mastery_version"] == "mastery-v1"
    assert {s["level"] for s in fresh["skills"]} == {"not_started"}
    assert fresh["focus"] == fresh["skills"][0]["skill_id"]
    pset = new_set(client, sid, csrf, skill_id="RW-SEC-01", count=5)
    for pos in range(1, 6):
        key = session.execute(text(
            "select v.content->>'correct_answer' from assessment_practice_items i join "
            "question_bank_question_versions v on v.id = i.question_version_id "
            "where i.practice_set_id = :s and i.position = :p"),
            {"s": pset["id"], "p": pos}).scalar_one()
        client.put(f"/api/v1/practice-sets/{pset['id']}/items/{pos}",
                   json={"answer": key}, headers=csrf)
    got = {s["skill_id"]: s for s in client.get(f"/api/v1/students/{sid}/skills").json()["skills"]}
    assert got["RW-SEC-01"]["level"] == "solid" and got["RW-SEC-01"]["answered"] == 5
    assert got["RW-SEC-01"]["recent_accuracy"] == 1.0


def test_another_guardian_cannot_read_the_map(client: TestClient, mail: FakeEmailSender) -> None:
    sid, _csrf = consented_student(client, mail)
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    sign_in(client, "b@example.com")
    assert client.get(f"/api/v1/students/{sid}/skills").status_code == 404
