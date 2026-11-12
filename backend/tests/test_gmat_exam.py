"""GMAT mock: question-by-question sections, review and edit, optional break, section order."""

import json
import random
from collections.abc import Iterator
from math import ceil
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.modules.assessment import adaptive, forms
from app.modules.assessment import exam as ex
from app.modules.assessment.exam_api import get_exam
from app.modules.assessment.models import FormItem, FormModule, FormRouting
from app.modules.curriculum import exams
from app.modules.identity.service import IdentityService
from app.modules.question_bank import importer
from app.modules.question_bank.models import QuestionVersion
from app.modules.scoring import gmat_flow
from tests.test_exam import FORBIDDEN, Clock, key_of, put
from tests.test_practice import consented_student

ORDER = ["verbal_reasoning", "quantitative_reasoning", "data_insights"]
SIZES = {"quantitative_reasoning": 21, "verbal_reasoning": 23, "data_insights": 20}


# ---- pure rules -------------------------------------------------------------------------
def test_pick_takes_the_nearest_unused_band_easier_first() -> None:
    pool = [adaptive.PoolItem(0, 5), adaptive.PoolItem(1, 3), adaptive.PoolItem(2, 4),
            adaptive.PoolItem(3, 4)]
    assert adaptive.pick(pool, set(), 4) == 2  # lowest position on a tie
    assert adaptive.pick(pool, {2, 3}, 4) == 1  # 3 and 5 are equally near: easier first
    assert adaptive.pick(pool, {0, 1, 2, 3}, 4) is None


def test_a_section_mixes_question_types_within_one_band_of_the_target() -> None:
    pool = [adaptive.PoolItem(p, 4, "DS") for p in range(10)]
    pool += [adaptive.PoolItem(10, 5, "TA"), adaptive.PoolItem(11, 2, "GI")]
    assert adaptive.pick(pool, {0}, 4) == 10  # DS served once, TA not yet, one band away
    assert adaptive.pick(pool, {0, 10}, 4) == 1  # GI is two bands away: too far
    assert adaptive.pick(pool, {0, 10}, 3) == 11  # but for band 3 it is near enough


def test_the_same_answers_always_serve_the_same_questions() -> None:
    pool = [adaptive.PoolItem(p, 1 + p % 7) for p in range(30)]

    def run(results: list[bool]) -> list[int]:
        s = adaptive.start_state(pool, 10)
        for ok in results:
            if s["phase"] != adaptive.ANSWERING:
                break
            s = adaptive.advance(s, pool, ok, {})
        return list(s["served"])

    answers = [True, True, False, True, False, False, True, True, True, False]
    assert run(answers) == run(answers)
    assert run([True] * 10) != run([False] * 10)
    s = adaptive.start_state(pool, 3)
    for _ in range(3):
        s = adaptive.advance(s, pool, True, {})
    assert s["phase"] == adaptive.REVIEW and len(s["served"]) == 3


# ---- form assembly ----------------------------------------------------------------------
def _fill_gmat(session: Session) -> None:
    importer.import_items(session, importer.load_dir(exams.content_dir("gmat") / "items"),
                          "gmat")
    session.query(QuestionVersion).filter(
        QuestionVersion.question_id.like("GM-%"),
        QuestionVersion.status != "retired").update({"status": "approved"})
    session.flush()


def test_a_gmat_form_holds_one_pool_per_section(session: Session) -> None:
    _fill_gmat(session)
    form = forms.assemble_form(session, Settings(), "gmat-test-1", random.Random(1),  # noqa: S311
                               exam="gmat")
    assert form.exam_code == "gmat"
    mods = session.query(FormModule).filter(FormModule.form_id == form.id).all()
    assert sorted(m.section for m in mods) == sorted(SIZES)
    for m in mods:
        assert (m.module_no, m.variant, m.allowed_seconds) == (1, "standard", 45 * 60)
        want = sum(forms.pool_sizes(SIZES[m.section]).values())
        count = session.query(FormItem).filter(FormItem.form_module_id == m.id).count()
        assert count == want >= 1.4 * SIZES[m.section]
    for r in session.query(FormRouting).filter(FormRouting.form_id == form.id):
        assert r.routing_policy_version == gmat_flow.GMAT_ROUTING_VERSION
        assert r.inputs["questions"] == SIZES[r.section]


# ---- running a mock ---------------------------------------------------------------------
@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def gmat_env(session: Session, mail: FakeEmailSender, clock: Clock) -> Iterator[None]:
    _fill_gmat(session)
    settings = Settings(serve_unreviewed_items=True)
    from app.main import app
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_exam] = lambda: ex.ExamService(
        session, IdentityService(session, mail, settings), settings, random.Random(7), clock)  # noqa: S311
    yield


def start(client: TestClient, mail: FakeEmailSender, order: list[str] | None = ORDER,
          email: str = "gm@example.com") -> tuple[str, dict[str, str], Any]:
    sid, csrf = consented_student(client, mail, email)
    body: dict[str, Any] = {"mode": "mock", "exam": "gmat"}
    if order is not None:
        body["section_order"] = order
    r = client.post(f"/api/v1/students/{sid}/exams", json=body,
                    headers={"Idempotency-Key": f"gmat-{email}", **csrf})
    return sid, csrf, r


def wrong(key: str, kind: str) -> str:
    parts = key.split("|")
    first = parts[0]
    parts[0] = {"Y": "N", "N": "Y"}.get(first, "B" if first == "A" else "A")
    return "|".join(parts)


def difficulty(session: Session, aid: str, section: str, position: int) -> int:
    return int(session.execute(text(
        "select v.difficulty from assessment_module_attempts m "
        "join assessment_form_items i on i.form_module_id = m.form_module_id "
        "join question_bank_question_versions v on v.id = i.question_version_id "
        "where m.exam_attempt_id = :a and m.section = :s and i.position = :p"),
        {"a": aid, "s": section, "p": position}).scalar_one())


def answer_current(client: TestClient, session: Session, aid: str, csrf: dict[str, str],
                   state: dict[str, Any], correct: bool) -> dict[str, Any]:
    mod = state["module"]
    pos = mod["adaptive"]["current"]
    key, kind = key_of(session, aid, mod["section"], 1, pos)
    r = put(client, aid, csrf, mod["section"], 1, pos, key if correct else wrong(key, kind))
    assert r.status_code == 200 and r.json()["accepted"], r.text
    nxt = client.post(f"/api/v1/exams/{aid}/next", headers=csrf,
                      json={"section": mod["section"], "module_no": 1, "after": pos})
    assert nxt.status_code == 200, nxt.text
    return dict(nxt.json())


def finish(client: TestClient, aid: str, csrf: dict[str, str], section: str) -> Any:
    return client.post(f"/api/v1/exams/{aid}/modules/finish", headers=csrf,
                       json={"section": section, "module_no": 1}).json()


@pytest.mark.usefixtures("gmat_env")
def test_a_gmat_section_serves_one_question_at_a_time_and_adapts(
    client: TestClient, mail: FakeEmailSender, session: Session, clock: Clock
) -> None:
    _sid, csrf, r = start(client, mail)
    assert r.status_code == 201, r.text
    state, aid = r.json(), r.json()["id"]
    assert state["section_order"] == ORDER and "not an official GMAT score" in state["label"]
    mod = state["module"]
    assert mod["section"] == "verbal_reasoning" and len(mod["questions"]) == 1
    assert mod["adaptive"] == {"phase": "answering", "total": 23, "served": 1,
                               "current": mod["questions"][0]["position"], "edits_left": 3,
                               "policy": gmat_flow.GMAT_ROUTING_VERSION}
    dumped = json.dumps(state)
    assert not any(f'"{f}"' in dumped for f in FORBIDDEN) and "bands" not in dumped
    first = mod["adaptive"]["current"]
    assert difficulty(session, aid, "verbal_reasoning", first) == gmat_flow.START_BAND

    # Next before answering is refused; the next question is not visible yet.
    no = client.post(f"/api/v1/exams/{aid}/next", headers=csrf,
                     json={"section": "verbal_reasoning", "module_no": 1, "after": first})
    assert no.status_code == 409 and no.json()["detail"]["error"] == "answer_required"
    assert put(client, aid, csrf, "verbal_reasoning", 1, first + 1000, "A").status_code == 404

    state = answer_current(client, session, aid, csrf, state, correct=True)
    second = state["module"]["adaptive"]["current"]
    assert second != first and state["module"]["adaptive"]["served"] == 2
    assert difficulty(session, aid, "verbal_reasoning", second) == gmat_flow.next_band(
        gmat_flow.START_BAND, True)
    # A repeated Next (same `after`) changes nothing.
    again = client.post(f"/api/v1/exams/{aid}/next", headers=csrf,
                        json={"section": "verbal_reasoning", "module_no": 1, "after": first})
    assert again.json()["module"]["adaptive"]["current"] == second
    # No going back while answering: an earlier answer is locked.
    locked = put(client, aid, csrf, "verbal_reasoning", 1, first, "E", revision=2).json()
    assert locked == {"accepted": False, "reason": "locked", "revision": 2}

    while state["module"]["adaptive"]["phase"] == "answering":
        state = answer_current(client, session, aid, csrf, state, correct=False)
    ad = state["module"]["adaptive"]
    assert (ad["phase"], ad["served"], ad["current"]) == ("review", 23, None)
    assert len(state["module"]["questions"]) == 23
    assert len({q["position"] for q in state["module"]["questions"]}) == 23

    # Review and edit: three answer changes, then no more.
    qs = state["module"]["questions"]
    for n, q in enumerate(qs[1:5]):
        key, _kind = key_of(session, aid, "verbal_reasoning", 1, q["position"])
        res = put(client, aid, csrf, "verbal_reasoning", 1, q["position"], key, revision=5).json()
        if n < 3:
            assert res["accepted"], res
        else:
            assert res == {"accepted": False, "reason": "edit_limit", "revision": 5}
    view = client.get(f"/api/v1/exams/{aid}").json()
    assert view["module"]["adaptive"]["edits_left"] == 0
    # Flagging (bookmark) is not an edit.
    q = qs[10]
    flag = put(client, aid, csrf, "verbal_reasoning", 1, q["position"], q["answer"],
               revision=6, flagged=True).json()
    assert flag["accepted"]

    # Section 1 done: the optional break is offered and can be skipped at once.
    state = finish(client, aid, csrf, "verbal_reasoning")
    assert state["status"] == "break" and state["break_optional"] is True
    assert state["can_end_break_early"] is True and state["sections_done"] == ["verbal_reasoning"]
    state = client.post(f"/api/v1/exams/{aid}/sections/begin", headers=csrf).json()
    assert state["status"] == "in_progress"
    assert state["module"]["section"] == "quantitative_reasoning"
    state = finish(client, aid, csrf, "quantitative_reasoning")
    # The break was skipped, so it is offered again after section 2; this time it is taken.
    assert state["status"] == "break"
    clock.advance(minutes=16)  # break over, plus the grace before the section starts by itself
    state = client.get(f"/api/v1/exams/{aid}").json()
    assert state["module"]["section"] == "data_insights"
    state = finish(client, aid, csrf, "data_insights")
    assert state["status"] == "scored"

    report = client.get(f"/api/v1/exams/{aid}/report").json()
    assert report["routing_policy_version"] == gmat_flow.GMAT_ROUTING_VERSION
    secs = report["counts"]["sections"]
    assert {s: secs[s]["scored"] for s in secs} == SIZES  # unreached count as wrong
    assert secs["verbal_reasoning"]["correct"] == 4  # one right first, then three edits
    assert secs["quantitative_reasoning"]["correct"] == 0
    assert secs["quantitative_reasoning"]["modules"]["1"]["unreached"] == 20
    assert len([q for q in report["review"] if q["section"] == "verbal_reasoning"]) == 23


@pytest.mark.usefixtures("gmat_env")
def test_time_running_out_counts_unreached_questions_and_a_break_once_taken_is_gone(
    client: TestClient, mail: FakeEmailSender, session: Session, clock: Clock
) -> None:
    _sid, csrf, r = start(client, mail, order=["data_insights", "verbal_reasoning",
                                               "quantitative_reasoning"])
    state, aid = r.json(), r.json()["id"]
    for _ in range(5):
        state = answer_current(client, session, aid, csrf, state, correct=True)
    clock.advance(minutes=46)
    state = client.get(f"/api/v1/exams/{aid}").json()
    assert state["status"] == "break"  # timed out; break offered
    clock.advance(minutes=16)  # break taken in full
    state = client.get(f"/api/v1/exams/{aid}").json()
    assert state["module"]["section"] == "verbal_reasoning"
    state = finish(client, aid, csrf, "verbal_reasoning")
    assert state["status"] == "in_progress"  # one break only
    assert state["module"]["section"] == "quantitative_reasoning"
    clock.advance(minutes=46)
    state = client.get(f"/api/v1/exams/{aid}").json()
    assert state["status"] == "scored"
    report = client.get(f"/api/v1/exams/{aid}/report").json()
    di = report["counts"]["sections"]["data_insights"]
    assert (di["correct"], di["scored"]) == (5, 20)
    assert di["modules"]["1"]["unreached"] == 20 - 6
    assert di["modules"]["1"]["close_reason"] == "timeout"
    kinds = {q["question"]["answer_type"] for q in report["review"]
             if q["section"] == "data_insights"}
    assert len(kinds) >= 3, kinds  # Data Insights mixes its question types



@pytest.mark.usefixtures("gmat_env")
def test_section_order_must_name_each_section_once_and_defaults_when_missing(
    client: TestClient, mail: FakeEmailSender
) -> None:
    _sid, _csrf, r = start(client, mail, order=["data_insights", "data_insights",
                                                "verbal_reasoning"], email="o1@example.com")
    assert r.status_code == 422
    _sid, _csrf, r = start(client, mail, order=None, email="o2@example.com")
    assert r.status_code == 201
    assert r.json()["section_order"] == list(gmat_flow.SECTION_ORDERS[0])


def test_pool_sizes_cover_any_answer_path() -> None:
    for n in SIZES.values():
        sizes = forms.pool_sizes(n)
        # an all-right or all-wrong path climbs or falls through one band: each band must hold
        # more than the questions that path can draw from it
        assert sizes["easy"] + sizes["medium"] >= n and sizes["medium"] + sizes["hard"] >= n
        assert sum(sizes.values()) == sum(ceil(n * s) for s in forms.POOL_SHARE.values())


def test_the_capacity_tool_uses_the_engines_pool_shares() -> None:
    from pathlib import Path
    src = (Path(__file__).resolve().parents[2] / "scripts/bank/mock_capacity.py").read_text()
    assert f"POOL_SHARE = {forms.POOL_SHARE!r}".replace("'", '"') in src
