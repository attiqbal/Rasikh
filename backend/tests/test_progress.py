"""Streaks, daily goal and Daily 10."""

from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.learn import progress
from tests.test_accounts import sign_in, signup
from tests.test_practice import consented_student, new_set

TODAY = date(2026, 11, 3)


def days(*back: int) -> set[date]:
    return {TODAY - timedelta(days=n) for n in back}


def test_streak_counts_consecutive_days_ending_today() -> None:
    assert progress.streak(days(0, 1, 2), TODAY) == (3, 3)


def test_a_streak_survives_until_the_day_ends() -> None:
    assert progress.streak(days(1, 2), TODAY) == (2, 2)  # nothing yet today: still alive


def test_a_missed_day_breaks_it_and_best_is_remembered() -> None:
    assert progress.streak(days(0, 1, 3, 4, 5, 6), TODAY) == (2, 4)
    assert progress.streak(days(2, 3), TODAY) == (0, 2)
    assert progress.streak(set(), TODAY) == (0, 0)


def test_summary_has_a_week_of_dots_and_the_goal() -> None:
    out = progress.summary({TODAY: 4, TODAY - timedelta(days=1): 1},
                           datetime(2026, 11, 3, 20, 0))
    assert out["today"] == {"answered": 4, "goal": 10}
    assert [w["active"] for w in out["week"]][-2:] == [True, True]  # type: ignore[attr-defined]
    assert len(out["week"]) == 7  # type: ignore[arg-type]


@pytest.mark.usefixtures("session")
def test_answering_builds_todays_progress_and_the_daily_set_is_stable(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    from tests.test_practice import _bank
    _bank(session)
    sid, csrf = consented_student(client, mail)
    base = f"/api/v1/students/{sid}"
    assert client.get(f"{base}/progress").json()["streak"]["current"] == 0
    pset = new_set(client, sid, csrf, section="reading_writing", count=2)
    client.put(f"/api/v1/practice-sets/{pset['id']}/items/1", json={"answer": "A"}, headers=csrf)
    got = client.get(f"{base}/progress?tz=Pacific/Auckland").json()
    assert got["today"]["answered"] == 1 and got["streak"]["current"] == 1
    assert got["streak"]["active_today"] is True and got["streak_version"] == "streak-v1"
    first = client.post(f"{base}/daily-set", headers=csrf).json()
    again = client.post(f"{base}/daily-set", headers=csrf).json()
    assert first["id"] == again["id"] and len(first["items"]) == 10
    assert first["selection"]["daily"]
    assert "correct_answer" not in str(first)


def test_a_day_is_the_students_local_day(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    from tests.test_practice import _bank
    _bank(session)
    sid, csrf = consented_student(client, mail)
    pset = new_set(client, sid, csrf, section="reading_writing", count=1)
    client.put(f"/api/v1/practice-sets/{pset['id']}/items/1", json={"answer": "A"}, headers=csrf)
    session.execute(text("update assessment_practice_items set answered_at = :t"),
                    {"t": datetime(2026, 1, 1, 23, 30, tzinfo=UTC)})
    # 23:30 UTC on 1 Jan is already 2 Jan in Auckland, so the answer sits on a different day.
    from zoneinfo import ZoneInfo

    from app.modules.assessment.service import answers_per_day
    since = datetime(2025, 12, 1, tzinfo=UTC)
    import uuid
    sid_u = uuid.UUID(sid)
    assert list(answers_per_day(session, sid_u, ZoneInfo("UTC"), since)) == [date(2026, 1, 1)]
    assert list(answers_per_day(session, sid_u, ZoneInfo("Pacific/Auckland"), since)) == [
        date(2026, 1, 2)]


def test_bad_time_zone_and_other_guardians(client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail)
    assert client.get(f"/api/v1/students/{sid}/progress?tz=Nowhere/Land").status_code == 422
    assert client.post(f"/api/v1/students/{sid}/daily-set?tz=../x", headers=csrf).status_code == 422
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    csrf_b = sign_in(client, "b@example.com")
    assert client.get(f"/api/v1/students/{sid}/progress").status_code == 404
    assert client.post(f"/api/v1/students/{sid}/daily-set", headers=csrf_b).status_code == 404


def test_each_course_has_its_own_daily_set(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    """The Daily 10 of the GRE holds GRE questions and is a different set from the SAT's."""
    from app.modules.curriculum import exams
    from app.modules.question_bank import importer
    from app.modules.question_bank.models import QuestionVersion
    from tests.test_practice import _bank
    _bank(session)
    importer.import_items(session, importer.load_dir(exams.content_dir("gre") / "items"), "gre")
    session.query(QuestionVersion).filter(
        QuestionVersion.question_id.like("GRE-%"),
        QuestionVersion.status != "retired").update({"status": "approved"})
    session.flush()
    sid, csrf = consented_student(client, mail)
    base = f"/api/v1/students/{sid}"
    sat = client.post(f"{base}/daily-set", headers=csrf).json()
    gre = client.post(f"{base}/daily-set?exam=gre", headers=csrf).json()
    again = client.post(f"{base}/daily-set?exam=gre", headers=csrf).json()
    assert gre["id"] == again["id"] != sat["id"]
    assert gre["selection"]["exam"] == "gre" and "exam" not in sat["selection"]
    assert all(i["question"]["question_id"].startswith("GRE-") for i in gre["items"])
    assert not any(i["question"]["question_id"].startswith("GRE-") for i in sat["items"])
    # Asking for the SAT's again still returns the SAT's.
    assert client.post(f"{base}/daily-set", headers=csrf).json()["id"] == sat["id"]
    assert client.post(f"{base}/daily-set?exam=nope", headers=csrf).status_code == 404
