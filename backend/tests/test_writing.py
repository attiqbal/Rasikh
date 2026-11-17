"""The GRE essay task: prompts are served per course to the student's own account, drafts stay
hidden unless a private test allows them, and nothing about the essay is stored."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.main import app
from app.modules.learn import writing
from tests.test_practice import consented_student


@pytest.fixture
def private_test() -> Iterator[None]:
    s = Settings(serve_unreviewed_items=True)
    app.dependency_overrides[get_settings] = lambda: s
    yield
    app.dependency_overrides.pop(get_settings, None)


def test_prompts_are_complete_and_drafts_are_hidden_at_launch() -> None:
    task = writing.task(Settings(serve_unreviewed_items=True), "gre")
    assert task is not None and task["minutes"] == 30 and task["task"] == "Analyze an Issue"
    assert len(task["prompts"]) == 20 and len({p["prompt_id"] for p in task["prompts"]}) == 20
    assert all(p["claim"] and p["instruction"].startswith("Write a response")
               for p in task["prompts"])
    assert len(task["self_check"]) >= 6
    # with the launch setting only released prompts are served, none of them labelled unreviewed
    public = writing.task(Settings(serve_unreviewed_items=False), "gre")
    assert public is not None and not any(p["unreviewed"] for p in public["prompts"])
    assert len(public["prompts"]) == sum(not p["unreviewed"] for p in task["prompts"])
    assert writing.task(Settings(), "sat") is None  # the SAT has no essay


@pytest.mark.usefixtures("private_test")
def test_writing_task_is_for_the_students_own_account(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, _ = consented_student(client, mail)
    r = client.get(f"/api/v1/students/{sid}/writing?exam=gre")
    assert r.status_code == 200 and len(r.json()["prompts"]) == 20
    assert client.get(f"/api/v1/students/{sid}/writing?exam=sat").status_code == 404
    assert client.get(f"/api/v1/students/{sid}/writing?exam=nope").status_code == 404
    client.cookies.clear()
    consented_student(client, mail, email="other@example.com")
    assert client.get(f"/api/v1/students/{sid}/writing?exam=gre").status_code == 404
