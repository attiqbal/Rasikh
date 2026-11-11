"""CFA mocks on the exam engine: timed sessions with no routing, and item sets that stay whole."""

import json
import random
from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.modules.assessment import exam as ex
from app.modules.assessment import forms
from app.modules.assessment.exam_api import get_exam
from app.modules.assessment.models import FormItem, FormModule, FormRouting
from app.modules.curriculum import exams
from app.modules.identity.service import IdentityService
from app.modules.question_bank import importer
from app.modules.question_bank.models import Question, QuestionVersion
from tests.test_exam import Clock, answer_module, finish
from tests.test_practice import consented_student


def _plan(exam: str) -> dict[str, Any]:
    return json.loads((exams.content_dir(exam) / "blueprint/mock_forms.json").read_text())


def _skill_of(exam: str, topic: str) -> str:
    skills = json.loads((exams.content_dir(exam) / "blueprint/skills.json").read_text())["skills"]
    return next(s["skill_id"] for s in skills if s["section"] == topic)


def _fill_questions(session: Session, exam: str, per_topic: int = 60) -> None:
    """Approved single questions: three options, unique wording so no two look like clones."""
    prefix = {"cfa-l1": "CFA1"}[exam]
    items = []
    for topic in _plan(exam)["topic_ranges"]:
        for n in range(per_topic):
            word = "".join(chr(97 + (n // 26 ** k) % 26) for k in range(3))
            items.append({
                "question_id": f"{prefix}-{topic}-T{n:03d}", "version": 1, "status": "approved",
                "section": topic, "domain": f"{topic} domain", "skill_id": _skill_of(exam, topic),
                "difficulty_initial": 3, "answer_type": "multiple_choice",
                "stem": f"Test question {topic} {word}: which option is right?",
                "options": ["A) one", "B) two", "C) three"], "correct_answer": "ABC"[n % 3],
                "explanation": "Synthetic test item.", "provenance": "test",
                "copyright_declaration": "test", "author": "test"})
    importer.import_items(session, items, exam)
    session.flush()


def _fill_sets(session: Session, exam: str, sets_per_topic: int = 6) -> None:
    """Approved item sets: one vignette shared by four questions, kept together by set_id."""
    items = []
    for topic in _plan(exam)["topic_ranges"]:
        for n in range(sets_per_topic):
            word = "".join(chr(97 + (n // 26 ** k) % 26) for k in range(3))
            set_id = f"CFA2-{topic}-S{n:03d}"
            for pos in range(1, 5):
                items.append({
                    "question_id": f"{set_id}-Q{pos}", "version": 1, "status": "approved",
                    "section": topic, "domain": f"{topic} domain",
                    "skill_id": _skill_of(exam, topic), "difficulty_initial": 4,
                    "answer_type": "multiple_choice",
                    "set_id": set_id, "set_position": pos, "set_size": 4,
                    "stimulus": f"Case {topic} {word}: an analyst reviews a company.",
                    "stem": f"Case {topic} {word} question {chr(96 + pos)}: what follows?",
                    "options": ["A) one", "B) two", "C) three"], "correct_answer": "ABC"[pos % 3],
                    "explanation": "Synthetic test item.", "provenance": "test",
                    "copyright_declaration": "test", "author": "test"})
    importer.import_items(session, items, exam)
    session.flush()


def test_the_bank_accepts_cfa_topic_areas_as_sections(session: Session) -> None:
    _fill_questions(session, "cfa-l1", 2)
    sections = {q.section for q in session.scalars(select(Question).where(
        Question.exam_code == "cfa-l1"))}
    assert sections == set(_plan("cfa-l1")["topic_ranges"])


def test_level_one_form_has_two_timed_sessions_with_the_planned_topic_counts(
    session: Session,
) -> None:
    _fill_questions(session, "cfa-l1")
    form = forms.assemble_form(session, Settings(), "cfa1-test", random.Random(3),  # noqa: S311
                               exam="cfa-l1")
    assert form.exam_code == "cfa-l1" and form.fully_reviewed
    modules = session.scalars(select(FormModule).where(FormModule.form_id == form.id)
                              .order_by(FormModule.section)).all()
    assert [(m.section, m.module_no, m.variant, m.allowed_seconds) for m in modules] == [
        ("session_1", 1, "standard", 135 * 60), ("session_2", 1, "standard", 135 * 60)]
    planned = {f"session_{s['session']}": s["topic_counts"]
               for s in _plan("cfa-l1")["forms"][0]["sessions"]}
    for m in modules:
        rows = session.execute(
            select(Question.section, FormItem.is_pretest)
            .join(QuestionVersion, QuestionVersion.question_id == Question.id)
            .join(FormItem, FormItem.question_version_id == QuestionVersion.id)
            .where(FormItem.form_module_id == m.id)).all()
        counts: dict[str, int] = {}
        for section, pretest in rows:
            counts[section] = counts.get(section, 0) + 1
            assert not pretest
        assert counts == planned[m.section] and len(rows) == 90
    policies = session.scalars(select(FormRouting.routing_policy_version).where(
        FormRouting.form_id == form.id)).all()
    assert set(policies) == {"cfa-l1-linear-v0"}  # a method version is stored with the form


def test_a_form_is_refused_when_the_bank_is_too_small(session: Session) -> None:
    _fill_questions(session, "cfa-l1", 5)
    with pytest.raises(forms.NotEnoughQuestions):
        forms.assemble_form(session, Settings(), "cfa1-small", random.Random(3),  # noqa: S311
                            exam="cfa-l1")


def test_level_two_form_keeps_every_item_set_whole_and_in_order(session: Session) -> None:
    _fill_sets(session, "cfa-l2")
    form = forms.assemble_form(session, Settings(), "cfa2-test", random.Random(5),  # noqa: S311
                               exam="cfa-l2")
    modules = session.scalars(select(FormModule).where(FormModule.form_id == form.id)
                              .order_by(FormModule.section)).all()
    assert [m.allowed_seconds for m in modules] == [132 * 60, 132 * 60]
    seen_sets: set[str] = set()
    for m in modules:
        rows = session.execute(
            select(FormItem.position, QuestionVersion.content)
            .join(QuestionVersion, QuestionVersion.id == FormItem.question_version_id)
            .where(FormItem.form_module_id == m.id).order_by(FormItem.position)).all()
        assert len(rows) == 44
        for start in range(0, 44, 4):
            block = [c for _p, c in rows[start:start + 4]]
            assert len({c["set_id"] for c in block}) == 1  # one case, four questions together
            assert [c["set_position"] for c in block] == [1, 2, 3, 4]
            assert len({c["stimulus"] for c in block}) == 1
            seen_sets.add(block[0]["set_id"])
    assert len(seen_sets) == 22


@pytest.fixture
def cfa_env(session: Session, mail: FakeEmailSender) -> Iterator[Clock]:
    clock = Clock()
    _fill_questions(session, "cfa-l1")
    settings = Settings(serve_unreviewed_items=True)
    from app.main import app
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_exam] = lambda: ex.ExamService(
        session, IdentityService(session, mail, settings), settings, random.Random(7), clock)  # noqa: S311
    yield clock


def test_a_cfa_level_one_mock_runs_two_sessions_and_is_labelled(
    client: TestClient, mail: FakeEmailSender, session: Session, cfa_env: Clock
) -> None:
    sid, csrf = consented_student(client, mail, "cfa@example.com")
    r = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock", "exam": "cfa-l1"},
                    headers={"Idempotency-Key": "exam-cfa-1", **csrf})
    assert r.status_code == 201, r.text
    state, aid = r.json(), r.json()["id"]
    assert "not an official CFA L1 score" in state["label"]
    for expected in ("session_1", "session_2"):
        mod = state["module"]
        started = datetime.fromisoformat(mod["started_at"])
        minutes = (datetime.fromisoformat(mod["deadline_at"]) - started) / timedelta(minutes=1)
        assert (mod["section"], mod["module_no"], len(mod["questions"]), minutes) == (
            expected, 1, 90, 135)
        assert "correct_answer" not in json.dumps(state)
        answer_module(client, session, aid, csrf, state, correct=True)
        state = finish(client, aid, csrf, state).json()
    assert state["status"] == "scored" and "break_deadline_at" not in state
    report = client.get(f"/api/v1/exams/{aid}/report").json()
    assert report["routing_policy_version"] == "cfa-l1-linear-v0"
    sections = report["counts"]["sections"]
    assert set(sections) == {"session_1", "session_2"}
    assert sections["session_1"]["scored"] == 90 and sections["session_2"]["correct"] == 90
    assert set(sections["session_1"]["modules"]) == {"1"}  # no Module 2: nothing is routed
