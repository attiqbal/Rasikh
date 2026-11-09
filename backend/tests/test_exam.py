"""Mock exam engine: server clock, saving, routing, break, restart, scoring, ownership."""

import json
import random
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.modules.assessment import exam as ex
from app.modules.assessment.exam_api import get_exam
from app.modules.assessment.models import FormItem, FormModule, ResponseEvent
from app.modules.identity.service import IdentityService
from app.modules.question_bank.importer import DEFAULT_DIR, import_items, load_dir
from tests.test_accounts import sign_in, signup
from tests.test_practice import consented_student

START = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
FORBIDDEN = ("correct_answer", "accepted_answers", "explanation", "distractor_rationales",
             "solution_steps", "hints", "evidence_span", "distractor_traps", "feedback")


class Clock:
    def __init__(self) -> None:
        self.t = START

    def __call__(self) -> datetime:
        return self.t

    def advance(self, **kw: float) -> None:
        self.t += timedelta(**kw)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def exam_env(session: Session, mail: FakeEmailSender, clock: Clock) -> Iterator[None]:
    items = [i for i in load_dir(DEFAULT_DIR)
             if i.get("validation_results", {}).get("difficulty_basis") == "reviewed"]
    for item in items:
        item["status"] = "draft"
    import_items(session, items)
    settings = Settings(serve_unreviewed_items=True)
    from app.main import app
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_exam] = lambda: ex.ExamService(
        session, IdentityService(session, mail, settings), settings, random.Random(7), clock)  # noqa: S311
    yield


def begin(client: TestClient, mail: FakeEmailSender, mode: str = "mock",
          email: str = "g@example.com") -> tuple[str, str, dict[str, str], dict[str, Any]]:
    sid, csrf = consented_student(client, mail, email)
    r = client.post(f"/api/v1/students/{sid}/exams", json={"mode": mode},
                    headers={"Idempotency-Key": f"exam-{email}-{mode}", **csrf})
    assert r.status_code == 201, r.text
    return sid, r.json()["id"], csrf, r.json()


def key_of(session: Session, attempt_id: str, section: str, module_no: int,
           position: int) -> tuple[str, str]:
    row = session.execute(text(
        "select v.content->>'correct_answer', v.answer_type from assessment_module_attempts m "
        "join assessment_form_items i on i.form_module_id = m.form_module_id "
        "join question_bank_question_versions v on v.id = i.question_version_id "
        "where m.exam_attempt_id = :a and m.section = :s and m.module_no = :n "
        "and i.position = :p"), {"a": attempt_id, "s": section, "n": module_no,
                                 "p": position}).one()
    return row[0], row[1]


def put(client: TestClient, aid: str, csrf: dict[str, str], section: str, module_no: int,
        position: int, answer: str | None, revision: int = 1, **extra: Any) -> Any:
    return client.put(f"/api/v1/exams/{aid}/items/{position}", headers=csrf, json={
        "section": section, "module_no": module_no, "answer": answer, "revision": revision,
        **extra})


def answer_module(client: TestClient, session: Session, aid: str, csrf: dict[str, str],
                  state: dict[str, Any], correct: bool) -> None:
    mod = state["module"]
    for q in mod["questions"]:
        key, kind = key_of(session, aid, mod["section"], mod["module_no"], q["position"])
        if correct:
            ans = key
        else:
            ans = next(c for c in "ABCD" if c != key) if kind == "multiple_choice" else "0"
        r = put(client, aid, csrf, mod["section"], mod["module_no"], q["position"], ans)
        assert r.status_code == 200 and r.json()["accepted"], r.text


def finish(client: TestClient, aid: str, csrf: dict[str, str], state: dict[str, Any]) -> Any:
    mod = state["module"]
    return client.post(f"/api/v1/exams/{aid}/modules/finish", headers=csrf,
                       json={"section": mod["section"], "module_no": mod["module_no"]})


@pytest.mark.usefixtures("exam_env")
def test_a_mock_has_the_real_shape_and_hides_keys(client: TestClient, mail: FakeEmailSender,
                                                  session: Session) -> None:
    _sid, aid, _csrf, state = begin(client, mail)
    mod = state["module"]
    assert (mod["section"], mod["module_no"], len(mod["questions"])) == ("reading_writing", 1, 27)
    started = datetime.fromisoformat(mod["started_at"])
    assert datetime.fromisoformat(mod["deadline_at"]) - started == timedelta(minutes=32)
    assert not any(f'"{f}"' in json.dumps(state) for f in FORBIDDEN)  # json, not str(): quotes
    assert "not an official SAT score" in state["label"]
    q = mod["questions"][0]
    saved = put(client, aid, _csrf, mod["section"], mod["module_no"], q["position"], "A")
    assert saved.status_code == 200
    again = client.get(f"/api/v1/exams/{aid}").json()
    assert not any(f'"{f}"' in json.dumps([saved.json(), again]) for f in FORBIDDEN)
    form_modules = session.scalars(select(FormModule)).all()
    assert len(form_modules) == 6  # two sections x (standard, easier, harder)
    pretests = session.scalars(select(FormItem).where(FormItem.is_pretest.is_(True))).all()
    assert len(pretests) == 12  # two unscored per module
    assert aid


@pytest.mark.usefixtures("exam_env")
def test_the_whole_exam_runs_through_routing_break_and_scoring(
    client: TestClient, mail: FakeEmailSender, session: Session, clock: Clock
) -> None:
    _sid, aid, csrf, state = begin(client, mail)
    answer_module(client, session, aid, csrf, state, correct=True)
    state = finish(client, aid, csrf, state).json()
    assert state["module"]["module_no"] == 2  # next module opened at once
    rw2_len = len(state["module"]["questions"])
    assert rw2_len == 27
    answer_module(client, session, aid, csrf, state, correct=False)
    state = finish(client, aid, csrf, state).json()
    assert state["status"] == "break" and state["can_end_break_early"] is False
    early = client.post(f"/api/v1/exams/{aid}/math/begin", headers=csrf)
    assert early.status_code == 409  # a mock break cannot be ended early
    clock.advance(minutes=10, seconds=1)
    state = client.post(f"/api/v1/exams/{aid}/math/begin", headers=csrf).json()
    assert state["module"]["section"] == "math" and len(state["module"]["questions"]) == 22
    answer_module(client, session, aid, csrf, state, correct=True)
    state = finish(client, aid, csrf, state).json()
    answer_module(client, session, aid, csrf, state, correct=True)
    done = finish(client, aid, csrf, state).json()
    assert done["status"] == "scored"
    rep = client.get(f"/api/v1/exams/{aid}/report").json()
    rw, math = rep["counts"]["sections"]["reading_writing"], rep["counts"]["sections"]["math"]
    assert rw["modules"]["1"]["correct"] == 25 and rw["modules"]["1"]["route"] == "harder"
    assert rw["modules"]["2"]["correct"] == 0
    assert math["correct"] == math["scored"] == 40
    assert rep["estimate"] is None and rep["routing_policy_version"] == "routing-v1-fraction"
    assert rep["score_method_version"] == "raw-counts-v1"
    assert all("correct_answer" in r["feedback"] for r in rep["review"])


@pytest.mark.usefixtures("exam_env")
def test_poor_module_one_routes_to_the_easier_module(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _sid, aid, csrf, state = begin(client, mail)
    answer_module(client, session, aid, csrf, state, correct=False)
    state = finish(client, aid, csrf, state).json()
    inputs = session.execute(text(
        "select routing_inputs from assessment_module_attempts where exam_attempt_id = :a "
        "and module_no = 1"), {"a": aid}).scalar_one()
    assert inputs["variant"] == "easier" and inputs["raw_correct"] == 0
    assert state["module"]["module_no"] == 2


@pytest.mark.usefixtures("exam_env")
def test_time_is_decided_by_the_server_even_when_the_browser_is_gone(
    client: TestClient, mail: FakeEmailSender, session: Session, clock: Clock
) -> None:
    _sid, aid, csrf, _state = begin(client, mail)
    clock.advance(minutes=32, seconds=1)  # inside the 2 s save grace
    ok = put(client, aid, csrf, "reading_writing", 1, 1, "A")
    assert ok.status_code == 200
    clock.advance(seconds=5)
    late = put(client, aid, csrf, "reading_writing", 1, 2, "A")
    assert late.status_code == 409 and late.json()["detail"]["error"] == "module_closed"
    state = client.get(f"/api/v1/exams/{aid}").json()
    assert state["module"]["module_no"] == 2
    started = datetime.fromisoformat(state["module"]["started_at"])
    assert started == START + timedelta(minutes=32)  # Module 2 began when Module 1 ended
    events = session.scalars(select(ResponseEvent).where(ResponseEvent.accepted.is_(False))).all()
    assert [e.rejected_reason for e in events] == ["module_closed"]


@pytest.mark.usefixtures("exam_env")
def test_being_away_for_a_long_time_walks_through_every_deadline(
    client: TestClient, mail: FakeEmailSender, clock: Clock
) -> None:
    _sid, aid, csrf, _state = begin(client, mail)
    clock.advance(minutes=64 + 10 + 5, seconds=1)  # both R&W modules, the break, the grace
    state = client.get(f"/api/v1/exams/{aid}").json()
    assert state["module"]["section"] == "math" and state["module"]["module_no"] == 1
    started = datetime.fromisoformat(state["module"]["started_at"])
    assert started == START + timedelta(minutes=64 + 10 + 5)  # auto-started after the grace
    clock.advance(minutes=71)
    assert client.get(f"/api/v1/exams/{aid}").json()["status"] == "scored"
    assert csrf


@pytest.mark.usefixtures("exam_env")
def test_saves_are_idempotent_and_stale_revisions_are_ignored(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _sid, aid, csrf, _state = begin(client, mail)
    first = put(client, aid, csrf, "reading_writing", 1, 1, "B", 1, flagged=True)
    again = put(client, aid, csrf, "reading_writing", 1, 1, "B", 1, flagged=True)
    assert first.json()["accepted"] and again.json()["accepted"]
    newer = put(client, aid, csrf, "reading_writing", 1, 1, "C", 2, eliminated=["A"])
    assert newer.json()["accepted"]
    old = put(client, aid, csrf, "reading_writing", 1, 1, "D", 1)
    assert old.json() == {"accepted": False, "reason": "stale", "revision": 2}
    shown = client.get(f"/api/v1/exams/{aid}").json()["module"]["questions"][0]
    assert (shown["answer"], shown["eliminated"], shown["revision"]) == ("C", ["A"], 2)
    cleared = put(client, aid, csrf, "reading_writing", 1, 1, None, 3)
    assert cleared.json()["accepted"]
    assert session.scalar(text("select count(*) from assessment_responses")) == 1
    assert session.scalar(text("select count(*) from assessment_response_events")) == 5


@pytest.mark.usefixtures("exam_env")
def test_bad_answers_are_rejected(client: TestClient, mail: FakeEmailSender) -> None:
    _sid, aid, csrf, _state = begin(client, mail)
    assert put(client, aid, csrf, "reading_writing", 1, 1, "E").status_code == 422
    assert put(client, aid, csrf, "reading_writing", 1, 99, "A").status_code == 404
    assert put(client, aid, csrf, "math", 1, 1, "A").status_code == 404  # not opened yet


@pytest.mark.usefixtures("exam_env")
def test_practice_mode_can_end_the_break_early(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _sid, aid, csrf, state = begin(client, mail, "practice")
    for _ in range(2):
        state = finish(client, aid, csrf, state).json()
    assert state["status"] == "break" and state["can_end_break_early"] is True
    state = client.post(f"/api/v1/exams/{aid}/math/begin", headers=csrf).json()
    assert state["module"]["section"] == "math"


@pytest.mark.usefixtures("exam_env")
def test_extended_time_profile_lengthens_every_deadline(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    signup(client, mail, "t@example.com")
    csrf = sign_in(client, "t@example.com")
    r = client.post("/api/v1/students", json={
        "nickname": "Tim", "age_band": "16-17", "timing_profile": "time_and_half"},
        headers={"Idempotency-Key": "timing-student", **csrf})
    sid = r.json()["id"]
    from tests.test_accounts import link_token
    client.post("/api/v1/students/consent/confirm", json={"token": link_token(mail)})
    started = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock"},
                          headers={"Idempotency-Key": "timing-exam", **csrf}).json()
    mod = started["module"]
    span = datetime.fromisoformat(mod["deadline_at"]) - datetime.fromisoformat(mod["started_at"])
    assert span == timedelta(minutes=48)


@pytest.mark.usefixtures("exam_env")
def test_starting_twice_is_one_exam_and_a_second_live_exam_is_refused(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, aid, csrf, state = begin(client, mail)
    same = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock"},
                       headers={"Idempotency-Key": "exam-g@example.com-mock", **csrf})
    assert same.json()["id"] == aid
    other = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "practice"},
                        headers={"Idempotency-Key": "a-different-key", **csrf})
    assert other.status_code == 409 and other.json()["detail"]["id"] == aid
    assert state["status"] == "in_progress"


@pytest.mark.usefixtures("exam_env")
def test_restart_interrupts_the_old_attempt_and_uses_a_new_form(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _sid, aid, csrf, _state = begin(client, mail)
    new = client.post(f"/api/v1/exams/{aid}/restart", headers=csrf)
    assert new.status_code == 201 and new.json()["id"] != aid
    again = client.post(f"/api/v1/exams/{aid}/restart", headers=csrf)
    assert again.json()["id"] == new.json()["id"]  # a retry does not create a third attempt
    old = session.execute(text(
        "select status, counts_in_reports from assessment_exam_attempts where id = :a"),
        {"a": aid}).one()
    assert tuple(old) == ("interrupted", False)
    forms = session.scalar(text("select count(distinct form_id) from assessment_exam_attempts"))
    assert forms == 2
    assert put(client, aid, csrf, "reading_writing", 1, 1, "A").status_code == 409


@pytest.mark.usefixtures("exam_env")
def test_another_guardian_cannot_touch_the_exam(client: TestClient,
                                                mail: FakeEmailSender) -> None:
    _sid, aid, _csrf, _state = begin(client, mail)
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    csrf_b = sign_in(client, "b@example.com")
    assert client.get(f"/api/v1/exams/{aid}").status_code == 404
    assert put(client, aid, csrf_b, "reading_writing", 1, 1, "A").status_code == 404
    assert client.post(f"/api/v1/exams/{aid}/restart", headers=csrf_b).status_code == 404
    assert client.get(f"/api/v1/exams/{aid}/report").status_code == 404


def test_no_exam_without_reviewed_questions_or_consent(client: TestClient,
                                                       mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail, confirm=False)
    r = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock"},
                    headers={"Idempotency-Key": "no-consent-yet", **csrf})
    assert r.status_code == 403
    client.post("/api/v1/students/consent/confirm", json={"token": _last_token(mail)})
    r = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock"},
                    headers={"Idempotency-Key": "empty-bank-try", **csrf})
    assert r.status_code == 404  # nothing servable: the bank is empty here


def _last_token(mail: FakeEmailSender) -> str:
    from tests.test_accounts import link_token
    return link_token(mail)


@pytest.mark.usefixtures("exam_env")
def test_a_student_with_a_mock_in_progress_can_still_be_deleted(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, aid, csrf, state = begin(client, mail)
    mod = state["module"]
    put(client, aid, csrf, mod["section"], mod["module_no"], mod["questions"][0]["position"], "A")
    assert client.delete(f"/api/v1/students/{sid}", headers=csrf).status_code == 204
    left = session.scalar(text("select count(*) from assessment_exam_attempts where id = :a"),
                          {"a": aid})
    assert left == 0


# ---- leaving a test ------------------------------------------------------------------


@pytest.mark.usefixtures("exam_env")
def test_leaving_for_now_keeps_the_exam_and_the_clock_keeps_running(
    client: TestClient, mail: FakeEmailSender, clock: Clock
) -> None:
    sid, aid, csrf, state = begin(client, mail)
    assert put(client, aid, csrf, "reading_writing", 1, 1, "A").status_code == 200
    # The student closes the tab. The home screen finds the exam and offers Resume.
    clock.advance(minutes=10)
    cur = client.get(f"/api/v1/students/{sid}/exams/current").json()["exam"]
    assert cur["id"] == aid and cur["status"] == "in_progress"
    assert cur["module"]["deadline_at"] == state["module"]["deadline_at"]  # no time was added
    assert "questions" not in cur["module"]
    back = client.get(f"/api/v1/exams/{aid}").json()
    assert back["module"]["questions"][0]["answer"] == "A"
    # Away past the deadline: the server has moved the exam on without them.
    clock.advance(minutes=23)
    cur = client.get(f"/api/v1/students/{sid}/exams/current").json()["exam"]
    assert cur["module"]["module_no"] == 2


@pytest.mark.usefixtures("exam_env")
def test_ending_a_test_keeps_answers_but_never_scores_or_counts_it(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, aid, csrf, _state = begin(client, mail)
    assert put(client, aid, csrf, "reading_writing", 1, 1, "A").status_code == 200
    assert put(client, aid, csrf, "reading_writing", 1, 2, "B").status_code == 200
    ended = client.post(f"/api/v1/exams/{aid}/abandon", headers=csrf)
    assert ended.status_code == 200
    body = ended.json()
    assert body["status"] == "abandoned" and body["answered"] == 2 and "module" not in body
    again = client.post(f"/api/v1/exams/{aid}/abandon", headers=csrf)
    assert again.status_code == 200 and again.json()["status"] == "abandoned"  # idempotent
    row = session.execute(text(
        "select a.status, a.counts_in_reports, m.close_reason, "
        "(select count(*) from scoring_score_reports r where r.exam_attempt_id = a.id) "
        "from assessment_exam_attempts a join assessment_module_attempts m "
        "on m.exam_attempt_id = a.id where a.id = :a"), {"a": aid}).one()
    assert tuple(row) == ("abandoned", False, "abandoned", 0)
    marked = session.scalar(text(
        "select count(*) from assessment_responses r join assessment_module_attempts m "
        "on m.id = r.module_attempt_id where m.exam_attempt_id = :a "
        "and r.is_correct is not null"), {"a": aid})
    assert marked == 0  # an abandoned module is never marked
    assert client.get(f"/api/v1/exams/{aid}/report").status_code == 409
    assert put(client, aid, csrf, "reading_writing", 1, 3, "C").status_code == 409
    assert client.get(f"/api/v1/students/{sid}/exams/current").json()["exam"] is None
    fresh = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock"},
                        headers={"Idempotency-Key": "after-abandon", **csrf})
    assert fresh.status_code == 201 and fresh.json()["id"] != aid


@pytest.mark.usefixtures("exam_env")
def test_a_test_can_be_ended_during_the_break(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    _sid, aid, csrf, state = begin(client, mail)
    state = finish(client, aid, csrf, state).json()
    state = finish(client, aid, csrf, state).json()
    assert state["status"] == "break"
    ended = client.post(f"/api/v1/exams/{aid}/abandon", headers=csrf).json()
    assert ended["status"] == "abandoned" and "break_deadline_at" not in ended
    assert client.post(f"/api/v1/exams/{aid}/math/begin", headers=csrf).json()[
        "status"] == "abandoned"  # Math cannot be opened afterwards


@pytest.mark.usefixtures("exam_env")
def test_a_finished_exam_cannot_be_abandoned_and_others_cannot_end_it(
    client: TestClient, mail: FakeEmailSender, clock: Clock
) -> None:
    sid, aid, csrf, _state = begin(client, mail)
    clock.advance(hours=4)  # every deadline passes: the exam is scored by the clock
    assert client.post(f"/api/v1/exams/{aid}/abandon", headers=csrf).status_code == 409
    _sid2, aid2, _csrf2, _ = begin(client, mail, email="c@example.com")
    client.cookies.clear()
    signup(client, mail, "b@example.com")
    csrf_b = sign_in(client, "b@example.com")
    assert client.post(f"/api/v1/exams/{aid2}/abandon", headers=csrf_b).status_code == 404
    assert client.get(f"/api/v1/students/{sid}/exams/current").status_code == 404


@pytest.mark.usefixtures("exam_env")
def test_exam_state_says_whether_desmos_is_allowed(
    client: TestClient, mail: FakeEmailSender, session: Session, clock: Clock
) -> None:
    from app.main import app
    _sid, aid, _csrf, state = begin(client, mail)
    assert state["features"] == {"desmos": False}  # paid extra, off until billing or testing flag
    on = Settings(serve_unreviewed_items=True, desmos_access="all")
    app.dependency_overrides[get_exam] = lambda: ex.ExamService(
        session, IdentityService(session, mail, on), on, random.Random(7), clock)  # noqa: S311
    assert client.get(f"/api/v1/exams/{aid}").json()["features"] == {"desmos": True}


@pytest.fixture
def gre_env(session: Session, mail: FakeEmailSender, clock: Clock) -> Iterator[None]:
    from tests.test_exam_forms import _fill_gre
    _fill_gre(session)
    settings = Settings(serve_unreviewed_items=True)
    from app.main import app
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_exam] = lambda: ex.ExamService(
        session, IdentityService(session, mail, settings), settings, random.Random(7), clock)  # noqa: S311
    yield


@pytest.mark.usefixtures("gre_env")
def test_a_gre_mock_runs_verbal_then_quant_without_a_break_and_is_labelled_gre(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail, "gre@example.com")
    r = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock", "exam": "gre"},
                    headers={"Idempotency-Key": "exam-gre-1", **csrf})
    assert r.status_code == 201, r.text
    state, aid = r.json(), r.json()["id"]
    assert "not an official GRE score" in state["label"]
    seen = []
    for expected in (("verbal_reasoning", 1, 12, 18), ("verbal_reasoning", 2, 15, 23),
                     ("quantitative_reasoning", 1, 12, 21), ("quantitative_reasoning", 2, 15, 26)):
        mod = state["module"]
        started = datetime.fromisoformat(mod["started_at"])
        minutes = (datetime.fromisoformat(mod["deadline_at"]) - started) / timedelta(minutes=1)
        assert (mod["section"], mod["module_no"], len(mod["questions"]), minutes) == expected
        seen.append(mod["section"])
        answer_module(client, session, aid, csrf, state, correct=True)
        state = finish(client, aid, csrf, state).json()
    assert state["status"] == "scored" and "break_deadline_at" not in state
    report = client.get(f"/api/v1/exams/{aid}/report").json()
    assert report["routing_policy_version"] == "gre-route-v0"
    sections = report["counts"]["sections"]
    assert set(sections) == {"verbal_reasoning", "quantitative_reasoning"}
    assert sections["verbal_reasoning"]["scored"] == 27
    assert sections["quantitative_reasoning"]["correct"] == 27  # every key marked itself right
    assert "not an official GRE score" in report["label"]
