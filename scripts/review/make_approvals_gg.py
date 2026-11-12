"""Write content/<exam>/review/approvals-2026-11-11.json for the GRE and GMAT banks (delegated AI review).

Usage (repo root): python3 scripts/review/make_approvals_gg.py <review-data.json>
<review-data.json> is written by the review run: {"solved": {id: answer-record}, "agree": [...], "adjudicated_ok": [...],
"flags": {...}, "prior_disagree": {...}}. An item is approved when its current version passes every automated gate
(delegated_audit_gg.py), the fresh blind solve of 2026-11-11 matched the key (or a hand check showed the key right and
the solver wrong), nothing was flagged, no earlier solver disagreed, and it is not an exact duplicate.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import delegated_audit_gg as audit  # noqa: E402

ROOT = HERE.parents[1]
APPROVAL_ID = "approved-2026-11-11-ai"
REVIEWER = "Atif (delegated, AI-verified)"
DATE = "2026-11-11"
METHOD_ID = "ai-blind-solve-v3"
METHOD = (
    "Delegated by Atif on 2026-11-11 (\"go for AI approval\"; no human reviewer). Checks: (1) automated gates of "
    "delegated_audit_gg.py (schema, formatting artefacts, typos, answer-length cue, distinct options, exact duplicates, "
    "provenance and copyright declaration); (2) a fresh blind solve of every item, without keys, by Sonnet 5.5 against "
    "the current text, on top of the earlier blind solves by Sonnet, Fable and Haiku and the exact-arithmetic keys of the "
    "generators; a disagreement was adjudicated by hand and the item held unless the key was shown right; (3) any "
    "item an earlier solver (other than Haiku) disagreed with, or that a solver flagged as ambiguous or broken, is held. "
    "Approval is provisional until pilot response statistics exist; difficulty bands are estimates."
)


def main(argv: list[str]) -> int:
    data = json.loads(Path(argv[1]).read_text())
    failed, dups, bank = audit.run()
    agree = set(data["agree"]) | set(data["adjudicated_ok"])
    held: dict[str, str] = {}
    for q, it in bank.items():
        if it["status"] == "retired":
            held[q] = "retired"
        elif q in failed:
            held[q] = "failed automated gate: " + ", ".join(failed[q])
        elif q in dups:
            held[q] = f"exact duplicate of {dups[q]}"
        elif q in data["flags"]:
            held[q] = f"solver flagged {data['flags'][q]['flag']}: {data['flags'][q].get('note') or ''}"[:200]
        elif q in data["prior_disagree"]:
            held[q] = "an earlier blind solver disagreed with the key"
        elif q in data["hold_extra"]:
            held[q] = data["hold_extra"][q]
        elif q not in agree:
            held[q] = "fresh blind solve disagreed with the key"
    for exam in audit.EXAMS:
        items = {q: it["version"] for q, it in sorted(bank.items()) if it["_exam"] == exam and q not in held}
        exam_held = {q: r for q, r in sorted(held.items()) if bank[q]["_exam"] == exam}
        rec = {"approval_id": APPROVAL_ID, "reviewer": REVIEWER, "date": DATE, "method_id": METHOD_ID, "method": METHOD,
               "approved_count": len(items), "held_count": len(exam_held), "held": exam_held, "items": items}
        out = ROOT / f"content/{exam}/review/approvals-{DATE}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
        print(f"{exam}: {len(items)} approved, {len(exam_held)} held")  # noqa: T201
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
