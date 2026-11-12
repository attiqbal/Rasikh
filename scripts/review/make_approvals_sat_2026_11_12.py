"""Write content/sat/review/approvals-2026-11-12.json from a compare result (ai_compare.py output).

Usage (repo root): python3 scripts/review/make_approvals_sat_2026_11_12.py CMP.json
Approves a draft only when two strong blind solvers answered as keyed with no flag AND the item passes every gate in
delegated_audit.py and make_approvals.hold_reason (length cue), and is not an exact duplicate of an earlier item.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "bank")]
import delegated_audit as audit  # noqa: E402
from make_approvals import hold_reason  # noqa: E402

ROOT = HERE.parents[1]
DATE = "2026-11-12"
METHOD = (
    "Atif asked on 2026-11-12 for question banks for all exams. Each draft was solved blind, without keys, by two strong "
    "models from different families (Sonnet 5.5 and Fable 5; earlier rounds' solves are reused for items unchanged since). "
    "An item is approved only if both answered as keyed with no ambiguity/cue/broken flag, it passes every automated gate "
    "of delegated_audit.py and the length-cue rule, and it is not an exact duplicate. Approval is provisional until pilot "
    "response statistics exist; difficulty bands are estimates."
)


def main(argv: list[str]) -> int:
    cmp = json.loads(Path(argv[1]).read_text())
    bank = audit.load_bank()
    dups = audit.exact_duplicates(bank) if hasattr(audit, "exact_duplicates") else {}
    held = dict(cmp["hold"])
    items: dict[str, int] = {}
    for q in cmp["approve"]:
        it = bank[q]
        if it["status"] != "draft":
            continue
        fails = audit.gate_item(it)
        reason = hold_reason(it) or (f"failed automated gate: {', '.join(fails)}" if fails else None)
        if q in dups:
            reason = "exact duplicate"
        if reason:
            held[q] = reason
        else:
            items[q] = it["version"]
    rec = {"approval_id": "approved-2026-11-12-ai", "reviewer": "Atif (delegated, AI-verified)", "date": DATE,
           "method_id": "ai-blind-solve-v3", "method": METHOD, "approved_count": len(items), "held_count": len(held),
           "held": dict(sorted(held.items())), "items": dict(sorted(items.items()))}
    out = ROOT / f"content/sat/review/approvals-{DATE}.json"
    out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(items)} approved, {len(held)} held")  # noqa: T201
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
