"""WS12 thinking skills: the framework file, calibration-v1, spacing-v1 and the safe defaults of
its settings. Pure rules, no database."""

import copy
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import pytest

from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, RegistryError
from app.modules.thinking_skills import calibration, framework, spacing

T = datetime(2026, 9, 6, 6, 0, tzinfo=UTC)  # 09:00 Sunday in Doha


@dataclass(frozen=True)
class Row:
    standard_id: uuid.UUID
    is_correct: bool
    at: datetime
    tier: str = "practice"
    rapid_guess: bool = False
    confidence: str | None = None


# ---- the framework ---------------------------------------------------------------------------

def test_the_framework_file_is_complete_and_bilingual() -> None:
    fw = framework.load()
    assert fw.version == "thinking-framework-v1"
    assert fw.text_status["ar"] == "needs_review"  # Arabic is checked by a teacher before use
    assert len(fw.moves) == 12 and len(fw.routines) == 10
    for m in fw.moves:
        assert m.name["ar"] and m.name["en"] and m.prompt["ar"] and m.prompt["en"]
        assert set(m.competencies) <= framework.QNCF
    for r in fw.routines:
        assert len(r.steps["ar"]) == len(r.steps["en"]) >= 3
    # Every grade from KG to 12 has moves and routines.
    for grade in range(13):
        assert fw.moves_for(grade) and fw.routines_for(grade)


def test_moves_follow_a_standards_qncf_competencies() -> None:
    fw = framework.load()
    creative = {m.code for m in fw.moves_for(5, ["creative_thinking"])}
    assert creative == {"other_ways", "improve_idea"}
    routines = {r.code for r in fw.routines_for(5, creative)}
    assert "improve_it" in routines and "predict_observe_explain" not in routines
    assert fw.moves_for(5, ["numeracy"]) == []  # no move claims numeracy


def test_the_framework_refuses_one_language_unknown_codes_and_bad_routines() -> None:
    raw = json.loads(framework.PATH.read_text(encoding="utf-8"))
    bad = copy.deepcopy(raw)
    bad["moves"][0]["prompt"]["ar"] = ""
    with pytest.raises(framework.FrameworkError):
        framework.parse(bad)
    bad = copy.deepcopy(raw)
    bad["moves"][0]["competencies"] = ["iq"]
    with pytest.raises(framework.FrameworkError):
        framework.parse(bad)
    bad = copy.deepcopy(raw)
    bad["routines"][0]["moves"] = ["brain_training"]
    with pytest.raises(framework.FrameworkError):
        framework.parse(bad)
    bad = copy.deepcopy(raw)
    bad["routines"][0]["steps"]["ar"] = bad["routines"][0]["steps"]["ar"][:-1]
    with pytest.raises(framework.FrameworkError):
        framework.parse(bad)


def test_no_score_label_or_style_in_the_framework() -> None:
    text = framework.PATH.read_text(encoding="utf-8").lower()
    for word in ("iq", "gifted", "learning style", "visual learner", "score", "rank",
                 "leaderboard"):
        assert f'"{word}' not in text and f" {word} " not in text


# ---- calibration-v1 ----------------------------------------------------------------------------

def _answers(level: str, right: int, wrong: int) -> list[Row]:
    s = uuid.uuid4()
    return ([Row(s, True, T, confidence=level)] * right
            + [Row(s, False, T, confidence=level)] * wrong)


def test_calibration_waits_for_enough_answers() -> None:
    c = calibration.calibrate(_answers("sure", 3, 6), T, min_answers=20)
    assert c.message == "not_enough" and c.total == 9
    assert c.method_version == "calibration-v1"


def test_overconfidence_asks_the_pupil_to_check_sure_answers() -> None:
    rows = _answers("sure", 4, 8) + _answers("think", 5, 5)
    c = calibration.calibrate(rows, T, min_answers=20)
    assert c.message == "check_sure" and c.params()["sure_n"] == 12


def test_underconfidence_says_you_know_more_than_you_think() -> None:
    rows = _answers("sure", 9, 1) + _answers("guess", 8, 2)
    assert calibration.calibrate(rows, T, 20).message == "trust_yourself"


def test_well_matched_and_neutral_messages() -> None:
    rows = _answers("sure", 9, 1) + _answers("guess", 2, 8)
    assert calibration.calibrate(rows, T, 20).message == "well_matched"
    rows = _answers("think", 10, 10)
    assert calibration.calibrate(rows, T, 20).message == "keep_noticing"


def test_calibration_ignores_checks_rapid_guesses_unmarked_and_old_answers() -> None:
    s = uuid.uuid4()
    rows = ([Row(s, False, T, tier="school_check", confidence="sure")] * 10
            + [Row(s, False, T, rapid_guess=True, confidence="sure")] * 10
            + [Row(s, False, T)] * 10
            + [Row(s, False, T - timedelta(days=61), confidence="sure")] * 10)
    assert calibration.calibrate(rows, T, 10).total == 0


# ---- spacing-v1 ----------------------------------------------------------------------------------

def _day(s: uuid.UUID, d: int, right: int, wrong: int = 0) -> list[Row]:
    at = T + timedelta(days=d)
    return [Row(s, True, at)] * right + [Row(s, False, at)] * wrong


def test_a_secured_standard_comes_back_at_growing_gaps() -> None:
    s = uuid.uuid4()
    rows = _day(s, 0, 3) + _day(s, 1, 2) + _day(s, 4, 2) + _day(s, 11, 2)
    st = spacing.schedule(rows)[s]
    assert st.step == 3 and st.due_on == date(2026, 9, 17) + timedelta(days=14)
    assert st.method_version == "spacing-v1"


def test_cramming_before_the_due_day_earns_no_step() -> None:
    s = uuid.uuid4()
    rows = _day(s, 0, 3) + _day(s, 1, 3) + _day(s, 2, 3) + _day(s, 3, 3)  # step 1 due day 4
    assert spacing.schedule(rows)[s].step == 1


def test_a_weak_day_sends_the_standard_back_to_the_start() -> None:
    s = uuid.uuid4()
    rows = _day(s, 0, 3) + _day(s, 1, 2) + _day(s, 4, 2) + _day(s, 6, 1, 2)
    st = spacing.schedule(rows)[s]
    assert st.step == 0 and st.due_on == date(2026, 9, 13)


def test_standards_join_only_when_secured_and_rapid_guesses_do_not_count() -> None:
    s, t, u = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    rows = (_day(s, 0, 1, 2) + [Row(t, True, T)]  # weak, and too few answers
            + [Row(u, True, T, rapid_guess=True)] * 4)
    assert spacing.schedule(rows) == {}


def test_due_lists_the_most_overdue_first_up_to_the_limit() -> None:
    a, b, c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    states = spacing.schedule(_day(a, 0, 2) + _day(b, 2, 2) + _day(c, 9, 2))
    due = spacing.due(states.values(), date(2026, 9, 10), limit=2)
    assert [d.standard_id for d in due] == [a, b]
    assert spacing.due(states.values(), date(2026, 9, 6), limit=3) == []


# ---- settings ------------------------------------------------------------------------------------

def test_thinking_settings_are_registered_with_safe_defaults() -> None:
    loader.load()
    d = {k: REGISTRY.get(k) for k in (
        "thinking.reflection_prompts", "thinking.reflection_notes",
        "thinking.reflection_notes_min_grade", "thinking.parents_see_reflections",
        "thinking.teacher_sees_reflections", "thinking.calibration_feedback",
        "thinking.recall_warmup", "thinking.spacing_method", "thinking.routines")}
    assert d["thinking.reflection_notes"].default is False  # under-13 safe: taps only
    assert d["thinking.parents_see_reflections"].default is False
    assert d["thinking.reflection_notes_min_grade"].default == 8
    with pytest.raises(RegistryError):
        d["thinking.reflection_notes_min_grade"].check_value(6)  # never below grade 7
    with pytest.raises(RegistryError):
        d["thinking.spacing_method"].check_value("brain-training-v1")
    assert all(x.owner == "WS12" for x in d.values())
