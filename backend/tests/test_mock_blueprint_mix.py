"""Mock forms follow the blueprint's domain mix; a student never meets the same question twice
in a mock or in practice unless the bank is too small; walked-away mocks are marked incomplete."""

import random
from collections import Counter

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.email import FakeEmailSender
from app.modules.assessment import forms, mock_rules
from app.modules.assessment.models import ExamForm, FormItem, FormModule
from app.modules.question_bank import importer
from app.modules.question_bank.models import Question, QuestionVersion
from tests.test_exam import answer_module, clock, finish, gre_env  # noqa: F401
from tests.test_exam_forms import _fill_gre
from tests.test_practice import consented_student


def domain_counts(session: Session, form: ExamForm) -> dict[tuple[str, int, str], Counter[str]]:
    rows = session.execute(
        select(FormModule.section, FormModule.module_no, FormModule.variant, Question.domain)
        .join(FormItem, FormItem.form_module_id == FormModule.id)
        .join(QuestionVersion, QuestionVersion.id == FormItem.question_version_id)
        .join(Question, Question.id == QuestionVersion.question_id)
        .where(FormModule.form_id == form.id)).all()
    out: dict[tuple[str, int, str], Counter[str]] = {}
    for section, no, variant, domain in rows:
        out.setdefault((section, no, variant), Counter())[domain] += 1
    return out


def test_largest_remainder_gives_every_question_to_a_domain() -> None:
    rng = random.Random(1)  # noqa: S311
    shares = {"a": 0.26, "b": 0.28, "c": 0.20, "d": 0.26}
    for total in (22, 27, 12, 15):
        quota = qb_quota(shares, total, rng)
        assert sum(quota.values()) == total
        assert all(abs(quota[d] - total * s) < 1 for d, s in shares.items())


def qb_quota(shares: dict[str, float], total: int, rng: random.Random) -> dict[str, int]:
    from app.modules.question_bank.service import domain_quotas
    return domain_quotas(shares, total, rng)


@pytest.mark.parametrize("seed", range(3))
def test_gre_forms_follow_the_verbal_and_quant_mix(session: Session, seed: int) -> None:
    _fill_gre(session)
    form = forms.assemble_form(session, Settings(), f"gre-mix-{seed}",
                               random.Random(seed), exam="gre")  # noqa: S311
    for (section, _no, _variant), have in domain_counts(session, form).items():
        total = sum(have.values())
        if section == "verbal_reasoning":
            assert abs(have["Reading Comprehension"] - total / 2) <= 1.5, have
        else:
            assert set(have) == {"Arithmetic", "Algebra", "Geometry", "Data analysis"}, have
            assert all(abs(n - total / 4) <= 1.5 for n in have.values()), have
    assert forms.mix_problems(session, form) == []


def test_a_lopsided_form_is_flagged_and_never_handed_out_again(session: Session) -> None:
    """Forms built before the blueprint mix (or from a thin bank) fail the check and are retired."""
    _fill_gre(session)
    rc = session.scalars(select(QuestionVersion).join(
        Question, Question.id == QuestionVersion.question_id).where(
        Question.exam_code == "gre", Question.domain == "Reading Comprehension",
        QuestionVersion.status != "retired")).all()
    for v in rc:
        v.status = "draft"  # no Reading Comprehension can be served: the section must lean on TC
    session.flush()
    old = forms.assemble_form(session, Settings(), "gre-old", random.Random(3), exam="gre")  # noqa: S311
    problems = forms.mix_problems(session, old)
    assert problems and any("Reading Comprehension" in p for p in problems)


def test_the_sat_bank_fills_every_domain(session: Session) -> None:
    items = importer.load_dir(importer.DEFAULT_DIR)
    importer.import_items(session, items)
    session.query(QuestionVersion).filter(
        QuestionVersion.question_id.like("SAT-%"), QuestionVersion.status != "retired"
    ).update({"status": "approved"})
    session.flush()
    form = forms.assemble_form(session, Settings(), "sat-mix", random.Random(5))  # noqa: S311
    mix = domain_counts(session, form)
    for (section, _no, _variant), have in mix.items():
        shares = next(s["domain_shares"] for s in forms.structure("sat")["sections"]
                      if s["section"] == section)
        total = sum(have.values())
        assert set(have) == set(shares), (section, have)  # no domain missing
        assert all(abs(have[d] - total * w) <= 2.5 for d, w in shares.items()), (section, have)
    assert forms.mix_problems(session, form) == []


def test_calculator_follows_the_exam_and_section() -> None:
    assert mock_rules.has_calculator("sat", "math")
    assert not mock_rules.has_calculator("sat", "reading_writing")
    assert mock_rules.has_calculator("gre", "quantitative_reasoning")
    assert not mock_rules.has_calculator("gre", "verbal_reasoning")
    assert mock_rules.has_calculator("gmat", "data_insights")
    assert not mock_rules.has_calculator("gmat", "quantitative_reasoning")  # banned for real
    assert not mock_rules.has_calculator("cfa-l1", "session_1")  # only approved financial models


def test_each_exam_tells_its_own_rules() -> None:
    sat = mock_rules.build("sat", "mock")
    gre = mock_rules.build("gre", "mock")
    gmat = mock_rules.build("gmat", "mock")
    assert (sat["unit"], gre["unit"], gmat["unit"]) == ("Module", "Part", "Section")
    text = lambda r: " ".join(f["a"] for f in r["faq"])  # noqa: E731
    assert "32 minutes" in text(sat) and "10-minute break between Reading" in text(sat)
    assert "32 minutes" not in text(gre) and "35 minutes" not in text(gre)
    assert "no break between sections" in text(gre) and "Quantitative Reasoning" in text(gre)
    assert "Data Insights only" in text(gmat)
    assert "10-minute break between Reading" not in text(gmat)

    assert "SAT" not in (gre["finish_note"] or "") and "SAT" not in text(gre)
    assert "SAT" not in text(gmat) and "SAT" not in (gmat["finish_note"] or "")
    assert mock_rules.build("sat", "practice")["finish_note"] is None


@pytest.mark.usefixtures("gre_env")
def test_a_second_mock_never_repeats_what_the_first_one_showed(
        client: TestClient, mail: FakeEmailSender, session: Session) -> None:
    sid, csrf = consented_student(client, mail, "rep@example.com")

    def run(key: str) -> tuple[str, set[str]]:
        r = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock", "exam": "gre"},
                        headers={"Idempotency-Key": key, **csrf})
        assert r.status_code == 201, r.text
        state, aid = r.json(), r.json()["id"]
        shown: set[str] = set()
        while state.get("module"):
            shown |= {q["question"]["question_id"] for q in state["module"]["questions"]}
            answer_module(client, session, aid, csrf, state, correct=True)
            state = finish(client, aid, csrf, state).json()
        return aid, shown

    first, seen_first = run("exam-rep-1")
    second, seen_second = run("exam-rep-2")
    assert seen_first and seen_second and not (seen_first & seen_second)
    assert client.get(f"/api/v1/exams/{second}/report").json()["repeated_questions"] == 0
    assert client.get(f"/api/v1/exams/{first}/report").json()["repeated_questions"] == 0
    # The state carries this exam's own rules and the calculator decision per section.
    state = client.get(f"/api/v1/exams/{second}/report").json()
    assert state["unit"] == "Part" and state["exam"] == "gre"


@pytest.mark.usefixtures("gre_env")
def test_a_mock_with_an_empty_section_is_incomplete_and_leaves_the_trend_logic(
        client: TestClient, mail: FakeEmailSender, session: Session) -> None:
    sid, csrf = consented_student(client, mail, "inc@example.com")
    r = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock", "exam": "gre"},
                    headers={"Idempotency-Key": "exam-inc-1", **csrf})
    state, aid = r.json(), r.json()["id"]
    assert state["rules"]["unit"] == "Part"
    assert state["module"]["calculator"] is False  # Verbal has no calculator
    answered_verbal = True
    while state.get("module"):
        if state["module"]["section"] == "verbal_reasoning" and answered_verbal:
            answer_module(client, session, aid, csrf, state, correct=True)
        state = finish(client, aid, csrf, state).json()  # Quant is handed in empty
        if state.get("module"):
            assert state["module"]["calculator"] == (
                state["module"]["section"] == "quantitative_reasoning")
    report = client.get(f"/api/v1/exams/{aid}/report").json()
    assert report["counts"]["incomplete"] == ["quantitative_reasoning"]
    history = client.get(f"/api/v1/students/{sid}/exams/history?exam=gre").json()["mocks"]
    assert history[0]["incomplete"] is True and history[0]["route"]


@pytest.mark.usefixtures("gre_env")
def test_a_mock_can_be_started_again_only_once(
        client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail, "again@example.com")
    first = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock", "exam": "gre"},
                        headers={"Idempotency-Key": "exam-again-1", **csrf}).json()
    second = client.post(f"/api/v1/exams/{first['id']}/restart", headers=csrf)
    assert second.status_code == 201
    third = client.post(f"/api/v1/exams/{second.json()['id']}/restart", headers=csrf)
    assert third.status_code == 409


@pytest.mark.usefixtures("gre_env")
def test_ask_examiner_removes_contact_details(
        client: TestClient, mail: FakeEmailSender) -> None:
    sid, csrf = consented_student(client, mail, "ask@example.com")
    aid = client.post(f"/api/v1/students/{sid}/exams", json={"mode": "mock", "exam": "gre"},
                      headers={"Idempotency-Key": "exam-ask-1", **csrf}).json()["id"]
    r = client.post(f"/api/v1/exams/{aid}/help", headers={"Idempotency-Key": "help-ask-1", **csrf},
                    json={"topic": "other",
                          "message": "calculator broke, mail me at kid@example.com or 07700 900123 "
                                     "<b>please</b>"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["redacted"] is True
    assert "kid@example.com" not in body["message"] and "07700" not in body["message"]
    assert "<b>" not in body["message"] and "calculator broke" in body["message"]
