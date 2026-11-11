"""Quality gates for the generated CFA Level I question bank (no network, no models)."""

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / "content" / "cfa-l1" / "items" / "batch-001.json"
SKILLS = {s["skill_id"]: s for s in json.loads(
    (ROOT / "content/cfa-l1/blueprint/skills.json").read_text())["skills"]}
ITEMS = json.loads(BANK.read_text())["items"]
BANNED = re.compile(r"\b(all of the above|none of the above|cannot be determined|except)\b", re.I)


def test_bank_is_current_with_the_generator() -> None:
    out = subprocess.run(  # noqa: S603 - fixed arguments, our own script
        [sys.executable, str(ROOT / "scripts/bank/cfa/build_level1.py"), "--check"],
        capture_output=True, text=True, cwd=ROOT / "backend")
    assert out.returncode == 0, out.stderr[-400:]


def test_bank_size_and_unique_ids() -> None:
    ids = [i["question_id"] for i in ITEMS]
    assert len(ids) == len(set(ids)) >= 300
    assert len({i["stem"] for i in ITEMS}) == len(ITEMS)


@pytest.mark.parametrize("item", ITEMS, ids=lambda i: i["question_id"])
def test_item_is_well_formed(item: dict) -> None:
    assert item["status"] == "draft" and item["version"] == 1
    assert item["skill_id"] in SKILLS and SKILLS[item["skill_id"]]["section"] == item["section"]
    opts = item["options"]
    assert [o["letter"] for o in opts] == ["A", "B", "C"]  # CFA Level I has three options
    texts = [o["text"] for o in opts]
    assert len(set(texts)) == 3
    assert item["correct_answer"] in {"A", "B", "C"}
    assert set(item["distractors"]) == {"A", "B", "C"} - {item["correct_answer"]}
    assert all(item["distractors"].values())  # every wrong option names its wrong method
    assert not BANNED.search(item["stem"] + " ".join(texts))
    assert item["stem"].rstrip().endswith("?")
    assert item["explanation"].strip()
    assert "CFA Institute" in item["copyright_declaration"]


def test_correct_option_is_not_always_in_the_same_slot() -> None:
    counts = Counter(i["correct_answer"] for i in ITEMS)
    assert min(counts.values()) > len(ITEMS) * 0.25


def test_every_calculation_topic_has_items() -> None:
    have = {i["section"] for i in ITEMS}
    assert {"QM", "CF", "FSA", "EQ", "FI", "DER", "ECO", "AI", "PC"} <= have


def _money(text: str) -> float:
    return float(text.replace("$", "").replace(",", "").replace("+", ""))


def test_put_call_items_respect_no_arbitrage_bounds() -> None:
    """Found by a blind solve: some early items implied a negative put price."""
    for it in ITEMS:
        if it["generator"].endswith("put_call_parity"):
            correct = next(o for o in it["options"] if o["letter"] == it["correct_answer"])
            assert _money(correct["text"]) >= 0.5, it["question_id"]
