"""Build content/cfa-l1/items/batch-001.json from the question families, then run the gates.

Run from backend/:  uv run python ../scripts/bank/cfa/build_level1.py [--per-family N] [--check]
Every item: key computed in code, a second route agrees (`alt`), three distinct options, every
wrong option traceable to a named wrong method. Status stays `draft` until blind solves pass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import level1_families as lf  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import approvals  # noqa: E402

OUT = ROOT / "content" / "cfa-l1" / "items" / "batch-001.json"
SKILLS = {s["name"]: s for s in json.loads(
    (ROOT / "content/cfa-l1/blueprint/skills.json").read_text())["skills"]}
LETTERS = "ABC"


def _fmt(kind: str, x: float) -> str:
    sign = "+" if x > 0 and kind.endswith("signed") else ""
    if kind in ("money", "money_signed"):
        neg = "-" if x < 0 else ""
        return f"{sign}{neg}${abs(x):,.2f}"
    if kind in ("pct", "pct_signed"):
        return f"{sign}{x:.2f}%"
    if kind == "num2":
        return f"{x:.2f}"
    if kind == "ratio":
        return f"{x:.2f}"
    if kind == "rate4":
        return f"{x:.4f}"
    if kind == "days":
        return f"{x:.0f} days"
    return f"{x:g}"


_NEG_ZERO = re.compile(r"(?<![\d.,])[-+](?=\$?0(?:\.0+)?(?![\d.,]))")


def fmt(kind: str, x: float) -> str:
    """Format an option; a value that rounds to zero prints as plain zero (never "-0.00" or "+0.0%")."""
    return _NEG_ZERO.sub("", _fmt(kind, x))


def build_item(family, rnd: random.Random, serial: int):
    for _ in range(200):
        spec = family(rnd)
        if spec is None:
            continue
        kind = spec["fmt"]
        correct = spec["correct"]
        if abs(correct - spec["alt"]) > 1e-6 * max(1, abs(correct)):
            raise AssertionError(f"{family.__name__}: key {correct} != alt {spec['alt']}")
        texts = {fmt(kind, correct)}
        options = [(fmt(kind, correct), "correct")]
        ok = True
        for value, method in spec["wrong"]:
            t = fmt(kind, value)
            if t in texts:
                ok = False
                break
            texts.add(t)
            options.append((t, method))
        if not ok or len(options) != 3 and len(options) < 3:
            continue
        options = options[:3]
        rnd.shuffle(options)
        letter = LETTERS[[i for i, (_, m) in enumerate(options) if m == "correct"][0]]
        skill = SKILLS[spec["skill"]]
        qid = f"CFA1-{skill['section']}-G{hashlib.sha1(spec['stem'].encode()).hexdigest()[:8]}"
        return {
            "question_id": qid, "version": 1, "status": "draft",
            "section": skill["section"], "domain": skill["domain"], "skill_id": skill["skill_id"],
            "difficulty_initial": 3, "answer_type": "multiple_choice",
            "stem": spec["stem"],
            "options": [f"{LETTERS[i]}) {t}" for i, (t, _) in enumerate(options)],
            "correct_answer": letter,
            "explanation": spec["explanation"],
            "distractors": {LETTERS[i]: m for i, (_, m) in enumerate(options) if m != "correct"},
            "generator": f"level1_families.{family.__name__}",
            "provenance": "Examutor template; numbers drawn at random; key computed in code",
            "copyright_declaration": "Original to Examutor. No CFA Institute or prep-provider text.",
            "author": "examutor-generator",
        }
    raise RuntimeError(f"{family.__name__} could not produce an item")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-family", type=int, default=12)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    items, seen, serial = [], set(), 0
    for fam in lf.FAMILIES:
        rnd = random.Random(f"cfa1-{fam.__name__}")
        made = 0
        guard = 0
        while made < args.per_family and guard < args.per_family * 20:
            guard += 1
            serial += 1
            it = build_item(fam, rnd, serial)
            if it["stem"] in seen:
                continue
            seen.add(it["stem"])
            items.append(it)
            made += 1
    items = approvals.stamp(approvals.apply_bumps(items, "cfa-l1"), "cfa-l1")
    text = json.dumps({"exam": "cfa-l1", "batch": 1, "items": items}, indent=1,
                      ensure_ascii=False) + "\n"
    if args.check:
        assert OUT.read_text() == text, "batch-001.json is out of date: rerun build_level1.py"
        print("up to date:", len(items))
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print("wrote", len(items), "items")


if __name__ == "__main__":
    main()
