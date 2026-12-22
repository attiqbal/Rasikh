"""Regressions found by the 22 December audit: things that were built and tested on their own
but failed, or were never switched on, in the running product."""

import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.email import FakeEmailSender
from app.modules.comms.models import WeeklyMessage
from app.modules.evidence_pack import pack, sections
from app.modules.privacy import api as privacy_api
from app.modules.standards import importer
from app.privacy import job
from tests.test_schools import API, World, login, world

__all__ = ["world"]
DEPLOY = Path(__file__).resolve().parents[2] / "deploy"
LOGIN = "/api/v1/auth/login"


# ---- a whole school signs in from one address -------------------------------------------------

def test_a_whole_school_can_sign_in_from_one_network(client: TestClient, world: World) -> None:
    p = world.pupils_a1
    for i in range(3 * 9):  # each pupil stays under their own limit of 10
        who = p[i % 3]
        r = client.post(f"{API}/pupil-sign-in",
                        json={"username": who["username"], "secret": who["secret"]})
        assert r.status_code == 200, f"sign-in {i + 1}: {r.text}"
    more = world.pupils_b1
    for i in range(2 * 9):  # past the old limit of 30 for one address
        who = more[i % 2]
        assert client.post(f"{API}/pupil-sign-in", json={
            "username": who["username"], "secret": who["secret"]}).status_code == 200


def test_wrong_guesses_from_one_network_are_still_stopped(
        client: TestClient, world: World) -> None:
    codes = [client.post(LOGIN, json={"email": f"nobody{i}@example.com",
                                      "password": "wrong wrong wrong"}).status_code
             for i in range(32)]
    assert codes[:30] == [401] * 30 and codes[30:] == [429, 429]
    # ... and the block covers right passwords too, so a guesser learns nothing by carrying on.
    r = client.post(LOGIN, json={"email": "staff@rasikh.example.com",
                                 "password": "correct horse battery staple"})
    assert r.status_code == 429 and r.headers["Retry-After"] == "900"


def test_one_username_is_still_limited(client: TestClient, world: World) -> None:
    who = world.pupils_a1[0]
    codes = [client.post(f"{API}/pupil-sign-in", json={
        "username": who["username"], "secret": "wrong-one"}).status_code for _ in range(11)]
    assert codes == [403] * 10 + [429]


def test_a_class_can_join_with_a_code_from_one_network(client: TestClient, world: World) -> None:
    codes = [client.post(f"{API}/join", json={"code": "ZZZZZZZZ", "display_name": f"P {i}"}
                         ).status_code for i in range(31)]
    assert codes[:30] == [403] * 30 and codes[30] == 429


# ---- an authority's own staff can open their home page ----------------------------------------

@pytest.mark.parametrize("email", ["ministry@gov.example.com", "region@gov.example.com"])
def test_authority_staff_can_load_who_they_are(client: TestClient, world: World,
                                               email: str) -> None:
    login(client, email)
    r = client.get(f"{API}/me")
    assert r.status_code == 200, r.text
    assert r.json()["experience"]["quiet_hours"]["for"] == "adult"


def test_authority_staff_get_the_settings_of_their_authority(
        client: TestClient, world: World) -> None:
    h = login(client, "ministry@gov.example.com")
    r = client.put(f"{API}/settings/nation/{world.nation}/experience.large_type_max_grade",
                   headers=h, json={"value": 1})
    assert r.status_code == 200, r.text
    assert client.get(f"{API}/me").json()["experience"]["large_type_max_grade"] == 1


# ---- jobs that were never run -----------------------------------------------------------------

def test_the_nightly_job_runs_every_modules_deletion(session: Session) -> None:
    out = job.run(session, FakeEmailSender(), Settings())
    assert out["failed"] == []
    assert out["copilot_logs_deleted"] == {
        "tutor_turns": 0, "tutor_sessions": 0, "lesson_questions": 0}
    assert out["welfare_cases_deleted"] == 0 and out["lti_login_states_deleted"] == 0


def test_the_server_installs_the_family_message_job_and_loads_the_standards() -> None:
    jobs = (DEPLOY / "install-jobs.sh").read_text()
    assert "family-messages.sh" in jobs and "*/15 * * * *" in jobs
    assert "app.modules.standards.importer --all" in (DEPLOY / "deploy.sh").read_text()


def test_every_shipped_standards_file_is_loaded_by_a_deploy(session: Session) -> None:
    files = importer.shipped()
    names = {f.name for f in files}
    assert {"qa-arabic-moehe-2018.json", "qa-islamic-moehe-2012.json",
            "qa-maths-moehe-2018.json"} <= names
    assert all(importer.import_file(session, f).framework_code for f in files)
    assert not any(importer.import_file(session, f).changed for f in files)  # safe every deploy


# ---- nothing claims more than is true ---------------------------------------------------------

@pytest.mark.parametrize(("region", "status", "words"), [
    ("", "todo", "not been confirmed"), ("eu-west-2", "todo", "Outside Qatar"),
    ("me-central1", "ok", "Qatar (Google Cloud me-central1)")])
def test_storage_in_qatar_is_only_claimed_when_the_operator_says_so(
        client: TestClient, world: World, monkeypatch: pytest.MonkeyPatch,
        region: str, status: str, words: str) -> None:
    monkeypatch.setattr(privacy_api, "get_settings", lambda: Settings(data_region=region))
    login(client, "leader@a.example.com")
    r = client.get(f"/api/v1/privacy/schools/{world.a}/status")
    assert r.status_code == 200, r.text
    check = next(c for c in r.json()["checks"] if c["key"] == "storage_in_qatar")
    assert check["status"] == status and words in check["detail"]["en"]


def test_an_empty_school_holds_evidence_for_no_criterion(
        client: TestClient, world: World) -> None:
    login(client, "leader@a.example.com")
    r = client.get(f"/api/v1/evidence/orgs/{world.a}/tracker?school_year=2026")
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["criteria_count"] == 16 and len(out["gaps"]) == 16
    assert set(out["connected_sections"].values()) == {"connected"}


def test_weekly_family_messages_become_evidence_once_sent(
        session: Session, client: TestClient, world: World) -> None:
    provider = sections.providers()["b5.parent_messages"]
    org = uuid.UUID(world.a)
    assert provider.build(session, org, 2026, 2)["has_evidence"] is False
    now = datetime(2026, 10, 8, tzinfo=UTC)
    for p in world.pupils_a1:
        session.add(WeeklyMessage(
            organisation_id=org, class_id=uuid.UUID(world.class_a1),
            pupil_id=uuid.UUID(p["pupil_id"]), subject="arabic", week_start=date(2026, 10, 4),
            status="sent", method_version="t", worked_on=[], next_steps=[],
            approved_at=now, sent_at=now + timedelta(hours=1)))
    session.flush()
    out = provider.build(session, org, 2026, 2)
    assert out["has_evidence"] and out["messages_sent"] == 3 and out["reached_a_parent"] == 0
    assert provider.build(session, org, 2026, 10)["hidden"] == "too_few_pupils"
    assert provider.build(session, uuid.UUID(world.b), 2026, 2)["has_evidence"] is False


@pytest.mark.parametrize(("key", "empty", "full"), [
    ("coverage", [{"grades": [{"standards_with_results": 0, "standards_in_grade": 40}]}],
     [{"grades": [{"standards_with_results": 2, "standards_in_grade": 40}]}]),
    ("support_loop", {"support_plans": {"level_1": 0}, "by_period": []},
     {"support_plans": {"level_1": 1}, "by_period": []}),
    ("parent_reports", {"setting": "each_period", "periods_with_reports": 0},
     {"setting": "each_period", "periods_with_reports": 1}),
    ("self_review_actions", {"criteria_with_actions": 0}, {"criteria_with_actions": 1})])
def test_an_empty_section_is_a_gap_not_evidence(key: str, empty: Any, full: Any) -> None:
    assert not pack.holds_evidence(key, empty) and pack.holds_evidence(key, full)


