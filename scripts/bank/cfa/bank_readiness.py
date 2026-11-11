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


def l3_readiness(plan: dict) -> None:
    """Level III: each pathway form needs item sets and essay sets by topic (core topics plus its pathway)."""
    sets: dict[str, set[str]] = defaultdict(set)
    for p in sorted((ROOT / "content/cfa-l3/items").glob("*.json")):
        for it in json.loads(p.read_text())["items"]:
            sets[it["section"]].add(it["set_id"])
    essays: dict[str, int] = defaultdict(int)
    for e in json.loads((ROOT / "content/cfa-l3/essays/essays.json").read_text())["essays"]:
        essays[e["topic"]] += 1
    print("\ncfa-l3: item sets and essays per topic vs one mock needs (per pathway form)")
    for form in plan["forms"]:
        need_i: dict[str, int] = defaultdict(int)
        need_e: dict[str, int] = defaultdict(int)
        for s in form["sessions"]:
            for t in s["item_set_topics"]:
                need_i[t] += 1
            for t in s["essay_set_topics"]:
                need_e[t] += 1
        print(f"  {form['form_id']}")
        for t in sorted(set(need_i) | set(need_e)):
            hi, he = len(sets[t]), essays[t]
            ok = hi >= need_i[t] and he >= need_e[t]
            print(f"    {t:4} item sets {hi:2}/{need_i[t]}  essays {he:2}/{need_e[t]}  {'OK' if ok else 'SHORT'}")


def main() -> None:
    for level in ("cfa-l1", "cfa-l2", "cfa-l3"):
        plan = json.loads((ROOT / "content" / level / "blueprint/mock_forms.json").read_text())
        if level == "cfa-l3":
            l3_readiness(plan)
            continue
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
        by_sets = level in ("cfa-l2", "cfa-l3")
        unit = "sets" if by_sets else "questions"
        print(f"\n{level}: distinct {unit} per topic vs one mock needs")
        for t, n in need.items():
            got = len(sets[t]) if by_sets else len(have[t])
            print(f"  {t:4} have {got:4}  need {n:3}  {'OK' if got >= n else 'SHORT by ' + str(n - got)}")


if __name__ == "__main__":
    main()
