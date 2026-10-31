# ruff: noqa: E501
"""Evidence spans and distractor trap types on Reading and Writing items."""
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import jsonschema
import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "bank"))

from rw_build import TRAPS  # noqa: E402

ITEMS = [
    it
    for f in sorted((REPO / "content/sat/items").glob("rw-candidate-*.json"))
    for it in json.loads(f.read_text())["items"]
]
SCHEMA = json.loads((REPO / "content/sat/blueprint/question.schema.json").read_text())
WITH_SPANS = [it for it in ITEMS if "evidence_span" in it]
WITH_TRAPS = [it for it in ITEMS if "distractor_traps" in it]


def test_enough_items_carry_spans_and_traps() -> None:
    assert len(WITH_SPANS) >= 60
    assert len(WITH_TRAPS) >= 540


def test_items_with_the_new_fields_still_match_the_schema() -> None:
    for it in WITH_SPANS + WITH_TRAPS:
        jsonschema.validate(it, SCHEMA)


def test_spans_sit_inside_the_stimulus_and_do_not_highlight_everything() -> None:
    for it in WITH_SPANS:
        text, spans = it["stimulus"], it["evidence_span"]
        assert spans == sorted(spans, key=lambda s: s["start"]), it["question_id"]
        covered = 0
        last_end = 0
        for s in spans:
            assert last_end <= s["start"] < s["end"] <= len(text), it["question_id"]
            assert text[s["start"] : s["end"]].strip() == text[s["start"] : s["end"]], it["question_id"]
            covered += s["end"] - s["start"]
            last_end = s["end"]
        # A span that marks nearly the whole text tells the student nothing.
        assert covered / len(text) < 0.7, (it["question_id"], covered / len(text))


def test_traps_name_exactly_the_wrong_options_with_known_codes() -> None:
    for it in WITH_TRAPS:
        wrong = {"A", "B", "C", "D"} - {it["correct_answer"]}
        assert set(it["distractor_traps"]) == wrong, it["question_id"]
        assert all(code in TRAPS for code in it["distractor_traps"].values()), it["question_id"]


def test_trap_codes_agree_with_the_rationale_shown_after_answering() -> None:
    """The code is recovered from the stock rationale, so a stock rationale must be the one for that code."""
    for it in WITH_TRAPS:
        for letter, code in it["distractor_traps"].items():
            rationale = it["distractor_rationales"][letter]
            assert rationale == TRAPS[code] or (code == "rel" and re.match(r"^'[^']+' signals ", rationale)), it["question_id"]


def test_new_fields_are_not_shown_while_answering() -> None:
    """Spans point at the support and traps name the mistake: both stay on the server until the answer is in."""
    service = pytest.importorskip("app.modules.question_bank.service")
    if not hasattr(service, "SHOWN_FIELDS"):
        pytest.skip("needs the allow-list in question_bank.service")
    item = next(it for it in WITH_SPANS if "distractor_traps" in it)
    qv = SimpleNamespace(question_id=item["question_id"], answer_type=item["answer_type"], status="approved", content=item)
    shown = service.public_view(qv)  # type: ignore[arg-type]
    for field in ("evidence_span", "distractor_traps", "distractor_rationales", "correct_answer"):
        assert field not in shown, field
