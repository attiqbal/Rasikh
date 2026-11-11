"""Difficulty re-tag from the 2026-11-11 blind solve (one band lower where the solver found it easier).

Usage: python scripts/review/audit_bands.py SOLVES_DIR

SOLVES_DIR holds the audit's blind-solve JSONL files ({"id", "band": E|M|H, ...}). The author's band
maps to a level (E 1-3, M 4-5, H 6-7). Where the solver's level is lower, the item moves down ONE
band, never more. A template family moves only when every sampled member was rated lower, and then
the whole family moves. Approved SAT items are left alone (a change would make a new version and
send them back to draft); they are listed in the output for a person to decide.

Writes scripts/bank/audit_bands.json and scripts/bank/gre_gmat/audit_bands.json (question_id ->
band). These are inputs to the generators, which keep difficulty_basis as it was (so no draft becomes
servable) and record difficulty_review and difficulty_before_audit.
Bands stay advisory until real response data calibrate them (SCORING_MODEL.md).
"""

import collections
import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RANK = {"E": 0, "M": 1, "H": 2}
METHOD = "audit-2026-11-11-blind-solve-minus-one"


def level(d: int) -> str:
    return "E" if d <= 3 else ("M" if d <= 5 else "H")


def family(it: dict) -> str | None:
    """Template family of a generated item (as the audit sampled it), or None if hand-written."""
    v = (it.get("validation_results") or {}).get("key_verified_by", "")
    comp = "computed" in v or "code check" in v or "machine" in (it.get("author") or "")
    if not comp or it["_file"] in ("math-exam-candidates.json", "quant-written.json"):
        return None
    g = it.get("clone_group") or (it.get("validation_results") or {}).get("check") or it["question_id"]
    return f"{it['_exam']}:{re.sub(r':\d+$', '', g)}"


def main(solves_dir: str) -> None:
    solved = {}
    for f in glob.glob(f"{solves_dir}/*.jsonl"):
        for ln in open(f):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get("band") in RANK:
                solved[r["id"]] = r["band"]
    approved = json.loads((ROOT / "content/sat/review/approvals.json").read_text())["items"]
    items = []
    for f in sorted(glob.glob(str(ROOT / "content/*/items/*.json"))):
        ex = f.split("/content/")[1].split("/")[0]
        for it in json.loads(Path(f).read_text())["items"]:
            if it.get("status") == "retired" or not isinstance(it.get("difficulty_initial"), int):
                continue
            it["_exam"], it["_file"] = ex, Path(f).name
            items.append(it)
    fam_votes = collections.defaultdict(list)
    for it in items:
        fam = family(it)
        if fam and it["question_id"] in solved:
            vr = it.get("validation_results") or {}
            d0 = vr.get("difficulty_before_audit", it["difficulty_initial"])
            lower = RANK[solved[it["question_id"]]] < RANK[level(d0)]
            fam_votes[fam].append(lower)
    out = {"sat": {}, "gre_gmat": {}}
    held = []
    for it in items:
        q, d = it["question_id"], it["difficulty_initial"]
        vr = it.get("validation_results") or {}
        if vr.get("difficulty_review") == METHOD:  # already moved: start from the band before
            d = vr["difficulty_before_audit"]
        fam = family(it)
        if fam:
            votes = fam_votes.get(fam)
            move = bool(votes) and all(votes)
        else:
            move = q in solved and RANK[solved[q]] < RANK[level(d)]
        if not move or d <= 1:
            continue
        if it["_exam"] == "sat" and q in approved:
            held.append(q)
            continue
        out["sat" if it["_exam"] == "sat" else "gre_gmat"][q] = d - 1
    for key, path in (("sat", "scripts/bank/audit_bands.json"),
                      ("gre_gmat", "scripts/bank/gre_gmat/audit_bands.json")):
        (ROOT / path).write_text(json.dumps(
            {"method": METHOD, "bands": dict(sorted(out[key].items()))}, indent=1) + "\n")
    (ROOT / "content/sat/review/audit_bands_held.json").write_text(json.dumps(
        {"method": METHOD, "note": "Approved items the audit rated easier than tagged; left unchanged "
         "so they stay approved. A person decides whether to re-tag them (new version, re-review).",
         "items": sorted(held)}, indent=1) + "\n")
    print({k: len(v) for k, v in out.items()}, "approved SAT held:", len(held))


if __name__ == "__main__":
    main(sys.argv[1])
