"""Gates for the Claude-authored Level II and III item sets (no network, no models)."""

import json
import re
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BANNED = re.compile(r"\b(all of the above|none of the above|cannot be determined|except)\b", re.I)
DATA = []
for _exam in ("cfa-l2", "cfa-l3"):
    _base = ROOT / "content" / _exam
    _skill_rows = json.loads((_base / "blueprint/skills.json").read_text())["skills"]
    _skills = {s["skill_id"]: s for s in _skill_rows}
    _review = json.loads((_base / "review/SOLVES_sets-001.json").read_text())
    _items = json.loads((_base / "items/sets-001.json").read_text())["items"]
    DATA.append((_exam, _skills, _review, _items))


@pytest.mark.parametrize(
    ("exam", "skills", "review", "items"), DATA, ids=[d[0] for d in DATA])
def test_sets_are_whole_reviewed_and_clean(
    exam: str, skills: dict, review: dict, items: list
) -> None:
    sets: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        sets[it["set_id"]].append(it)
    assert len(sets) >= 4
    assert len({i["question_id"] for i in items}) == len(items)
    assert len(review["solvers"]) >= 4
    assert not set(review["dropped_sets"]) & set(sets)
    for set_id, qs in sets.items():
        qs.sort(key=lambda q: q["set_position"])
        assert [q["set_position"] for q in qs] == [1, 2, 3, 4], set_id
        assert len({q["stimulus"] for q in qs}) == 1 and len({q["section"] for q in qs}) == 1
    for it in items:
        assert it["status"] in ("draft", "approved") and it["set_size"] == 4
        assert it["skill_id"] in skills
        assert skills[it["skill_id"]]["section"] == it["section"]
        assert [o[:2] for o in it["options"]] == ["A)", "B)", "C)"]
        assert len({o[3:].strip().lower() for o in it["options"]}) == 3
        assert it["correct_answer"] in "ABC"
        assert set(it["distractors"]) == {"A", "B", "C"} - {it["correct_answer"]}
        assert not BANNED.search(it["stem"] + " ".join(it["options"]))
