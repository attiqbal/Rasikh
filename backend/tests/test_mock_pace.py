"""Mock pacing and the trend across mocks: a study aid that never touches marking."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.assessment import mock_pace
from tests.test_accounts import sign_in, signup
from tests.test_exam import (
    Clock,
    begin,
    clock,  # noqa: F401 - fixture
    exam_env,  # noqa: F401 - fixture
    finish,
    key_of,
    put,
)


def test_labels_compare_a_time_with_the_module_target() -> None:
    assert mock_pace.target_seconds(32 * 60, 27) == 71
    assert mock_pace.target_seconds(100, 0) == 0
    assert mock_pace.label(None, 71) is None
    assert mock_pace.label(30, 0) is None
    assert mock_pace.label(20, 71) == "rushed"
    assert mock_pace.label(71, 71) == "steady"
    assert mock_pace.label(200, 71) == "slow"
    assert mock_pace.seconds_of(0) is None and mock_pace.seconds_of(None) is None
    assert mock_pace.seconds_of(400) == 1 and mock_pace.seconds_of(61_400) == 61


def test_summary_counts_rushed_and_slow_misses_per_section() -> None:
    rows: list[mock_pace.Timed] = [
        {"section": "math", "seconds": 10, "target": 95, "correct": False},   # rushed miss
        {"section": "math", "seconds": 300, "target": 95, "correct": False},  # slow miss
        {"section": "math", "seconds": 300, "target": 95, "correct": True},   # slow but right
        {"section": "math", "seconds": 90, "target": 95, "correct": True},
        {"section": "math", "seconds": None, "target": 95, "correct": False},  # never answered
        {"section": "reading_writing", "seconds": None, "target": 71, "correct": False},
    ]
    out = mock_pace.summarise(rows)
    assert out["pace_version"] == "mock-pace-v1" and out["timed"] == 4
    math = out["sections"]["math"]
    assert (math["questions"], math["timed"], math["target_seconds"]) == (5, 4, 95)
    assert math["median_seconds"] == 195
    assert (math["rushed_misses"], math["slow_misses"], math["slow_correct"]) == (1, 1, 1)
    rw = out["sections"]["reading_writing"]
    assert rw["timed"] == 0 and rw["median_seconds"] is None
    assert list(out["sections"]) == ["math", "reading_writing"]  # the order the mock ran in


def test_trend_row_adds_up_the_sections() -> None:
    row = mock_pace.trend_row({"sections": {"a": {"correct": 3, "scored": 4, "modules": {}},
                                             "b": {"correct": 1, "scored": 4}}})
    assert (row["correct"], row["scored"], row["percent"]) == (4, 8, 50)
    assert mock_pace.trend_row({})["percent"] is None


def run_mock(client: TestClient, session: Session, clock: Clock, aid: str,  # noqa: F811
             csrf: dict[str, str], state: dict[str, Any], dwell_ms: int) -> dict[str, Any]:
    """Answer every question correctly with one dwell time and finish all four modules."""
    while True:
        mod = state["module"]
        for q in mod["questions"]:
            key, _kind = key_of(session, aid, mod["section"], mod["module_no"], q["position"])
            r = put(client, aid, csrf, mod["section"], mod["module_no"], q["position"], key,
                    dwell_ms=dwell_ms)
            assert r.status_code == 200 and r.json()["accepted"], r.text
        state = finish(client, aid, csrf, state).json()
        if state["status"] == "break":
            clock.advance(minutes=10, seconds=1)
            state = client.post(f"/api/v1/exams/{aid}/math/begin", headers=csrf).json()
        if state["status"] == "scored":
            return state


@pytest.mark.usefixtures("exam_env")
def test_report_shows_time_per_question_without_changing_the_marks(
    client: TestClient, mail: FakeEmailSender, session: Session, clock: Clock,  # noqa: F811
) -> None:
    sid, aid, csrf, state = begin(client, mail)
    assert client.get(f"/api/v1/students/{sid}/exams/history").json()["mocks"] == []
    run_mock(client, session, clock, aid, csrf, state, dwell_ms=5_000)
    rep = client.get(f"/api/v1/exams/{aid}/report").json()
    assert rep["pacing"]["pace_version"] == "mock-pace-v1"
    rw, math = rep["pacing"]["sections"]["reading_writing"], rep["pacing"]["sections"]["math"]
    assert (rw["target_seconds"], math["target_seconds"]) == (71, 95)
    assert rw["timed"] == rw["questions"] == 54 and rw["median_seconds"] == 5
    assert rw["rushed_misses"] == 0  # rushed, but every answer was right
    assert all(r["seconds"] == 5 and r["pace"] == "rushed" for r in rep["review"])
    # Marks come from the answers alone: a dwell time never moves them (invariant 1).
    math_counts = rep["counts"]["sections"]["math"]
    assert math_counts["correct"] == math_counts["scored"]

    trend = client.get(f"/api/v1/students/{sid}/exams/history?exam=sat").json()
    assert trend["trend_version"] == "mock-pace-v1" and len(trend["mocks"]) == 1
    one = trend["mocks"][0]
    counts = rep["counts"]["sections"]
    assert one["id"] == aid and one["exam"] == "sat" and one["mode"] == "mock"
    assert one["correct"] == sum(v["correct"] for v in counts.values())
    assert one["scored"] == sum(v["scored"] for v in counts.values()) and one["percent"] == 100
    assert client.get(f"/api/v1/students/{sid}/exams/history?exam=gre").json()["mocks"] == []
    assert client.get(f"/api/v1/students/{sid}/exams/history?exam=NOT%20OK").status_code == 422


@pytest.mark.usefixtures("exam_env")
def test_unanswered_and_untimed_questions_have_no_pace_and_an_ended_mock_is_not_in_the_trend(
    client: TestClient, mail: FakeEmailSender, session: Session, clock: Clock,  # noqa: F811
) -> None:
    sid, aid, csrf, state = begin(client, mail)
    mod = state["module"]
    first = mod["questions"][0]["position"]
    put(client, aid, csrf, mod["section"], mod["module_no"], first, "A")  # no dwell sent
    clock.advance(hours=4)  # every deadline passes; the server settles and scores the mock
    rep = client.get(f"/api/v1/exams/{aid}/report").json()
    assert rep["pacing"]["timed"] == 0
    assert all(r["seconds"] is None and r["pace"] is None for r in rep["review"])
    assert len(client.get(f"/api/v1/students/{sid}/exams/history").json()["mocks"]) == 1

    second = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "practice"},
                         headers={"Idempotency-Key": "exam-second", **csrf})
    assert second.status_code == 201, second.text
    aid2 = second.json()["id"]
    assert client.post(f"/api/v1/exams/{aid2}/abandon", headers=csrf).status_code == 200
    assert len(client.get(f"/api/v1/students/{sid}/exams/history").json()["mocks"]) == 1


@pytest.mark.usefixtures("exam_env")
def test_another_account_cannot_read_the_trend(client: TestClient, mail: FakeEmailSender) -> None:
    sid, _aid, _csrf, _state = begin(client, mail)
    client.cookies.clear()
    signup(client, mail, "other@example.com")
    sign_in(client, "other@example.com")
    assert client.get(f"/api/v1/students/{sid}/exams/history").status_code == 404
