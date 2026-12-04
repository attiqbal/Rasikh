"""Built-in tutor v2: skill playbooks, coaching after an answer, walkthrough, safety for minors."""

import json
from dataclasses import replace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.email import FakeEmailSender
from app.modules.ai_gateway import builtin
from app.modules.ai_gateway.tutor import (
    CRISIS_REPLY,
    GroundedContext,
    SkillHelp,
    TrapNote,
    TutorGateway,
    fixed_hint,
    hint_source,
)
from app.modules.curriculum import playbooks
from app.modules.learn import skills
from tests.test_tutor import CTX, Scripted, _open

STUDENT = uuid4()
SKILL = SkillHelp(
    name="Linear equations in one variable", big_idea="Undo the operations in reverse order.",
    hints=("What is being done to x?", "Undo adding first.", "Subtract, then divide."),
    method=("Name the unknown.", "Undo adding.", "Undo multiplying.", "Check."),
    fast_tip="Check what the question asks for.", self_check="Does it make the equation true?")
PUNCT = TrapNote("Broken boundary", "Joins two sentences with a comma alone.",
                 "Is each side a complete sentence?", ("Find the blank.", "Test each side."),
                 caught=4, often=True)
RW = GroundedContext(
    stem="Which choice completes the text?", stimulus="It rained _ we stayed in.",
    options=["A) rained, we", "B) rained; we", "C) rained we", "D) rained, and, we"],
    correct_answer="B", explanation="Two complete sentences need a semicolon here.",
    student_answer="A", matches_key=lambda s: s.strip().upper() == "B",
    rationales={"A": "A comma alone cannot join two sentences.", "C": "Run-on.",
                "D": "Extra comma."},
    skill=SKILL, traps={"A": PUNCT, "C": PUNCT}, confidence="sure")


def coach(message: str = "", step: int = 0, **changes: object) -> builtin.Coached:
    ctx = GroundedContext(**{**RW.__dict__, **changes})  # type: ignore[arg-type]
    return builtin.coach(ctx, message, step)


# ---- skill playbooks ---------------------------------------------------------------------


def test_every_skill_has_a_playbook_with_a_three_step_ladder() -> None:
    books = playbooks.load_exam("sat")
    assert {s.skill_id for s in skills.catalogue()} == set(books)
    for pb in books.values():
        assert len(pb.hints) == 3 and 3 <= len(pb.method) <= 6
        for line in (*pb.hints, *pb.method, pb.big_idea, pb.fast_tip, pb.self_check):
            assert "answer is" not in line.lower() and "the correct choice" not in line.lower()


def test_every_gmat_skill_has_a_playbook_and_is_kept_apart_from_sat() -> None:
    books = playbooks.load_exam("gmat")
    assert {s.skill_id for s in skills.catalogue("gmat")} == set(books)
    assert not set(books) & set(playbooks.load_exam("sat"))
    others = set(playbooks.load_exam("sat")) | set(playbooks.load_exam("gre"))
    assert set(playbooks.load_all()) == set(books) | others
    assert not set(books) & set(playbooks.load_exam("gre"))
    assert playbooks.load_exam("cfa-l1") == {}  # an exam without the file has none
    for pb in books.values():
        assert len(pb.hints) == 3 and 3 <= len(pb.method) <= 6
        for line in (*pb.hints, *pb.method, pb.big_idea, pb.fast_tip, pb.self_check):
            assert "answer is" not in line.lower() and "the correct choice" not in line.lower()


def test_draft_gmat_playbooks_are_hidden_until_released() -> None:
    assert playbooks.load_all()["GM-QR-01"].status == "draft"
    assert playbooks.for_skill(Settings(serve_unreviewed_items=False), "GM-QR-01") is None
    assert playbooks.for_skill(Settings(serve_unreviewed_items=True), "GM-QR-01") is not None


def test_draft_playbooks_are_only_served_in_a_private_test(monkeypatch: pytest.MonkeyPatch) -> None:
    # The committed playbooks were released on 2026-12-03, so they always show ...
    assert playbooks.load_all()["RW-SEC-01"].status == "approved"
    assert playbooks.for_skill(Settings(serve_unreviewed_items=False), "RW-SEC-01") is not None
    # ... and a draft one still only shows in a private test.
    draft = {k: replace(v, status="draft") for k, v in playbooks.load_all().items()}
    monkeypatch.setattr(playbooks, "load_all", lambda: draft)
    assert playbooks.for_skill(Settings(serve_unreviewed_items=False), "RW-SEC-01") is None
    assert playbooks.for_skill(Settings(serve_unreviewed_items=True), "RW-SEC-01") is not None
    assert playbooks.for_skill(Settings(serve_unreviewed_items=True), "NOPE") is None


def test_hints_come_from_the_item_then_the_skill_then_generic_wording() -> None:
    item_only = GroundedContext(**{**CTX.__dict__, "hints": ("Own hint.",), "skill": SKILL})
    assert (fixed_hint(item_only, 1), hint_source(item_only, 1)) == ("Own hint.", "stored")
    assert (fixed_hint(item_only, 2), hint_source(item_only, 2)) == ("Undo adding first.", "skill")
    assert hint_source(CTX, 3) == "generic"


# ---- coaching after an answer -------------------------------------------------------------


def test_the_opener_names_the_choice_the_trap_and_the_students_habit() -> None:
    out = coach()
    assert out.text.startswith('You picked A ("rained, we"). What went wrong: a comma alone')
    assert '"Broken boundary" trap' in out.text
    assert "caught you 4 times" in out.text and "Is each side a complete sentence?" in out.text
    assert RW.explanation not in out.text  # the page already shows it
    labels = [s.label for s in out.suggestions]
    assert labels[0] == "Walk me through it" and "Show me the trap" in labels
    assert len(labels) <= 4


def test_a_right_guess_gets_the_reason_and_a_speed_tip() -> None:
    out = coach(student_answer="B", confidence="guess")
    assert 'You got it: B ("rained; we") is right.' in out.text
    assert "guessing" in out.text and RW.explanation in out.text
    assert "Speed tip: Check what the question asks for." in out.text


def test_the_walkthrough_shows_one_step_at_a_time_and_ends_with_this_question() -> None:
    first = coach("walk me through it")
    assert "Step 1 of 5: Name the unknown." in first.text and "Undo adding." not in first.text
    nxt = first.suggestions[0]
    assert (nxt.label, nxt.step) == ("Next step", 1)
    second = coach(nxt.message, nxt.step)
    assert "Step 2 of 5: Undo adding." in second.text and "Name the unknown" not in second.text
    last = coach("next step", 4)
    assert f"For this question: {RW.explanation}" in last.text
    assert "Next step" not in [s.label for s in last.suggestions]
    assert "Step 9" not in coach("next step", 9).text  # past the end: stays on the last step


def test_item_steps_beat_the_skill_method_in_a_walkthrough() -> None:
    out = coach("how do I solve it", steps=("Start at 2.", "Count on 5."))
    assert "Step 1 of 2: Start at 2." in out.text


@pytest.mark.parametrize(("message", "expected"), [
    ("why are the others wrong?", 'D ("rained, and, we") is not correct: extra comma.'),
    ("what's the trap?", "How to stay safe:\n1. Find the blank."),
    ("i dont get it", "In one line: Undo the operations in reverse order."),
    ("how do I do these faster", "Speed tip: Check what the question asks for."),
    ("can I get another one like this", "Try 3 like this"),
    ("is there a video", "Open the lesson"),
    ("are you a real person?", "I don't use AI"),
    ("thanks!", "Anytime."),
    ("why is C right", 'C ("rained we") is not correct: run-on.'),
    ("semicolon", "Two complete sentences need a semicolon here."),
])
def test_the_built_in_tutor_answers_what_was_asked(message: str, expected: str) -> None:
    assert expected in coach(message).text


def test_stress_gets_reassurance_and_a_small_next_step() -> None:
    out = coach("i'm so stupid, I'm going to fail the SAT")
    assert out.text.startswith(builtin.STRESS_LINE) and "do just the first step" in out.text
    mixed = coach("this is too hard, why is A wrong")
    assert mixed.text.startswith(builtin.STRESS_LINE) and "comma alone" in mixed.text


@pytest.mark.parametrize("message", [
    "add me on snap", "my insta is sam_123", "can we meet up", "my name is Sam Lee",
    "text me on [number]",
])
def test_personal_details_get_a_reminder(message: str) -> None:
    assert coach(message).text == builtin.PERSONAL_REPLY


@pytest.mark.parametrize("message", [
    "kms", "i wanna die", "thinking about unaliving myself", "i keep cutting myself",
    "I'm being bullied at school", "i don't want to be here anymore", "my dad hits me",
])
def test_teen_phrasings_of_harm_get_the_caring_reply(session: Session, message: str) -> None:
    spy = Scripted({"reply": "x"})
    reply = TutorGateway(session, spy, "m").ask(STUDENT, None, RW, "explain", 0, message)  # type: ignore[arg-type]
    assert (reply.outcome, reply.text) == ("refused", CRISIS_REPLY) and not spy.calls
    assert reply.suggestions[0].message == "back to the question"


@pytest.mark.parametrize("message", [
    "this question is killing me", "how do I cut the fraction in half", "why did the plant die",
])
def test_ordinary_words_are_not_treated_as_harm(session: Session, message: str) -> None:
    reply = TutorGateway(session, None, "m").ask(STUDENT, None, RW, "explain", 0, message)
    assert reply.outcome == "served"


# ---- the AI path --------------------------------------------------------------------------


def test_the_ai_sees_skill_and_ladder_before_answering_but_never_traps(session: Session) -> None:
    spy = Scripted({"reply": "What joins two sentences?", "stated_answer": None})
    before = GroundedContext(**{**RW.__dict__, "student_answer": None, "traps": {},
                                "rationales": {}})
    TutorGateway(session, spy, "m").ask(STUDENT, None, before, "hint", 2)  # type: ignore[arg-type]
    sent = spy.calls[0].user
    assert "METHOD: Name the unknown." in sent and "HINT_LADDER (you are at level 2)" in sent
    assert "TRAPS:" not in sent and "KEY:" not in sent and "WHY_WRONG" not in sent


def test_after_answering_the_ai_sees_traps_habits_and_confidence(session: Session) -> None:
    spy = Scripted({"reply": "A comma alone is tempting.", "stated_answer": None})
    reply = TutorGateway(session, spy, "m").ask(STUDENT, None, RW, "explain", 0)  # type: ignore[arg-type]
    sent = spy.calls[0].user
    assert "TRAPS: A: Broken boundary" in sent
    assert "STUDENT_OFTEN_CAUGHT_BY: Broken boundary" in sent
    assert "STUDENT_CONFIDENCE: sure" in sent and "WHY_WRONG: A: A comma alone" in sent
    assert reply.source == "ai" and reply.suggestions  # taps are offered with AI replies too


# ---- through the API ----------------------------------------------------------------------


def _first(session: Session, set_id: str) -> tuple[str, dict[str, object]]:
    vid, content = session.execute(text(
        "select v.id, v.content from assessment_practice_items i join "
        "question_bank_question_versions v on v.id = i.question_version_id "
        "where i.practice_set_id = :s and i.position = 1"), {"s": set_id}).one()
    return str(vid), content


def test_reading_items_without_hints_get_the_skill_ladder_and_then_the_lesson(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, set_id, _csrf = _open(client, mail, session, tutor_consent=False, access="off",
                               status="draft")
    _vid, content = _first(session, set_id)
    assert not content.get("hints")
    h1 = client.get(f"/api/v1/practice-sets/{set_id}/items/1/hint?level=1").json()
    skill = playbooks.load_all()["RW-SEC-01"]
    assert (h1["text"], h1["source"], h1["links"]) == (skill.hints[0], "skill", [])
    h3 = client.get(f"/api/v1/practice-sets/{set_id}/items/1/hint?level=3").json()
    assert h3["text"] == skill.hints[2]
    assert [link["kind"] for link in h3["links"]] == ["lesson"]  # no trap or answer hints
    assert h3["links"][0]["href"] == f"/app/s/{sid}/lessons/LESSON-RW-SEC-01"


def test_after_a_miss_the_tutor_offers_taps_and_links(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, set_id, csrf = _open(client, mail, session, tutor_consent=False, access="off",
                              status="draft")
    _vid, content = _first(session, set_id)
    key = str(content["correct_answer"])
    wrong = next(x for x in "ABCD" if x != key)
    client.put(f"/api/v1/practice-sets/{set_id}/items/1", json={"answer": wrong,
                                                                 "confidence": "sure"},
               headers=csrf)
    r = client.post(f"/api/v1/practice-sets/{set_id}/items/1/tutor",
                    json={"mode": "explain", "message": ""},
                    headers={"Idempotency-Key": "coach-open-1", **csrf}).json()
    assert r["source"] == "builtin" and r["prompt_version"] == "builtin-v2"
    assert r["reply"].startswith(f"You picked {wrong} (")
    kinds = [link["kind"] for link in r["links"]]
    assert kinds[-2:] == ["lesson", "practice"] and r["links"][-1]["skill_id"] == "RW-SEC-01"
    if content.get("distractor_traps"):
        assert kinds[0] == "trap"
    walk = next(s for s in r["suggestions"] if s["label"] == "Walk me through it")
    step = client.post(f"/api/v1/practice-sets/{set_id}/items/1/tutor",
                       json={"mode": "explain", "message": walk["message"], "step": 0},
                       headers={"Idempotency-Key": "coach-walk-1", **csrf}).json()
    assert "Step 1 of" in step["reply"] and step["suggestions"][0]["step"] == 1
    assert json.dumps(r).count(key) >= 1  # the answer is fine to name once answered
