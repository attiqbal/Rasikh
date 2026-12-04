"""Study plans: the templates are complete, scheduling is deterministic, enrolment is a paid,
owned, idempotent action, and focus days pick weak skills by rule (never by an AI)."""

import json
from collections.abc import Iterator
from dataclasses import replace
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.main import app
from app.modules.study_planner import templates
from tests.test_practice import consented_student

PLANS = {"sprint": (30, 4), "prep": (91, 5), "mastery": (182, 7)}


def _settings(**kw: object) -> Iterator[None]:
    s = Settings(serve_unreviewed_items=True, **kw)  # type: ignore[arg-type]
    app.dependency_overrides[get_settings] = lambda: s
    yield
    app.dependency_overrides.pop(get_settings, None)


@pytest.fixture
def plans_on() -> Iterator[None]:
    yield from _settings(study_plan_access="all")


@pytest.fixture
def plans_off() -> Iterator[None]:
    yield from _settings(study_plan_access="off")


# ---------------------------------------------------------------- templates
@pytest.mark.parametrize("plan_id", PLANS)
def test_every_plan_covers_all_skills_videos_and_mocks(plan_id: str) -> None:
    plan = templates.get(plan_id)
    assert plan is not None
    days, mocks = PLANS[plan_id]
    assert plan.days == days and [d["day"] for d in plan.all_days()] == list(range(1, days + 1))
    tasks = [t for d in plan.all_days() for t in d["tasks"]]
    assert {t["ref"] for t in tasks if t["type"] == "video"} == set(templates.video_catalogue())
    skills = json.loads((templates.PLAN_DIR.parent / "blueprint/skills.json").read_text())["skills"]
    practised = {t["skill_id"] for t in tasks if t["type"] == "practice"}
    assert practised == {s["skill_id"] for s in skills}
    assert sum(t["type"] == "mock" for t in tasks) == mocks == plan.raw["mocks"]
    # each mock is reviewed afterwards
    assert sum(t["type"] == "mock_review" for t in tasks) == mocks
    # Released on Atif's approval of 2026-12-03, with the approval recorded on the plan.
    assert plan.raw["status"] == "approved"
    assert plan.raw["review_method"].startswith("owner-release-v1")


def test_validation_rejects_gaps_unknown_videos_and_duplicate_keys() -> None:
    labels, skills = {"V1"}, {"S1"}
    good = {"plan_id": "p", "version": 1, "title": "t", "days": 2, "status": "draft",
            "weeks": [{"week": 1, "skills": [], "days": [
                {"day": 1, "kind": "learn",
                 "tasks": [{"key": "d001-1", "type": "video", "ref": "V1"}]},
                {"day": 2, "kind": "rest", "tasks": []}]}]}
    assert templates.validate(good, labels, skills).days == 2
    gap = json.loads(json.dumps(good))
    gap["weeks"][0]["days"][1]["day"] = 3
    bad_video = json.loads(json.dumps(good))
    bad_video["weeks"][0]["days"][0]["tasks"][0]["ref"] = "NOPE"
    dup = json.loads(json.dumps(good))
    dup["weeks"][0]["days"][1]["tasks"] = [{"key": "d001-1", "type": "flashcards"}]
    for raw in (gap, bad_video, dup):
        with pytest.raises(templates.PlanError):
            templates.validate(raw, labels, skills)


def test_calendar_placement_is_deterministic() -> None:
    start = date(2026, 11, 2)
    assert templates.day_number(start, start) == 1
    assert templates.day_number(start, start - timedelta(days=1)) == 0
    assert templates.date_of(start, 30) == date(2026, 12, 1)


# ---------------------------------------------------------------- API
@pytest.mark.usefixtures("plans_off")
def test_catalogue_and_preview_are_open_but_enrolling_needs_the_package(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    cat = client.get("/api/v1/study-plans").json()
    assert [p["plan_id"] for p in cat["plans"]] == list(PLANS)
    assert not any(p["unreviewed"] for p in cat["plans"])
    prev = client.get("/api/v1/study-plans/prep").json()
    assert len(prev["preview_days"]) == templates.PREVIEW_DAYS and len(prev["outline"]) == 13
    r = client.post(f"/api/v1/students/{sid}/study-plan", json={"plan_id": "prep"},
                    headers=csrf)
    assert r.status_code == 402
    assert client.get(f"/api/v1/students/{sid}/study-plan").json() == {"enrolled": False}


def test_drafts_are_hidden_unless_unreviewed_content_is_allowed(
    client: TestClient, mail: FakeEmailSender, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The committed plans are released; a draft copy of them must stay hidden.
    drafts = tuple(replace(p, status="draft", raw={**p.raw, "status": "draft"})
                   for p in templates.load_all())
    monkeypatch.setattr(templates, "load_all", lambda exam=templates.DEFAULT_EXAM: drafts)
    consented_student(client, mail)
    assert client.get("/api/v1/study-plans").json()["plans"] == []
    assert client.get("/api/v1/study-plans/prep").status_code == 404


@pytest.mark.usefixtures("plans_on")
def test_enrol_is_idempotent_and_today_shows_day_one(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    url = f"/api/v1/students/{sid}/study-plan"
    r = client.post(url, json={"plan_id": "sprint"}, headers=csrf)
    assert r.status_code == 201, r.text
    again = client.post(url, json={"plan_id": "sprint"}, headers=csrf)
    assert again.status_code == 200 and again.json()["start_date"] == r.json()["start_date"]
    other = client.post(url, json={"plan_id": "prep"}, headers=csrf)
    assert other.status_code == 409
    state = client.get(url).json()
    assert (state["status"], state["day"], state["schedule_version"]) == (
        "in_progress", 1, "plan-schedule-v1")
    assert state["today"]["kind"] == "mock" and state["catch_up"] is None
    assert state["progress"]["done"] == 0 and state["progress"]["total"] == 160


@pytest.mark.usefixtures("plans_on")
def test_marking_a_task_is_idempotent_and_reversible(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    url = f"/api/v1/students/{sid}/study-plan"
    client.post(url, json={"plan_id": "sprint"}, headers=csrf)
    key = client.get(url).json()["today"]["tasks"][0]["key"]
    for _ in range(2):
        r = client.put(f"{url}/tasks/{key}", json={"done": True}, headers=csrf)
        assert r.status_code == 200
    assert client.get(url).json()["progress"]["done"] == 1
    client.put(f"{url}/tasks/{key}", json={"done": False}, headers=csrf)
    assert client.get(url).json()["progress"]["done"] == 0
    assert client.put(f"{url}/tasks/d999-1", json={"done": True}, headers=csrf).status_code == 404


@pytest.mark.usefixtures("plans_on")
def test_a_future_start_is_not_started_and_dates_are_checked(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    url = f"/api/v1/students/{sid}/study-plan"
    today = date.today()
    late = (today + timedelta(days=90)).isoformat()
    assert client.post(url, json={"plan_id": "prep", "start_date": late},
                       headers=csrf).status_code == 409
    start = (today + timedelta(days=3)).isoformat()
    bad_test = (today + timedelta(days=1)).isoformat()
    assert client.post(url, json={"plan_id": "prep", "start_date": start,
                                  "test_date": bad_test}, headers=csrf).status_code == 409
    r = client.post(url, json={"plan_id": "prep", "start_date": start}, headers=csrf)
    assert r.json()["status"] == "not_started" and r.json()["today"] is None


@pytest.mark.usefixtures("plans_on")
def test_week_view_resolves_focus_days_to_the_weakest_skills(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    url = f"/api/v1/students/{sid}/study-plan"
    client.post(url, json={"plan_id": "sprint"}, headers=csrf)
    week = client.get(f"{url}/weeks/5").json()
    focus = [t for d in week["days"] for t in d["tasks"] if t["type"] == "focus"]
    assert focus, "the last week of the crash course has focus days"
    # no answers yet: every skill is not_started, so the rule falls back to skill-id order
    assert [s["skill_id"] for s in focus[0]["skills"]] == ["MATH-ADV-01", "MATH-ADV-02",
                                                          "MATH-ADV-03"]
    assert client.get(f"{url}/weeks/6").status_code == 404


@pytest.mark.usefixtures("plans_on")
def test_another_family_cannot_see_or_change_the_plan(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    url = f"/api/v1/students/{sid}/study-plan"
    client.post(url, json={"plan_id": "sprint"}, headers=csrf)
    client.cookies.clear()
    _, csrf2 = consented_student(client, mail, email="other@example.com")
    assert client.get(url).status_code == 404
    assert client.post(url, json={"plan_id": "sprint"}, headers=csrf2).status_code == 404
    assert client.put(f"{url}/tasks/d001-1", json={"done": True},
                      headers=csrf2).status_code == 404
    assert client.post(f"{url}/end", headers=csrf2).status_code == 404


@pytest.mark.usefixtures("plans_on")
def test_a_plan_needs_guardian_consent_and_can_be_ended(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail, confirm=False)
    url = f"/api/v1/students/{sid}/study-plan"
    assert client.post(url, json={"plan_id": "sprint"}, headers=csrf).status_code == 403


@pytest.mark.usefixtures("plans_on")
def test_ending_a_plan_lets_the_student_switch(client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail)
    url = f"/api/v1/students/{sid}/study-plan"
    client.post(url, json={"plan_id": "sprint"}, headers=csrf)
    assert client.post(f"{url}/end", headers=csrf).json() == {"enrolled": False}
    assert client.post(url, json={"plan_id": "prep"}, headers=csrf).status_code == 201


# ---------------------------------------------------------------- other courses (GRE, GMAT)
COURSES = ("gre", "gmat")


@pytest.mark.parametrize("exam", COURSES)
@pytest.mark.parametrize("plan_id", PLANS)
def test_course_plans_teach_every_skill_and_check_every_unit(exam: str, plan_id: str) -> None:
    from app.modules.curriculum import learning_path

    plan = templates.get(plan_id, exam)
    assert plan is not None and plan.exam == exam
    days, mocks = PLANS[plan_id]
    assert plan.days == days and [d["day"] for d in plan.all_days()] == list(range(1, days + 1))
    tasks = [t for d in plan.all_days() for t in d["tasks"]]
    skills = {s["skill_id"] for s in json.loads(
        (templates.plan_dir(exam).parent / "blueprint/skills.json").read_text())["skills"]}
    essay = learning_path.essay_skills(exam)
    assert {t["skill_id"] for t in tasks if t["type"] == "reading"} == skills  # a lesson each
    assert {t["skill_id"] for t in tasks if t["type"] == "practice" and "skill_id" in t} == (
        skills - essay)
    assert {t["skill_id"] for t in tasks if t["type"] == "essay"} == set(essay)
    checks = [t["unit_id"] for t in tasks if t["type"] == "unit_check"]
    assert sorted(checks) == sorted(u.unit_id for u in learning_path.units(exam) if u.check)
    assert not any(t["type"] in ("video", "spot_trap") for t in tasks)  # lessons carry the teaching
    assert sum(t["type"] == "mock" for t in tasks) == mocks == plan.raw["mocks"]
    assert sum(t["type"] == "mock_review" for t in tasks) == mocks
    assert plan.all_days()[0]["kind"] == "mock"  # every plan starts with the diagnostic mock
    # the same tier ids in every course: one package covers the plan of the course you study
    assert [p.plan_id for p in templates.load_all(exam)] == ["sprint", "prep", "mastery"]


def test_committed_course_plans_match_their_generator() -> None:
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    r = subprocess.run(  # noqa: S603 - fixed arguments, our own script
        [sys.executable, str(root / "scripts/plans/build_course_plans.py"), "--check"],
        capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr


@pytest.mark.usefixtures("plans_on")
def test_a_student_can_follow_one_plan_per_course(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, csrf = consented_student(client, mail)
    url = f"/api/v1/students/{sid}/study-plan"
    assert [p["exam"] for p in client.get("/api/v1/study-plans?exam=gre").json()["plans"]] == (
        ["gre"] * 3)
    assert client.get("/api/v1/study-plans/prep?exam=gmat").json()["exam"] == "gmat"
    assert client.post(url, json={"plan_id": "sprint"}, headers=csrf).status_code == 201
    r = client.post(url, json={"plan_id": "prep", "exam": "gre"}, headers=csrf)
    assert r.status_code == 201, r.text
    assert r.json()["exam"] == "gre" and r.json()["plan_id"] == "prep"
    # each course keeps its own plan, tasks and progress
    assert client.get(url).json()["plan_id"] == "sprint"
    gre = client.get(f"{url}?exam=gre").json()
    assert gre["plan_id"] == "prep" and gre["today"]["kind"] == "mock"
    key = gre["today"]["tasks"][0]["key"]
    assert client.put(f"{url}/tasks/{key}?exam=gre", json={"done": True},
                      headers=csrf).status_code == 200
    assert client.get(f"{url}?exam=gre").json()["progress"]["done"] == 1
    assert client.get(url).json()["progress"]["done"] == 0
    # a second GRE plan is refused until the first is ended; ending it leaves the SAT plan alone
    assert client.post(url, json={"plan_id": "sprint", "exam": "gre"},
                       headers=csrf).status_code == 409
    assert client.post(f"{url}/end?exam=gre", headers=csrf).json() == {"enrolled": False}
    assert client.get(f"{url}?exam=gre").json() == {"enrolled": False}
    assert client.get(url).json()["plan_id"] == "sprint"
    # focus days pick from the course's own skills and never the essay, which has no questions
    client.post(url, json={"plan_id": "prep", "exam": "gre"}, headers=csrf)
    focus = [t for w in range(1, 14)
             for d in client.get(f"{url}/weeks/{w}?exam=gre").json()["days"]
             for t in d["tasks"] if t["type"] == "focus"]
    assert focus and all(s["skill_id"].startswith("GRE-") and s["skill_id"] != "GRE-AW-01"
                         for t in focus for s in t["skills"])
    for bad in ("cfa-l1", "nope"):  # planned or unknown courses have no plans
        assert client.get(f"/api/v1/study-plans?exam={bad}").status_code == 404
        assert client.get(f"{url}?exam={bad}").status_code == 404
