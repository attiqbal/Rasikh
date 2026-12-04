"""Gates for the Claude-authored Level I items (no network, no models)."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BANK = json.loads((ROOT / "content/cfa-l1/items/authored-001.json").read_text())["items"]
REVIEW = json.loads((ROOT / "content/cfa-l1/review/SOLVES_authored-001.json").read_text())
SKILLS = {s["skill_id"]: s for s in json.loads(
    (ROOT / "content/cfa-l1/blueprint/skills.json").read_text())["skills"]}
BANNED = re.compile(r"\b(all of the above|none of the above|cannot be determined|except)\b", re.I)


def test_size_unique_and_reviewed() -> None:
    ids = [i["question_id"] for i in BANK]
    assert len(ids) == len(set(ids)) == REVIEW["kept"] >= 200
    assert len({i["stem"] for i in BANK}) == len(BANK)
    assert len(REVIEW["solvers"]) >= 4
    assert not set(ids) & set(REVIEW["dropped_after_review"])


def test_every_kept_item_was_unanimous_and_unflagged() -> None:
    held = {h["question_id"] for h in REVIEW["held_back"]}
    assert held == set(REVIEW["dropped_after_review"])


@pytest.mark.parametrize("item", BANK, ids=lambda i: i["question_id"])
def test_item_is_well_formed(item: dict) -> None:
    assert item["status"] in ("draft", "approved") and item["version"] >= 1
    assert item["skill_id"] in SKILLS and SKILLS[item["skill_id"]]["section"] == item["section"]
    assert [o[:2] for o in item["options"]] == ["A)", "B)", "C)"]
    assert len({o[3:].strip().lower() for o in item["options"]}) == 3
    assert item["correct_answer"] in "ABC"
    assert set(item["distractors"]) == {"A", "B", "C"} - {item["correct_answer"]}
    assert not BANNED.search(item["stem"] + " ".join(item["options"]))
    assert item["explanation"] and item["author"] == "claude-authored"
