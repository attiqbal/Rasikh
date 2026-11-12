"""Write content/<exam>/review/approvals-2026-11-12.json: round 2 of the delegated AI review (rewrites and typo fixes).

Usage (repo root): python3 scripts/review/make_approvals_gg_round2.py <round2.json>
<round2.json> is {"approve": [ids that two independent blind solvers (Sonnet 5.5 and Fable 5) answered as keyed, with no
flag], "hold": [ids that did not], "waived": [ids whose round-1 blind solve agreed and whose only gate hit was a hand-checked
false positive]}. An item is approved only if its current version passes every automated gate.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import delegated_audit_gg as audit  # noqa: E402

ROOT = HERE.parents[1]
DATE = "2026-11-12"
METHOD = (
    "Round 2 of the delegated review (Atif, 2026-11-12: \"rewrite and rereview all the pending questions\"). Held items "
    "from round 1 were rewritten as new versions (or retired as exact duplicates, or had template typos fixed in the "
    "generator). Each new version was solved blind, without keys, by two models (Sonnet 5.5 and Fable 5); an item is "
    "approved only if both answered as keyed with no ambiguity flag and it passes every automated gate. Five round-1 "
    "items whose only hit was a hand-checked gate false positive are approved on their round-1 blind solve. "
    "Approval is provisional until pilot response statistics exist."
)


def main(argv: list[str]) -> int:
    data = json.loads(Path(argv[1]).read_text())
    failed, dups, bank = audit.run()
    ok = set(data["approve"]) | set(data["waived"])
    held: dict[str, str] = {}
    for q in sorted(data["hold"]):
        held[q] = "round-2 blind solvers disagreed with the key or flagged the item as ambiguous"
    for q in sorted(ok):
        if q in failed or q in dups or bank[q]["status"] == "retired":
            held[q] = "failed an automated gate, duplicate or retired"
    for exam in audit.EXAMS:
        items = {q: bank[q]["version"] for q in sorted(ok) if bank[q]["_exam"] == exam and q not in held}
        exam_held = {q: r for q, r in held.items() if bank[q]["_exam"] == exam}
        rec = {"approval_id": "approved-2026-11-12-ai", "reviewer": "Atif (delegated, AI-verified)", "date": DATE,
               "method_id": "ai-blind-solve-v3", "method": METHOD, "approved_count": len(items),
               "held_count": len(exam_held), "held": exam_held, "items": items}
        out = ROOT / f"content/{exam}/review/approvals-{DATE}.json"
        out.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
        print(f"{exam}: {len(items)} approved, {len(exam_held)} held")  # noqa: T201
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
