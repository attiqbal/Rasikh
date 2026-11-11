"""How many distinct questions each CFA topic has against what one mock form needs.

Run from backend/:  uv run python ../scripts/bank/cfa/bank_readiness.py
Near-clones (same wording apart from numbers) count once, because a form never uses two of them.
"""

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def signature(item: dict) -> str:
    return re.sub(r"\d+", "#", f'{item.get("stimulus", "")} {item.get("stem", "")}')[:160]


def main() -> None:
    for level in ("cfa-l1", "cfa-l2", "cfa-l3"):
        plan = json.loads((ROOT / "content" / level / "blueprint/mock_forms.json").read_text())
        form = plan["forms"][0]
        need: dict[str, int] = defaultdict(int)
        for s in form["sessions"]:
            for t, n in (s.get("topic_counts") or s.get("topic_sets") or {}).items():
                need[t] += n
        have: dict[str, set[str]] = defaultdict(set)
        sets: dict[str, set[str]] = defaultdict(set)
        for p in sorted((ROOT / "content" / level / "items").glob("*.json")):
            for it in json.loads(p.read_text())["items"]:
                have[it["section"]].add(signature(it))
                if it.get("set_id"):
                    sets[it["section"]].add(it["set_id"])
        unit = "sets" if level == "cfa-l2" else "questions"
        print(f"\n{level}: distinct {unit} per topic vs one mock needs")
        for t, n in need.items():
            got = len(sets[t]) if level == "cfa-l2" else len(have[t])
            print(f"  {t:4} have {got:4}  need {n:3}  {'OK' if got >= n else 'SHORT by ' + str(n - got)}")


if __name__ == "__main__":
    main()
