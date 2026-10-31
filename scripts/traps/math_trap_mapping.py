"""Propose a Math trap code (m-*) for every distinct wrong-answer rationale in the Math bank.

PERSONALIZED_LEARNING.md 4.1 A (approved by Atif 2026-10-31): a script proposes a code per
rationale *pattern* (numbers replaced by #), and a person reviews the patterns, not every option.

    python scripts/traps/math_trap_mapping.py propose   # writes content/sat/review/math_trap_mapping.csv
    python scripts/traps/math_trap_mapping.py check     # fails if a bank pattern is missing from the sheet

The sheet keeps any `reviewed_code` and `reviewer_note` already filled in when it is regenerated.
Applying the reviewed codes to items (new item versions, invariant 4) is a later step and only uses
rows whose `reviewed_code` is filled in. Codes must be among the pages in content/sat/traps/.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ITEMS = ROOT / "content/sat/items"
SHEET = ROOT / "content/sat/review/math_trap_mapping.csv"
TRAPS = ROOT / "content/sat/traps"
METHOD = "math-trap-proposal-v1"

# Ordered: the first rule that matches wins. Each rule is (code, regex, why).
RULES: list[tuple[str, str, str]] = [
    ("m-slip", r"off by (one|two)|arithmetic slip|algebra slip", "arithmetic or algebra slip"),
    ("m-factor", r"^(double|half) the correct value", "answer off by a factor of 2"),
    ("m-extra", r"instead of stopping|one time too many|twice|applied the ratio .* more", "did one step too many"),
    ("m-rule", r"reciprocal", "perpendicular-slope rule (negative reciprocal)"),
    ("m-sign", r"\bsigns?\b|wrong direction", "sign error"),
    ("m-percent", r"percent|discount|the increase|the decrease|net change|new price|old price",
     "percent change"),
    ("m-unit", r"unit|conversion|minutes", "units or conversion"),
    ("m-rule", r"\bexponents?\b|discriminant|radicand|square root|square instead|cancell|factoris|middle term"
     r"|squares|outer and inner|cross terms|constant instead of its root|miscounted the root"
     r"|two solutions are equal|sum and the difference|swapped the factors",
     "misused an algebra rule"),
    ("m-rule", r"outlier|spread|the mean|means\b", "misused a statistics rule"),
    ("m-asked", r"major (arc|sector)", "found the other part of the circle"),
    ("m-setup", r"linear instead of exponential", "chose the wrong kind of model"),
    ("m-formula", r"radius|diameter|circumference|area|volume|sphere|lateral|\barc\b|sector|circle"
     r"|formula|side ratio|trigonometric|opposite/adjacent|legs|height|run over rise|marked lengths",
     "wrong or misremembered formula"),
    ("m-stop", r"forgot to|skipped|left out|dropped|only part", "stopped one step early"),
    ("m-asked", r"complement|gave the (other|fraction)|instead of the total|did not choose|major"
     r"|denominator|condition|interval|not less than|described the intercept|conditioned on",
     "answered a different quantity than asked"),
    ("m-read", r"slope|intercept|read the|tallest bar|reversed x and y|overreaches|confused the coefficient",
     "misread the graph, table, model or study"),
    ("m-setup", r".", "set up the wrong equation from the words"),
]


def pattern(text: str) -> str:
    return re.sub(r"-?\d+(?:[./]\d+)*", "#", text.strip())


def propose(p: str) -> tuple[str, str]:
    low = p.lower()
    for code, rx, why in RULES:
        if re.search(rx, low):
            return code, why
    raise AssertionError("the last rule matches everything")


def bank_patterns() -> tuple[Counter[str], dict[str, str]]:
    counts: Counter[str] = Counter()
    example: dict[str, str] = {}
    for f in sorted(ITEMS.glob("math*.json")):
        data = json.loads(f.read_text())
        for item in data["items"] if isinstance(data, dict) else data:
            for _letter, text in sorted((item.get("distractor_rationales") or {}).items()):
                p = pattern(text)
                counts[p] += 1
                example.setdefault(p, f"{item['question_id']}: {text.strip()}")
    return counts, example


def known_codes() -> set[str]:
    return {f.stem for f in TRAPS.glob("m-*.json")}


def read_sheet() -> dict[str, dict[str, str]]:
    if not SHEET.exists():
        return {}
    with SHEET.open(newline="") as fh:
        return {row["pattern"]: row for row in csv.DictReader(fh)}


def cmd_propose() -> None:
    counts, example = bank_patterns()
    codes = known_codes()
    old = read_sheet()
    SHEET.parent.mkdir(parents=True, exist_ok=True)
    fields = ["pattern", "options", "proposed_code", "why", "example", "reviewed_code", "reviewer_note"]
    with SHEET.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for p, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            code, why = propose(p)
            assert code in codes, f"{code} has no page in content/sat/traps/"
            prev = old.get(p, {})
            w.writerow({"pattern": p, "options": n, "proposed_code": code, "why": why,
                        "example": example[p], "reviewed_code": prev.get("reviewed_code", ""),
                        "reviewer_note": prev.get("reviewer_note", "")})
    by_code: defaultdict[str, int] = defaultdict(int)
    for p, n in counts.items():
        by_code[propose(p)[0]] += n
    print(f"{len(counts)} patterns, {sum(counts.values())} wrong options -> {SHEET.relative_to(ROOT)}")
    for code, n in sorted(by_code.items(), key=lambda kv: -kv[1]):
        print(f"  {code:10} {n}")


def cmd_check() -> int:
    counts, _ = bank_patterns()
    sheet = read_sheet()
    codes = known_codes()
    missing = [p for p in counts if p not in sheet]
    bad = [r["pattern"] for r in sheet.values()
           if r.get("reviewed_code") and r["reviewed_code"] not in codes]
    for p in missing:
        print(f"not in sheet: {p}")
    for p in bad:
        print(f"unknown reviewed_code: {p}")
    return 1 if missing or bad else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "propose"
    if cmd == "propose":
        cmd_propose()
    elif cmd == "check":
        sys.exit(cmd_check())
    else:
        sys.exit(f"unknown command {cmd}")
