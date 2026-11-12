"""How many full mock tests each question bank can fill without repeating a question.

Usage (from the repo root): python3 scripts/bank/mock_capacity.py [--json]

The engine builds every mock fresh from the bank and never reuses a question a learner has seen,
so "how many mocks" is a property of the bank. For each exam and section this counts usable items
per difficulty band and divides by what one full form takes from that band:

* SAT and GRE (stage-adaptive): a form holds module/part 1 (standard mix) plus BOTH an easier and a
  harder module/part 2, with the engine's own mix (assessment/forms.py MIX). Need per band =
  sum over the three modules.
* GMAT (question-adaptive, gmat-route-v1): a form holds one pool per section across the bands, with
  the pool size per band the engine's own (assessment/forms.py POOL_SHARE: 40% easy, 60% medium,
  50% hard of the section's question count, rounded up), so any answer path can be served.

Two counts are reported: approved items only (what a scored mock may use today) and approved plus
draft (what the bank could support once drafts are reviewed). The section with the smallest count
limits the whole exam; the band that limits it is named. Bands: easy 1-3, medium 4-5, hard 6-7.
"""
from __future__ import annotations

POOL_SHARE = {"easy": 0.4, "medium": 0.6, "hard": 0.5}  # keep equal to assessment/forms.py

import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIX = {"standard": (0.30, 0.40, 0.30), "easier": (0.55, 0.45, 0.0), "harder": (0.0, 0.45, 0.55)}
BANDS = ("easy", "medium", "hard")


def band(d: int) -> str:
    return "easy" if d <= 3 else "medium" if d <= 5 else "hard"


def split(total: int, shares: tuple[float, float, float]) -> dict[str, int]:
    """Same rounding as assessment/forms.py _split."""
    easy, medium = round(total * shares[0]), round(total * shares[1])
    hard = total - easy - medium
    if shares[2] == 0:
        medium, hard = total - easy, 0
    return {"easy": easy, "medium": medium, "hard": hard}


def needs(exam: str) -> dict[str, dict[str, int]]:
    spec = json.loads((ROOT / "content" / exam / "blueprint/test_structure.json").read_text())
    out: dict[str, dict[str, int]] = {}
    for sec in spec["sections"]:
        need = Counter({b: 0 for b in BANDS})
        if "parts" in sec or "questions_per_module" in sec:
            if "parts" in sec:
                n1, n2 = sec["parts"][0]["questions"], sec["parts"][1]["questions"]
            else:
                n1 = n2 = sec["questions_per_module"]
            need.update(split(n1, MIX["standard"]))
            need.update(split(n2, MIX["easier"]))
            need.update(split(n2, MIX["harder"]))
        elif "questions" in sec:
            q = sec["questions"]
            need.update({b: math.ceil(q * share) for b, share in POOL_SHARE.items()})
        else:
            continue
        out[sec["section"]] = dict(need)
    return out


def pools(exam: str) -> dict[tuple[str, bool], Counter]:
    """(section, approved_only) -> items per band."""
    res: dict[tuple[str, bool], Counter] = {}
    for f in sorted((ROOT / "content" / exam / "items").glob("*.json")):
        raw = json.loads(f.read_text())
        for it in raw["items"] if isinstance(raw, dict) else raw:
            if it.get("status") not in ("approved", "published", "draft"):
                continue
            b = band(int(it["difficulty_initial"]))
            res.setdefault((it["section"], False), Counter())[b] += 1
            if it["status"] in ("approved", "published"):
                res.setdefault((it["section"], True), Counter())[b] += 1
    return res


def report(exam: str) -> dict:
    need, pool = needs(exam), pools(exam)
    sections = {}
    for sec, nb in need.items():
        row = {"need_per_form": nb}
        for label, approved in (("approved", True), ("with_drafts", False)):
            have = pool.get((sec, approved), Counter())
            per = {b: (have[b] // nb[b] if nb[b] else None) for b in BANDS}
            limit = min((v, b) for b, v in per.items() if v is not None)
            row[label] = {"items": {b: have[b] for b in BANDS}, "forms": limit[0], "limited_by": limit[1]}
        sections[sec] = row
    return {"exam": exam, "sections": sections,
            "forms_approved": min(s["approved"]["forms"] for s in sections.values()),
            "forms_with_drafts": min(s["with_drafts"]["forms"] for s in sections.values())}


def main(argv: list[str]) -> int:
    exams = [e["id"] for e in json.loads((ROOT / "content/exams.json").read_text())["exams"]
             if (ROOT / "content" / e["content_dir"] / "items").is_dir()]
    # CFA uses linear item-set forms (no "sections" blueprint); covered by cfa/bank_readiness.py.
    exams = [e for e in exams
             if "sections" in json.loads((ROOT / "content" / e / "blueprint/test_structure.json").read_text())]
    reports = [report(e) for e in exams]
    if "--json" in argv:
        print(json.dumps(reports, indent=1))  # noqa: T201
        return 0
    for r in reports:
        print(f"{r['exam'].upper()}: {r['forms_approved']} full mocks from approved items, "  # noqa: T201
              f"{r['forms_with_drafts']} once drafts are reviewed")
        for sec, s in r["sections"].items():
            a, d = s["approved"], s["with_drafts"]
            print(f"  {sec}: need/form {s['need_per_form']}; approved {a['items']} -> {a['forms']} "  # noqa: T201
                  f"(limited by {a['limited_by']}); with drafts {d['items']} -> {d['forms']} "
                  f"(limited by {d['limited_by']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
