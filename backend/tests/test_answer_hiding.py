"""Answer hiding across every student-facing view (audit 2026-10-31).

Before a student answers, no response may carry the key or anything that gives it away:
accepted answers, explanation, distractor rationales, solution steps, stored hints, evidence
spans, distractor trap codes or validation data. These tests use items that actually carry each
of those fields, so a missing filter cannot pass by accident.
"""

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.question_bank.importer import DEFAULT_DIR, import_items, load_dir
from app.modules.question_bank.models import QuestionVersion
from app.modules.question_bank.service import public_view
from tests.test_practice import consented_student

SECRETS = ("correct_answer", "accepted_answers", "explanation", "distractor_rationales",
           "solution_steps", "hints", "evidence_span", "distractor_traps", "validation_results",
           "key_verified_by", "provenance", "author")
SKILLS = ("MATH-ALG-01", "RW-SEC-01", "RW-IAI-04")  # hints+steps, trap codes, evidence spans


def _leaks(payload: Any) -> list[str]:
    text = json.dumps(payload)
    return [f for f in SECRETS if f'"{f}"' in text]


def test_public_view_of_every_bank_item_hides_every_secret_field() -> None:
    for item in load_dir(DEFAULT_DIR):
        qv = QuestionVersion(question_id=item["question_id"], version=item["version"],
                             status="published", answer_type=item["answer_type"], content=item)
        view = public_view(qv)
        assert not _leaks(view), (item["question_id"], _leaks(view))


@pytest.fixture
def mixed_bank(session: Session) -> None:
    chosen = []
    for skill in SKILLS:
        items = [i for i in load_dir(DEFAULT_DIR) if i["skill_id"] == skill]
        if skill == "RW-IAI-04":
            items = [i for i in items if "evidence_span" in i]
        elif skill == "RW-SEC-01":
            items = [i for i in items if "distractor_traps" in i]
        else:
            items = [i for i in items if "hints" in i and "solution_steps" in i]
        assert items, skill
        chosen += items[:12]
    for item in chosen:
        item["status"] = "published"
    import_items(session, chosen)


@pytest.mark.usefixtures("mixed_bank")
@pytest.mark.parametrize("skill", SKILLS)
def test_practice_views_hide_secrets_until_the_answer_is_in(
    client: TestClient, mail: FakeEmailSender, skill: str
) -> None:
    sid, csrf = consented_student(client, mail)
    r = client.post(f"/api/v1/students/{sid}/practice-sets", json={"skill_id": skill, "count": 3},
                    headers={"Idempotency-Key": f"hide-{skill}", **csrf})
    assert r.status_code == 201, r.text
    pset = r.json()
    assert not _leaks(pset)
    got = client.get(f"/api/v1/practice-sets/{pset['id']}").json()
    assert not _leaks(got)
    card = client.get(f"/api/v1/practice-sets/{pset['id']}/items/1/safety-card").json()
    assert card == {"kind": None, "card": None}
    for level in (1, 2, 3):
        hint = client.get(f"/api/v1/practice-sets/{pset['id']}/items/1/hint?level={level}")
        assert hint.status_code == 200 and not _leaks(hint.json())
    # after answering, feedback for that item is released (and only then)
    mc = pset["items"][0]["question"]["answer_type"] == "multiple_choice"
    saved = client.put(f"/api/v1/practice-sets/{pset['id']}/items/1",
                       json={"answer": "A" if mc else "1"},
                       headers={"Idempotency-Key": f"ans-{skill}", **csrf})
    assert saved.status_code == 200, saved.text
    assert "correct_answer" in json.dumps(saved.json())
    rest = client.get(f"/api/v1/practice-sets/{pset['id']}").json()["items"][1:]
    assert not _leaks(rest)
