"""Build content/cfa-l2/items/batch-001.json: calculation item sets, then run the gates.

Run from backend/:  uv run python ../scripts/bank/cfa/build_level2.py [--per-family N] [--check]
A set is one vignette and four questions that stay together (set_id, set_position, set_size).
Every key is computed in code and recomputed by a second route; every wrong option is a named wrong
method; items stay `draft` until blind solves pass.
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
import level2_sets as ls  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import approvals  # noqa: E402

OUT = ROOT / "content" / "cfa-l2" / "items" / "batch-001.json"
SKILLS = {s["name"]: s for s in json.loads(
    (ROOT / "content/cfa-l2/blueprint/skills.json").read_text())["skills"]}
LETTERS = "ABC"


REVIEW = ROOT / "content" / "cfa-l2" / "review" / "SOLVES_batch-001.json"


def dropped_sets() -> set[str]:
    """Sets taken out after the blind solves (a solver disagreed or flagged a defect)."""
    return set(json.loads(REVIEW.read_text()).get("dropped_sets", [])) if REVIEW.exists() else set()


def _fmt(kind: str, x: float) -> str:
    if kind.startswith("ccy:"):  # signed amount in the vignette's own currency (not always USD)
        return f"{'-' if x < 0 else ''}{kind[4:]} {abs(x):,.2f}"
    sign = "+" if x > 0 and kind.endswith("signed") else ""
    neg = "-" if x < 0 else ""
    a = abs(x)
    if kind == "money":
        return f"{neg}${a:,.2f}"
    if kind == "money_signed":
        return f"{sign}{neg}${a:,.2f}"
    if kind == "money0":
        return f"{neg}${a:,.0f}"
    if kind == "money_m":
        return f"{neg}{a:,.1f} million"
    if kind == "money_m_signed":
        return f"{sign}{neg}{a:,.1f} million"
    if kind == "pct":
        return f"{neg}{a:.2f}%"
    if kind == "pct_signed":
        return f"{sign}{neg}{a:.2f}%"
    if kind == "pct_signed_frac":
        return f"{'+' if x > 0 else ''}{x * 100:.2f}%"
    if kind == "rate4pct":
        return f"{neg}{a:.3f}%"
    if kind == "rate4":
        return f"{x:.4f}"
    if kind in ("num2",):
        return f"{x:.2f}"
    if kind == "num3":
        return f"{x:.3f}"
    if kind == "num1":
        return f"{x:.1f}"
    raise ValueError(kind)


_NEG_ZERO = re.compile(r"(?<![\d.,])[-+](?=\$?0(?:\.0+)?(?![\d.,]))")


def fmt(kind: str, x: float) -> str:
    """Format an option; a value that rounds to zero prints as plain zero (never "-0.00" or "+0.0%")."""
    return _NEG_ZERO.sub("", _fmt(kind, x))


def build_set(family, rnd: random.Random):
    for _ in range(200):
        spec = family(rnd)
        if spec is None:
            continue
        skill = SKILLS[spec["skill"]]
        qs, ok = [], True
        for qq in spec["questions"]:
            correct, kind = qq["correct"], qq["fmt"]
            if abs(correct - qq["alt"]) > 1e-6 * max(1, abs(correct)):
                raise AssertionError(f"{family.__name__}: key {correct} != alt {qq['alt']} ({qq['stem'][:50]})")
            options = [(fmt(kind, correct), "correct")]
            texts = {options[0][0]}
            for value, method in qq["wrong"]:
                t = fmt(kind, value)
                if t in texts:
                    continue  # a near-duplicate wrong option is skipped
                texts.add(t)
                options.append((t, method))
            if len(options) < 3:
                ok = False
                break
            options = options[:3]
            rnd.shuffle(options)
            qs.append((qq, options))
        if not ok:
            continue
        set_id = f"CFA2-{skill['section']}-S{hashlib.sha1(spec['vignette'].encode()).hexdigest()[:8]}"
        items = []
        for pos, (qq, options) in enumerate(qs, start=1):
            letter = LETTERS[[i for i, (_, m) in enumerate(options) if m == "correct"][0]]
            items.append({
                "question_id": f"{set_id}-Q{pos}", "version": 1, "status": "draft",
                "section": skill["section"], "domain": skill["domain"], "skill_id": skill["skill_id"],
                "difficulty_initial": 4, "answer_type": "multiple_choice",
                "set_id": set_id, "set_position": pos, "set_size": 4,
                "stimulus": spec["vignette"], "stem": qq["stem"],
                "options": [f"{LETTERS[i]}) {t}" for i, (t, _) in enumerate(options)],
                "correct_answer": letter, "explanation": qq["explanation"],
                "distractors": {LETTERS[i]: m for i, (_, m) in enumerate(options) if m != "correct"},
                "generator": f"level2_sets.{family.__name__}",
                "provenance": "Examutor template; numbers drawn at random; keys computed in code",
                "copyright_declaration": "Original to Examutor. No CFA Institute or prep-provider text.",
                "author": "examutor-generator"})
        return items
    raise RuntimeError(f"{family.__name__} could not produce a set")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-family", type=int, default=6)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    items, seen = [], set()
    for fam in ls.FAMILIES:
        rnd = random.Random(f"cfa2-{fam.__name__}")
        made = guard = 0
        while made < args.per_family and guard < args.per_family * 30:
            guard += 1
            group = build_set(fam, rnd)
            if group[0]["stimulus"] in seen:
                continue
            seen.add(group[0]["stimulus"])
            items += group
            made += 1
    drop = dropped_sets()
    items = [i for i in items if i["set_id"] not in drop]
    items = approvals.stamp(approvals.apply_bumps(items, "cfa-l2"), "cfa-l2")
    text = json.dumps({"exam": "cfa-l2", "batch": 1, "items": items}, indent=1, ensure_ascii=False) + "\n"
    if args.check:
        assert OUT.read_text() == text, "batch-001.json is out of date: rerun build_level2.py"
        print("up to date:", len(items), "items")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print("wrote", len(items), "items in", len(items) // 4, "sets")


if __name__ == "__main__":
    main()
