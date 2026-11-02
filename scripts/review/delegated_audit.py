"""Automated gates for the delegated review of the question bank (2026-10-31).

Run from the repo root: python3 scripts/review/delegated_audit.py [--json out.json]

Every gate answers one yes/no question per item, from the item file alone. A failing item cannot be approved. The gates
do not replace the blind solve, which is recorded separately (see docs/assessment/DELEGATED_REVIEW_2026-10-31.md).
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
SCHEMA = json.loads((ROOT / "content/sat/blueprint/question.schema.json").read_text())
SPR_CHARS = re.compile(r"^-?[0-9]*[./]?[0-9]*$")
ARTEFACTS = [r"- -\d", r"\+ -\d", r"\(\w - -", r"(?<![\w.^])1x\b", r"\+ 0(?![.\d])", r"\^1(?!\d)", r"\bnan\b", r"\bNone\b", r"\{|\}", r"  +"]
SENSITIVE = re.compile(
    r"\b(suicide|murder|killed|massacre|genocide|rape|abuse[sd]?|terroris[tm]|shooting|slavery|abortion|gun control|"
    r"democrat|republican|trump|biden|obama|religio\w+|church|mosque|bible|quran|cancer|died|death|funeral|war)\b", re.I)


def load_bank() -> dict[str, dict]:
    bank: dict[str, dict] = {}
    for path in sorted(glob.glob(str(ROOT / "content/sat/items/*.json"))):
        for item in json.loads(Path(path).read_text())["items"]:
            bank[item["question_id"]] = item
    return bank


def key_text(item: dict) -> str:
    if item["answer_type"] != "multiple_choice":
        return str(item["correct_answer"])
    return next(o for o in item["options"] if o.startswith(item["correct_answer"] + ")"))[3:]


def visible_text(item: dict) -> str:
    return " ".join([item.get("stimulus", ""), item["stem"], *item.get("options", [])])


def shingles(text: str, n: int = 6) -> set[tuple[str, ...]]:
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {tuple(words[i:i + n]) for i in range(max(len(words) - n + 1, 0))}


def gate_item(item: dict) -> list[str]:
    """Names of the gates this item fails."""
    fails: list[str] = []
    try:
        jsonschema.validate(item, SCHEMA)
    except jsonschema.ValidationError:
        fails.append("schema")
    if not item.get("explanation", "").strip() or len(item["explanation"]) < 10:
        fails.append("explanation_missing")
    for pat in ARTEFACTS:
        if re.search(pat, visible_text(item) + " " + item.get("explanation", "")):
            fails.append("artefact")
            break
    if item["answer_type"] == "multiple_choice":
        opts = item.get("options", [])
        if len(opts) != 4 or [o[:2] for o in opts] != ["A)", "B)", "C)", "D)"]:
            fails.append("options_shape")
        else:
            texts = [re.sub(r"\s+", " ", o[3:]).strip().lower() for o in opts]
            if len(set(texts)) != 4 or any(not t for t in texts):
                fails.append("options_not_distinct")
            if item["correct_answer"] not in "ABCD":
                fails.append("key_letter")
            rats = item.get("distractor_rationales") or {}
            wrong = {"A", "B", "C", "D"} - {item["correct_answer"]}
            if set(rats) != wrong or any(len(str(v).strip()) < 10 for v in rats.values()):
                fails.append("rationales")
    else:
        accepted = item.get("accepted_answers") or []
        if str(item["correct_answer"]) not in accepted:
            fails.append("accepted_missing_key")
        for a in accepted:
            if re.fullmatch(r"-?\d+\.0", a) and a != str(item["correct_answer"]):
                continue  # an "n.0" spelling of a whole number: harmless even when too long to type
            if not SPR_CHARS.match(a) or len(a) > (6 if a.startswith("-") else 5):
                fails.append("spr_entry_rules")
                break
    stem_blank = re.search(r"completes the text|conforms to the conventions", item["stem"])
    pair_item = any("..." in o for o in item.get("options", []))  # two-blank punctuation items give a pair per option
    if item["section"] == "reading_writing" and stem_blank and item.get("stimulus", "").count("_______") != (2 if pair_item else 1):
        fails.append("blank_count")
    if not 1 <= item["difficulty_initial"] <= 7:
        fails.append("band_range")
    if item["status"] not in ("draft", "approved", "retired", "review"):
        fails.append("status")
    if item["section"] == "math":
        hints = item.get("hints") or []
        if item.get("tier") == "drill" and (len(hints) != 3 or any(re.search(r"\d", h) for h in hints)):
            fails.append("hints")
        steps = item.get("solution_steps") or []
        if item.get("tier") == "drill" and (not steps or key_text(item) not in steps[-1]):
            fails.append("solution_steps")
    return fails


def near_duplicates(bank: dict[str, dict], threshold: float = 0.5) -> list[tuple[str, str, float]]:
    """R&W pairs whose visible text shares more than `threshold` of their 6-word runs."""
    rw = [i for i in bank.values() if i["section"] == "reading_writing"]
    sets = {i["question_id"]: shingles(visible_text(i)) for i in rw}
    index: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for q, s in sets.items():
        for sh in s:
            index[sh].append(q)
    pairs: Counter = Counter()
    for qs in index.values():
        if len(qs) > 1 and len(qs) < 25:
            for i, a in enumerate(qs):
                for b in qs[i + 1:]:
                    pairs[(a, b)] += 1
    out = []
    for (a, b), shared in pairs.items():
        denom = min(len(sets[a]), len(sets[b])) or 1
        if shared / denom > threshold and shared >= 4:
            out.append((a, b, round(shared / denom, 2)))
    return sorted(out, key=lambda t: -t[2])


def main(argv: list[str]) -> int:
    bank = load_bank()
    failed = {q: f for q, it in bank.items() if (f := gate_item(it))}
    dups = near_duplicates(bank)
    sens = [q for q, it in bank.items() if it["section"] == "reading_writing" and SENSITIVE.search(visible_text(it))]
    report = {"items": len(bank), "failed": failed, "near_duplicates": dups, "sensitive_words": sens}
    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(report, indent=1))
    print(f"{len(bank)} items; {len(failed)} fail a gate; {len(dups)} near-duplicate R&W pairs; {len(sens)} contain a sensitive word")
    for gate, n in Counter(g for f in failed.values() for g in f).most_common():
        print(f"  {gate}: {n}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
