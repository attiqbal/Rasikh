"""Automated gates for the delegated AI review of the GRE and GMAT banks (2026-11-11).

Run from the repo root: python3 scripts/review/delegated_audit_gg.py [--json out.json]

Each gate answers one yes/no question per item from the item file alone. A failing item cannot be approved. The gates do
not replace the blind solve, which is recorded separately (docs/assessment/GRE_GMAT_AI_REVIEW_2026-11-11.md).
"""
from __future__ import annotations

import glob
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
EXAMS = ("gre", "gmat")
ARTEFACTS = [r"- -\d", r"\+ -\d", r"\(\w - -", r"(?<![\w.^])1x\b", r"\+ 0(?![.\d])", r"\^1(?!\d)", r"\bnan\b", r"\bNone\b(?! of)",
             r"\{|\}", r"  +", r"\b(\d+) hours?\b(?<=\b1 hours)", r"\band and\b", r"\w+ys\b(?<=salarys)|copys\b"]
LENGTH_CUE = 1.3  # a key this much longer than the next-longest option gives the answer away
# Gate false positives checked by hand on 2026-11-12: legitimate maths notation, not formatting artefacts.
WAIVED_ARTEFACT = {
    "GRE-QR-04-G015": "(5^2)^1 is the intended expression",
    "GRE-QR-07-G027": "(4/9)^1 is the intended expression",
    "GRE-QR-06-H007": "'400 + 0 + 0' is a real sum of squared deviations",
    "GM-DI-01-Y008": "braces are set notation",
    "GM-QR-05-H007": "braces are set notation",
}
SENSITIVE = re.compile(r"\b(suicide|murder|massacre|genocide|rape|terroris[tm]|abortion|trump|biden|obama)\b", re.I)


def load_bank() -> dict[str, dict]:
    bank: dict[str, dict] = {}
    for exam in EXAMS:
        for path in sorted(glob.glob(str(ROOT / f"content/{exam}/items/*.json"))):
            for item in json.loads(Path(path).read_text())["items"]:
                item["_exam"] = exam
                bank[item["question_id"]] = item
    return bank


def visible_text(item: dict) -> str:
    parts = [item.get("stimulus", ""), item["stem"], *item.get("options", []), *item.get("statements", [])]
    for b in item.get("blanks", []):
        parts.extend(b["options"])
    for row in item.get("table", []) or []:
        parts.extend(row)
    return " ".join(parts)


def option_lengths(item: dict) -> list[int] | None:
    if item["answer_type"] == "multiple_choice" and item.get("options"):
        return [len(o) for o in item["options"]]
    return None


def gate_item(item: dict, schema: dict) -> list[str]:
    fails: list[str] = []
    try:
        jsonschema.validate({k: v for k, v in item.items() if not k.startswith("_")}, schema)
    except jsonschema.ValidationError:
        fails.append("schema")
    if len(item.get("explanation", "").strip()) < 10:
        fails.append("explanation_missing")
    text = visible_text(item) + " " + item.get("explanation", "")
    if item["question_id"] not in WAIVED_ARTEFACT and any(re.search(p, text) for p in ARTEFACTS):
        fails.append("artefact")
    if SENSITIVE.search(visible_text(item)):
        fails.append("sensitive")
    if "College Board" in text and "not" not in item.get("copyright_declaration", "not"):
        fails.append("copyright")
    if not item.get("copyright_declaration"):
        fails.append("copyright_declaration_missing")
    if item.get("provenance", "").startswith("original") is False:
        fails.append("provenance")
    lens = option_lengths(item)
    if lens and item.get("correct_answer") in "ABCDEF" and item["_exam"] == "gmat" or lens and item["_exam"] == "gre":
        k = lens["ABCDEF".index(item["correct_answer"])] if item["correct_answer"] in "ABCDEF"[: len(lens)] else None
        rest = sorted(lens, reverse=True)
        if k is None:
            fails.append("key_letter")
        elif item["section"] == "verbal_reasoning" and k == rest[0] and k >= LENGTH_CUE * rest[1]:
            fails.append("length_cue")
        texts = [re.sub(r"\s+", " ", o[3:]).strip().lower() for o in item["options"]]
        if len(set(texts)) != len(texts):
            fails.append("options_not_distinct")
    if not 1 <= item["difficulty_initial"] <= 7:
        fails.append("band_range")
    return fails


def exact_duplicates(bank: dict[str, dict]) -> dict[str, str]:
    """Items whose full visible text equals an earlier item's (kept: the first id)."""
    seen: dict[str, str] = {}
    dup: dict[str, str] = {}
    for q, it in sorted(bank.items()):
        if it["status"] == "retired":
            continue
        key = re.sub(r"\W+", " ", visible_text(it).lower()).strip()
        if key in seen:
            dup[q] = seen[key]
        else:
            seen[key] = q
    return dup


def run() -> tuple[dict[str, list[str]], dict[str, str], dict[str, dict]]:
    bank = load_bank()
    schemas = {e: json.loads((ROOT / f"content/{e}/blueprint/question.schema.json").read_text()) for e in EXAMS}
    failed = {q: f for q, it in bank.items() if (f := gate_item(it, schemas[it["_exam"]]))}
    return failed, exact_duplicates(bank), bank


def main(argv: list[str]) -> int:
    failed, dups, bank = run()
    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps({"failed": failed, "duplicates": dups}, indent=1))
    print(f"{len(bank)} items; {len(failed)} fail a gate; {len(dups)} exact duplicates")
    for gate, n in Counter(g for f in failed.values() for g in f).most_common():
        print(f"  {gate}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
