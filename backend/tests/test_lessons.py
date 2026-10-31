"""Lessons: file validation, draft gating, ownership, forward-only progress."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.main import app
from app.modules.learn import lessons, skills
from tests.test_accounts import sign_in, signup
from tests.test_practice import consented_student


@pytest.fixture
def private_test() -> Iterator[None]:
    settings = Settings(serve_unreviewed_items=True)
    app.dependency_overrides[get_settings] = lambda: settings
    yield
    app.dependency_overrides.pop(get_settings, None)


def test_every_lesson_file_is_valid_and_points_at_a_real_skill() -> None:
    known = {s.skill_id for s in skills.catalogue()}
    found = lessons.load_all()
    assert found, "the lessons folder should not be empty"
    ids = [x.lesson_id for x in found]
    assert len(ids) == len(set(ids))
    for lesson in found:
        assert lesson.skill_id in known
        assert any(b["type"] == "checkpoint" for b in lesson.blocks)


def test_a_lesson_without_a_checkpoint_is_rejected() -> None:
    raw = {"lesson_id": "X", "skill_id": "RW-SEC-01", "title": "t", "summary": "s",
           "minutes": 3, "status": "draft", "version": 1,
           "blocks": [{"type": "text", "body": "hello"}]}
    with pytest.raises(lessons.LessonError):
        lessons.validate(raw)
    raw["blocks"] = [{"type": "video", "url": "x"}, {"type": "checkpoint"}]
    with pytest.raises(lessons.LessonError):
        lessons.validate(raw)


def test_draft_lessons_stay_hidden_unless_this_is_a_private_test(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, _csrf = consented_student(client, mail)
    assert client.get(f"/api/v1/students/{sid}/lessons").json() == {"lessons": []}
    first = lessons.load_all()[0].lesson_id
    assert client.get(f"/api/v1/students/{sid}/lessons/{first}").status_code == 404


@pytest.mark.usefixtures("private_test")
def test_progress_only_moves_forward(client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail)
    listed = client.get(f"/api/v1/students/{sid}/lessons").json()["lessons"]
    assert listed and all(x["unreviewed"] for x in listed)
    lid = listed[0]["lesson_id"]
    detail = client.get(f"/api/v1/students/{sid}/lessons/{lid}").json()
    assert detail["furthest_block"] == 0 and not detail["completed"] and detail["blocks"]
    url = f"/api/v1/students/{sid}/lessons/{lid}/progress"
    assert client.put(url, json={"furthest_block": 2}, headers=csrf).json()["furthest_block"] == 2
    assert client.put(url, json={"furthest_block": 1}, headers=csrf).json()["furthest_block"] == 2
    last = len(detail["blocks"]) - 1
    done = client.put(url, json={"furthest_block": last, "completed": True}, headers=csrf).json()
    assert done == {"furthest_block": last, "completed": True}
    again = client.put(url, json={"furthest_block": 0, "completed": False}, headers=csrf).json()
    assert again["completed"] is True and again["furthest_block"] == last
    mine = client.get(f"/api/v1/students/{sid}/lessons").json()["lessons"][0]
    assert mine["completed"] is True
    too_far = client.put(url, json={"furthest_block": last + 1}, headers=csrf)
    assert too_far.status_code == 422


@pytest.mark.usefixtures("private_test")
def test_another_guardian_cannot_read_or_save_progress(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    lid = lessons.load_all()[0].lesson_id
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    sign_in(client, "b@example.com")
    assert client.get(f"/api/v1/students/{sid}/lessons").status_code == 404
    assert client.get(f"/api/v1/students/{sid}/lessons/{lid}").status_code == 404
    url = f"/api/v1/students/{sid}/lessons/{lid}/progress"
    assert client.put(url, json={"furthest_block": 1}, headers=csrf).status_code in (403, 404)


@pytest.mark.usefixtures("private_test")
def test_no_progress_is_saved_before_guardian_consent(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail, confirm=False)
    lid = client.get(f"/api/v1/students/{sid}/lessons").json()["lessons"][0]["lesson_id"]
    r = client.put(f"/api/v1/students/{sid}/lessons/{lid}/progress", json={"furthest_block": 1},
                   headers=csrf)
    assert r.status_code == 403
