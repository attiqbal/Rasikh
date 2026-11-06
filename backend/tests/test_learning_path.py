"""Learning path: each skill taught once, server-sized unit checks, video progress."""

from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.assessment.models import PracticeItem, PracticeSet
from app.modules.curriculum import learning_path, videos
from app.modules.learn import skills
from app.modules.question_bank.models import Question, QuestionVersion
from tests.test_practice import bank, consented_student, new_set  # noqa: F401


def test_every_skill_is_taught_once_and_every_video_label_exists() -> None:
    known = {s.skill_id for s in skills.catalogue()}
    taught = [s for u in learning_path.units() for s in u.skills]
    assert sorted(taught) == sorted(known)  # each skill in exactly one unit
    labels = {v.label for v in videos.catalogue()}
    raw = learning_path.raw()
    assert all(lbl in labels for lbl in raw["start"]["videos"])
    used = [b for u in learning_path.units() for b in u.basics]
    assert all(b in labels for b in used) and len(used) == len(set(used))
    by_label = {v.label: v for v in videos.catalogue()}
    assert all(by_label[b].skill_id is None for b in used)
    ids = [u.unit_id for u in learning_path.units()]
    assert len(ids) == len(set(ids))
    assert [s["id"] for s in raw["subjects"]] == ["math", "reading_writing", "test_day"]


def test_unit_check_size_is_fixed_by_code() -> None:
    sizes = {u.unit_id: learning_path.unit_check_plan(u) for u in learning_path.units()}
    for unit_id, plan in sizes.items():
        u = learning_path.unit(unit_id)
        assert u is not None
        if not u.skills:
            assert plan == []
            continue
        total = sum(n for _, n in plan)
        assert [s for s, _ in plan] == list(u.skills)
        assert all(n >= 2 for _, n in plan) and 10 <= total <= 20
    assert learning_path.unit_check_plan(learning_path.unit("M1")) == [  # type: ignore[arg-type]
        ("MATH-PSD-01", 5), ("MATH-PSD-02", 5)]


@pytest.mark.usefixtures("bank")
def test_a_unit_check_draws_only_from_the_unit_skills(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail)
    # the client's skill and count are ignored: the learning path decides
    pset = new_set(client, sid, csrf, unit_id="RW1", skill_id="MATH-ALG-01", count=20)
    row = session.get(PracticeSet, UUID(str(pset["id"])))
    assert row is not None
    assert row.selection["unit_id"] == "RW1"
    assert row.selection["unit_check"] == learning_path.UNIT_CHECK_VERSION
    assert row.selection["path_version"] == learning_path.version()
    picked = set(session.scalars(
        select(Question.skill_id)
        .join(QuestionVersion, QuestionVersion.question_id == Question.id)
        .join(PracticeItem, PracticeItem.question_version_id == QuestionVersion.id)
        .where(PracticeItem.practice_set_id == row.id)))
    # the test bank only holds RW-SEC-01 of this unit's skills
    assert picked == {"RW-SEC-01"}
    items = pset["items"]
    assert isinstance(items, list) and len(items) == dict(
        learning_path.unit_check_plan(learning_path.unit("RW1")))["RW-SEC-01"]  # type: ignore[arg-type]
    for bad in ("T1", "NOPE"):  # a unit with no skills has no check; unknown units 404
        r = client.post(f"/api/v1/students/{sid}/practice-sets", json={"unit_id": bad},
                        headers={"Idempotency-Key": f"unit-check-{bad}", **csrf})
        assert r.status_code == 404


@pytest.mark.usefixtures("bank")
def test_video_progress_only_moves_forward_and_shows_on_lessons(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    v = videos.for_skill("MATH-ALG-01")[0]
    url = f"/api/v1/students/{sid}/videos/{v.label}/progress"
    r = client.put(url, json={"seconds": 30}, headers=csrf)
    assert r.json() == {"seconds_watched": 30, "completed": False}
    # an old tab sending less, or a retry, never moves it back; seconds are capped at the length
    assert client.put(url, json={"seconds": 5}, headers=csrf).json()["seconds_watched"] == 30
    r = client.put(url, json={"seconds": 20000, "completed": True}, headers=csrf)
    assert r.json() == {"seconds_watched": v.seconds, "completed": True}
    assert client.put(url, json={"seconds": 0}, headers=csrf).json()["completed"] is True
    listed = client.get(f"/api/v1/students/{sid}/lessons").json()
    alg = next(x for x in listed["lessons"] if x["skill_id"] == "MATH-ALG-01")
    assert alg["videos_watched"] == 1
    assert all(x["watched"] is False for x in listed["orientation"])
    detail = client.get(f"/api/v1/students/{sid}/lessons/{alg['lesson_id']}").json()
    first = detail["videos"][0]
    assert first["label"] == v.label and first["watched"] and first["seconds_watched"] == v.seconds
    unknown = client.put(f"/api/v1/students/{sid}/videos/NOPE/progress", json={"seconds": 1},
                         headers=csrf)
    assert unknown.status_code == 404


@pytest.mark.usefixtures("bank")
def test_video_progress_is_owned_and_needs_consent(
    client: TestClient, mail: FakeEmailSender
) -> None:
    label = videos.for_skill("MATH-ALG-01")[0].label
    sid, csrf = consented_student(client, mail, "a@example.com", confirm=False)
    r = client.put(f"/api/v1/students/{sid}/videos/{label}/progress", json={"seconds": 1},
                   headers=csrf)
    assert r.status_code == 403
    _other, csrf_b = consented_student(client, mail, "b@example.com")
    r = client.put(f"/api/v1/students/{sid}/videos/{label}/progress", json={"seconds": 1},
                   headers=csrf_b)
    assert r.status_code == 404
