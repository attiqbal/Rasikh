"""Math trap mapping sheet (PERSONALIZED_LEARNING 4.1 A): every wrong-answer rationale pattern in
the Math bank has a row, every proposed or reviewed code has a trap page, and regenerating the
sheet keeps the reviewer's columns."""

import csv
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _mod() -> ModuleType:
    path = ROOT / "scripts/traps/math_trap_mapping.py"
    spec = importlib.util.spec_from_file_location("math_trap_mapping", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_sheet_covers_every_bank_pattern_with_known_codes() -> None:
    m = _mod()
    counts, _ = m.bank_patterns()
    sheet = m.read_sheet()
    codes = m.known_codes()
    assert set(counts) == set(sheet), "run: python scripts/traps/math_trap_mapping.py propose"
    for p, row in sheet.items():
        assert int(row["options"]) == counts[p]
        assert row["proposed_code"] == m.propose(p)[0]
        assert row["proposed_code"] in codes
        assert not row["reviewed_code"] or row["reviewed_code"] in codes


@pytest.mark.parametrize("text,code", [
    ("Off by one: a small arithmetic slip.", "m-slip"),
    ("Right size, wrong sign.", "m-sign"),
    ("flipped both signs", "m-sign"),
    ("Squared the answer instead of stopping.", "m-extra"),
    ("forgot to divide by a", "m-stop"),
    ("treated the growth as linear instead of exponential", "m-setup"),
    ("multiplied the exponents", "m-rule"),
    ("found the major arc instead", "m-asked"),
    ("unit conversion error", "m-unit"),
])
def test_rules(text: str, code: str) -> None:
    assert _mod().propose(text)[0] == code


def test_regenerating_keeps_reviewer_columns(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    m = _mod()
    sheet = tmp_path / "sheet.csv"
    monkeypatch.setattr(m, "SHEET", sheet)
    monkeypatch.setattr(m, "ROOT", tmp_path)
    m.cmd_propose()
    rows = list(csv.DictReader(sheet.open(newline="")))
    rows[0]["reviewed_code"], rows[0]["reviewer_note"] = "m-setup", "checked"
    with sheet.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    m.cmd_propose()
    again = {r["pattern"]: r for r in csv.DictReader(sheet.open(newline=""))}
    assert again[rows[0]["pattern"]]["reviewed_code"] == "m-setup"
    assert again[rows[0]["pattern"]]["reviewer_note"] == "checked"


def test_every_math_multiple_choice_item_is_fully_tagged_from_the_review() -> None:
    import json

    m = _mod()
    reviewed = {p: r["reviewed_code"] for p, r in m.read_sheet().items()}
    tagged = 0
    for f in sorted((ROOT / "content/sat/items").glob("math-drill-*.json")):
        for item in json.loads(f.read_text())["items"]:
            if item["answer_type"] != "multiple_choice":
                assert "distractor_traps" not in item
                continue
            rats, codes = item["distractor_rationales"], item["distractor_traps"]
            assert set(codes) == set(rats), item["question_id"]
            for letter, why in rats.items():
                assert codes[letter] == reviewed[m.pattern(why)], item["question_id"]
            tagged += 1
    assert tagged > 1000
