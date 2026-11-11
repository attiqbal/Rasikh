"""Tally blind-solve replies against the keys and write a review record.

Usage: python scripts/bank/cfa/tally_solves.py ITEMS_JSON SOLVE_OUT_DIR PREFIX REVIEW_JSON
Replies are SOLVE_OUT_DIR/PREFIX_<n>_<tier>.json shaped {"answers": {id: letter}, "flags": {id: why}}.
An item `agrees` when every solver picked the key and none flagged it. Others are held back
for a person (or a fix and a re-solve); nothing is changed here.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def main(items_path: str, out_dir: str, prefix: str, review_path: str) -> None:
    items = {i["question_id"]: i for i in json.loads(Path(items_path).read_text())["items"]}
    answers: dict[str, dict[str, str]] = defaultdict(dict)
    flags: dict[str, dict[str, str]] = defaultdict(dict)
    tiers = set()
    for f in sorted(Path(out_dir).glob(f"{prefix}_*_*.json")):
        tier = f.stem.rsplit("_", 1)[1]
        tiers.add(tier)
        r = json.loads(f.read_text())
        for q, a in r["answers"].items():
            answers[q][tier + f.stem.split("_")[-2]] = a
        for q, why in r.get("flags", {}).items():
            flags[q][tier] = why
    agree, held = [], []
    per_tier = Counter()
    total_per_tier = Counter()
    for qid, it in items.items():
        got = answers.get(qid, {})
        for k, a in got.items():
            total_per_tier[k[:-1]] += 1
            per_tier[k[:-1]] += a == it["correct_answer"]
        wrong = {k: a for k, a in got.items() if a != it["correct_answer"]}
        if got and not wrong and qid not in flags:
            agree.append(qid)
        else:
            held.append({"question_id": qid, "key": it["correct_answer"], "answers": got,
                         "flags": flags.get(qid, {}), "missing": not got})
    rec = {"items_file": items_path, "solvers": sorted(tiers), "items": len(items),
           "all_agree_no_flag": len(agree), "held_back": held,
           "per_solver_match": {t: f"{per_tier[t]}/{total_per_tier[t]}" for t in sorted(total_per_tier)}}
    Path(review_path).parent.mkdir(parents=True, exist_ok=True)
    Path(review_path).write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({k: v for k, v in rec.items() if k != "held_back"}, indent=1))
    for h in held:
        print(h)


if __name__ == "__main__":
    main(*sys.argv[1:5])
