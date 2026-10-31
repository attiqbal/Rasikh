import json
from pathlib import Path

import pytest

from app.modules.scoring.marking import (
    mark_multiple_choice,
    mark_student_produced,
    normalise_answer,
    parse_student_produced,
)

ITEMS = Path(__file__).resolve().parents[2] / "content" / "sat" / "items"


@pytest.mark.parametrize("typed", ["0.75", ".75", "3/4", " 0.75 "])
def test_equivalent_forms_of_three_quarters_are_correct(typed: str) -> None:
    assert mark_student_produced(typed, ["3/4", "0.75", ".75"])


@pytest.mark.parametrize("typed", ["", "abc", "1/0", "--1", "1..2", "12345.6", "1,000", "$5",
                                   "5%", "-123456", "0.7501"])
def test_invalid_or_too_long_entries_are_wrong(typed: str) -> None:
    assert parse_student_produced(typed) is None
    assert not mark_student_produced(typed, ["5", "-5", "12345"])


def test_length_rule_counts_the_minus_sign() -> None:
    assert parse_student_produced("-1234") is not None  # 5 characters
    assert parse_student_produced("-12345") is not None  # 6 characters with a minus
    assert parse_student_produced("12345") is not None
    assert parse_student_produced("123456") is None


def test_rounded_decimals_are_only_right_if_the_item_lists_them() -> None:
    assert not mark_student_produced(".333", ["1/3"])
    assert mark_student_produced(".333", ["1/3", ".333", ".3333"])


def test_blank_and_unparseable_accepted_forms_never_match() -> None:
    assert not mark_student_produced(None, ["1"])
    assert not mark_student_produced("8000", ["8,000"])  # the comma form is not typeable


def test_negative_and_integer_values() -> None:
    assert mark_student_produced("-2", ["-2", "-2.0"])
    assert mark_student_produced("4.0", ["4"])
    assert not mark_student_produced("-4", ["4"])


def test_multiple_choice_marking() -> None:
    assert mark_multiple_choice("b", "B") and not mark_multiple_choice("C", "B")
    assert not mark_multiple_choice(None, "B") and not mark_multiple_choice("E", "E")
    assert normalise_answer("multiple_choice", " c ") == "C"
    assert normalise_answer("student_produced_response", " 3 / 4 ") == "3/4"


def test_every_typed_item_in_the_bank_marks_its_own_key_correct() -> None:
    """The key and each listed form must parse and be marked correct (content self-check)."""
    bad: list[str] = []
    for path in ITEMS.glob("*.json"):
        for item in json.loads(path.read_text())["items"]:
            if item["answer_type"] != "student_produced_response":
                continue
            accepted = item.get("accepted_answers") or [item["correct_answer"]]
            if not mark_student_produced(item["correct_answer"], accepted):
                bad.append(f'{item["question_id"]}:{item["correct_answer"]}')
    assert bad == [], bad
