"""Write content/sat/review/approvals.json: which item versions the delegated review approved (2026-10-31).

Run from the repo root with the backend environment (the generators need SymPy):
    cd backend && uv run python ../scripts/review/make_approvals.py

An item is approved when its current version passes every gate in delegated_audit.py and no hold rule applies. The
generators (gen_math.py, gen_rw.py) then stamp `approved` on exactly those versions; batch-001.json is stamped by this
script. Change an item and it gets a new version (bump_versions.py), so it is no longer in this record and returns to
draft until it is reviewed again.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "bank")]

import delegated_audit as audit  # noqa: E402
import gen_math  # noqa: E402
import gen_rw  # noqa: E402
from common import APPROVALS_FILE, ROOT, apply_approvals  # noqa: E402

APPROVAL_ID = "delegated-2026-10-31"
REVIEWER = "Atif (delegated, AI-verified)"
DATE = "2026-10-31"
METHOD_ID = "delegated-ai-review-v1"  # stamped on each item; the full text is in approvals.json and the review document
METHOD = (
    "Delegated by Atif on 2026-10-31 (no human reviewer): an AI review that checked each item against the review "
    "workflow. (1) Automated gates on every item: schema, option shape, formatting artefacts, rationale coverage, "
    "typable answers, Math hints and worked steps. (2) Keys: Math keys are computed and asserted by the generators "
    "(SymPy); Reading and Writing keys were blind-solved without the key by two to four independent AI solvers "
    "(ChatGPT, Fable 5, Sonnet 5.5, and this reviewer) with no disagreement on the final text. (3) Every Math "
    "template family (120) was read in rendered form for wording, distractors, hints and steps, and every figure type "
    "was rendered and checked. (4) Originality scan against the reference texts, and fact checks of real-world claims. "
    "Approval is provisional until pilot response statistics exist; difficulty bands are estimates."
)
LENGTH_CUE = 1.3  # a key this much longer than the next-longest option gives the answer away


def hold_reason(item: dict) -> str | None:
    if item["status"] == "retired":
        return "retired"
    if item["section"] == "reading_writing" and item["answer_type"] == "multiple_choice":
        lengths = [len(o) for o in item["options"]]
        key = lengths[ord(item["correct_answer"]) - 65]
        rest = sorted(lengths, reverse=True)
        if key == rest[0] and key >= LENGTH_CUE * rest[1]:
            return "the correct option is much longer than every other option (answer cue); rewrite the options"
    return None


def main() -> None:
    batch001 = ROOT / "content/sat/items/batch-001.json"
    b1 = json.loads(batch001.read_text())
    items = [it for group in (*gen_rw.build().values(), *gen_math.build().values()) for it in group] + b1["items"]
    approved: dict[str, int] = {}
    held: dict[str, str] = {}
    for it in items:
        failed = audit.gate_item(it)
        reason = hold_reason(it) or (f"failed automated gate: {', '.join(failed)}" if failed else None)
        if reason:
            held[it["question_id"]] = reason
        else:
            approved[it["question_id"]] = it["version"]
    record = {"approval_id": APPROVAL_ID, "reviewer": REVIEWER, "date": DATE, "method_id": METHOD_ID, "method": METHOD,
              "approved_count": len(approved), "held_count": len(held),
              "held": dict(sorted(held.items())), "items": dict(sorted(approved.items()))}
    APPROVALS_FILE.parent.mkdir(parents=True, exist_ok=True)
    APPROVALS_FILE.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
    apply_approvals(b1["items"])
    batch001.write_text(json.dumps(b1, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(approved)} approved, {len(held)} held")
    for q, why in record["held"].items():
        print(f"  held {q}: {why}")


if __name__ == "__main__":
    main()
