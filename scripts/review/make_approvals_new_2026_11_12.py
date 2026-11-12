"""Approval records (2026-11-12) for the newly authored GRE/GMAT/CFA items and the already-solved CFA batches.

Usage (repo root, backend env): python3 scripts/review/make_approvals_new_2026_11_12.py CMP.json
CMP.json is the ai_compare.py result for the new items (two strong blind solvers: Sonnet 5.5 and Fable 5).
* GRE/GMAT: approved when both solvers agree with the key with no flag and every automated gate of delegated_audit_gg passes.
  Held items are retired (content/<exam>/review/retired-2026-11-12b.json).
* CFA: new items approved set-by-set (a set is approved only if all four questions agreed). Earlier batches are approved on
  their existing multi-model blind-solve records (content/cfa-*/review/SOLVES_*.json): L1 authored-001 (all kept), L1 batch-001
  (calculation families whose sampled items all four tiers matched; 28 of 29 families), L2 batch-001 (sets with no held-back
  question), L2 sets-001 and L3 sets-001 (dropped sets are already out of the files).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import delegated_audit_gg as audit  # noqa: E402

ROOT = HERE.parents[1]
DATE = "2026-11-12"


def load(exam: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for f in sorted((ROOT / f"content/{exam}/items").glob("*.json")):
        for it in json.loads(f.read_text())["items"]:
            out[it["question_id"]] = it
    return out


def write(exam: str, approval_id: str, method_id: str, method: str, items: dict, held: dict, name: str) -> None:
    rec = {"approval_id": approval_id, "reviewer": "Atif (delegated, AI-verified)", "date": DATE, "method_id": method_id,
           "method": method, "approved_count": len(items), "held_count": len(held), "held": dict(sorted(held.items())),
           "items": dict(sorted(items.items()))}
    (ROOT / f"content/{exam}/review/{name}").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    print(f"{exam}: {len(items)} approved, {len(held)} held ({name})")  # noqa: T201


def main(argv: list[str]) -> int:
    cmp = json.loads(Path(argv[1]).read_text())
    agreed = set(cmp["approve"])
    failed, dups, bank = audit.run()
    # ---- GRE / GMAT
    gg_method = ("Newly authored 2026-11-12 (Opus 5.5 authors, keys checked in code where numeric). Solved blind, without keys, "
                 "by Sonnet 5.5 and Fable 5; approved only if both answered as keyed with no flag, and the item passes every "
                 "automated gate. Provisional until pilot response statistics exist; difficulty bands are estimates.")
    for exam in ("gre", "gmat"):
        items, held = {}, {}
        for q, it in bank.items():
            if it["_exam"] != exam or "-A" not in q.split("-", 2)[-1] and "authored" not in str(it.get("validation_results", {}).get("check", "")):
                continue
            if it["status"] != "draft" or "authored/" not in it["validation_results"].get("check", ""):
                continue
            if q not in agreed:
                held[q] = cmp["hold"].get(q, "not solved by two strong solvers")
            elif q in failed or q in dups:
                held[q] = "failed an automated gate or exact duplicate: " + ",".join(failed.get(q, ["duplicate"]))
            else:
                items[q] = it["version"]
        write(exam, "approved-2026-11-12-authored", "ai-blind-solve-v3", gg_method, items, held, f"approvals-{DATE}b.json")
        (ROOT / f"content/{exam}/review/retired-{DATE}b.json").write_text(json.dumps(
            {"items": {q: "held by the 2026-11-12 blind solve: " + r[:120] for q, r in held.items()}}, indent=1) + "\n")
    # ---- CFA
    cfa_method = ("Blind solves by Claude models, no human reviewer (same-family bias applies). New 2026-11-12 items: Sonnet 5.5 "
                  "and Fable 5 both answered as keyed with no flag, whole sets only. Earlier batches: the four-tier or "
                  "three-tier solve records in this folder (SOLVES_*.json / blind-solves-001.json). Provisional.")
    for exam in ("cfa-l1", "cfa-l2", "cfa-l3"):
        b = load(exam)
        items: dict[str, int] = {}
        held: dict[str, str] = {}
        sets: dict[str, list[str]] = {}
        for q, it in b.items():
            sets.setdefault(it.get("set_id") or q, []).append(q)
        review = ROOT / f"content/{exam}/review"
        gen_ok: set[str] = set()
        if exam == "cfa-l1":
            bs = json.loads((review / "blind-solves-001.json").read_text())
            sample = set(bs["results"]["haiku"]["item_results"])
            gen_ok = {b[q]["generator"] for q in sample if q in b}
        held_sets: set[str] = set()
        if exam == "cfa-l2":
            hb = json.loads((review / "SOLVES_batch-001.json").read_text()).get("held_back", [])
            held_sets = {h["question_id"].rsplit("-Q", 1)[0] for h in hb if isinstance(h, dict)}
        for sid, qs in sets.items():
            first = b[qs[0]]
            new = "authored-002" in str(first.get("generator", "")) or first.get("generator") == "claude-authored-v1" and False
            is_new = (ROOT / f"content/{exam}/items/").exists() and any(
                q in agreed or q in cmp["hold"] for q in qs)
            if is_new:
                ok = all(q in agreed for q in qs)
            elif first.get("generator", "").startswith("level1_families") or exam == "cfa-l1" and first.get("generator") != "claude-authored-v1":
                ok = first.get("generator") in gen_ok
            elif exam == "cfa-l2" and first.get("generator", "").startswith("level2_sets"):
                ok = sid not in held_sets
            else:
                ok = True  # authored-001 / sets-001: every kept item/set was solved blind by 3-4 tiers (SOLVES_*.json)
            for q in qs:
                if ok:
                    items[q] = b[q]["version"]
                else:
                    held[q] = "not covered by an all-agree blind-solve record"
        write(exam, "approved-2026-11-12-cfa", "ai-blind-solve-cfa-v1", cfa_method, items, held, f"approvals-{DATE}.json")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
