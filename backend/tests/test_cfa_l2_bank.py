"""Quality gates for the generated CFA Level II item sets (no network, no models)."""

import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / "content" / "cfa-l2" / "items" / "batch-001.json"
SKILL_IDS = {s["skill_id"]: s for s in json.loads(
    (ROOT / "content/cfa-l2/blueprint/skills.json").read_text())["skills"]}
ITEMS = json.loads(BANK.read_text())["items"]
SETS: dict[str, list[dict]] = defaultdict(list)
for _i in ITEMS:
    SETS[_i["set_id"]].append(_i)
BANNED = re.compile(r"\b(all of the above|none of the above|cannot be determined|except)\b", re.I)


def test_bank_is_current_with_the_generator() -> None:
    out = subprocess.run(  # noqa: S603 - fixed arguments, our own script
        [sys.executable, str(ROOT / "scripts/bank/cfa/build_level2.py"), "--check"],
        capture_output=True, text=True, cwd=ROOT / "backend")
    assert out.returncode == 0, out.stderr[-400:]


def test_size_and_unique_ids() -> None:
    ids = [i["question_id"] for i in ITEMS]
    assert len(ids) == len(set(ids))
    assert len(SETS) >= 80


@pytest.mark.parametrize("set_id", sorted(SETS))
def test_set_is_whole(set_id: str) -> None:
    qs = sorted(SETS[set_id], key=lambda q: q["set_position"])
    assert [q["set_position"] for q in qs] == [1, 2, 3, 4]
    assert {q["set_size"] for q in qs} == {4}
    assert len({q["stimulus"] for q in qs}) == 1
    assert len({q["section"] for q in qs}) == 1


@pytest.mark.parametrize("item", ITEMS, ids=lambda i: i["question_id"])
def test_item_is_well_formed(item: dict) -> None:
    assert item["status"] in ("draft", "approved") and item["version"] == 1
    assert item["skill_id"] in SKILL_IDS
    assert SKILL_IDS[item["skill_id"]]["section"] == item["section"]
    assert [o[:2] for o in item["options"]] == ["A)", "B)", "C)"]
    assert len({o[3:].strip() for o in item["options"]}) == 3
    assert item["correct_answer"] in "ABC"
    assert not BANNED.search(item["stem"] + " ".join(item["options"]))
    assert item["explanation"]


def test_key_letters_are_spread() -> None:
    c = Counter(i["correct_answer"] for i in ITEMS)
    assert min(c.values()) > len(ITEMS) * 0.25


def test_sets_removed_after_blind_solves_stay_out() -> None:
    review = json.loads((ROOT / "content/cfa-l2/review/SOLVES_batch-001.json").read_text())
    assert len(review["solvers"]) >= 3
    assert review["dropped_sets"] and not set(review["dropped_sets"]) & set(SETS)
