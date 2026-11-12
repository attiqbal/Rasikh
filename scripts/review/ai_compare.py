"""Compare blind solves with the keys and decide approve / hold.

Usage (repo root): python3 scripts/review/ai_compare.py KEYS.json OUT.json MODEL=DIR [MODEL=DIR ...] [--prior MODEL=DIR ...]
Each DIR holds *.jsonl answer files ({"id","answer","conf","band","flag","note"}). An item is "approve" when at least
two distinct strong models (not haiku) answered as keyed with no flag and no strong model disagreed; everything else is
"hold" with a reason. Prior solves (--prior) count only when the key in KEYS.json is unchanged for that item, which the
caller guarantees; haiku never counts toward approval.
"""
from __future__ import annotations

import collections
import glob
import json
import sys
from fractions import Fraction
from pathlib import Path

STRONG = {"sonnet", "fable", "opus"}


def num(s: object) -> Fraction | None:
    s = str(s).strip().replace(",", "").replace("$", "").replace("%", "")
    try:
        if "/" in s:
            a, b = s.split("/")
            return Fraction(Fraction(a), Fraction(b))
        return Fraction(s)
    except Exception:  # noqa: BLE001
        return None


def norm(t: str, a: object) -> str:
    a = str(a).strip().upper().replace(" ", "")
    if t == "multi_select":
        return ",".join(sorted(x for x in a.split(",") if x))
    return a


def ok(k: dict, a: object) -> bool:
    if k["type"] in ("student_produced_response", "numeric_entry"):
        acc = [num(x) for x in (k["accepted"] or [k["key"]])]
        return (num(a) is not None and num(a) in acc) or str(a).strip() in (k["accepted"] or [])
    return norm(k["type"], a) == norm(k["type"], k["key"])


def main(argv: list[str]) -> int:
    keys = json.loads(Path(argv[1]).read_text())
    res: dict[str, dict[str, dict]] = collections.defaultdict(dict)
    for spec in argv[3:]:
        if spec.startswith("--"):
            continue
        model, d = spec.split("=", 1)
        for f in sorted(glob.glob(f"{d}/*.jsonl")):
            for line in open(f):
                try:
                    r = json.loads(line)
                except Exception:  # noqa: BLE001
                    continue
                if r.get("id") in keys and "answer" in r:
                    res[r["id"]][model] = r
    approve, hold = [], {}
    for q, k in keys.items():
        got = res.get(q, {})
        strong = {m: r for m, r in got.items() if m in STRONG}
        bad = [m for m, r in got.items() if m in STRONG and (not ok(k, r["answer"]) or r.get("flag"))]
        good = [m for m, r in strong.items() if m not in bad]
        if bad:
            hold[q] = "strong solver disagreed or flagged: " + "; ".join(
                f"{m}={strong[m]['answer']} {strong[m].get('flag', '')} {strong[m].get('note', '')[:80]}" for m in bad)
        elif len(good) >= 2:
            approve.append(q)
        else:
            hold[q] = f"only {len(good)} strong solver(s) answered"
    Path(argv[2]).write_text(json.dumps({"approve": approve, "hold": hold}, indent=1))
    print(f"{len(approve)} approve, {len(hold)} hold of {len(keys)}")  # noqa: T201
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
