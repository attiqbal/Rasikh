"""Stamp CFA item approvals from content/<exam>/review/approvals-*.json (same rule as the SAT/GRE/GMAT banks).

A record names the exact item version a reviewer approved; an item is `approved` only when its current version is in a
record, so an edit (new version) returns it to draft until it is reviewed again (invariant 4). Approval is provisional:
blind solves by Claude models only (no human reviewer), see content/<exam>/review/ for the records of each batch.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def records(exam: str) -> list[dict]:
    return [json.loads(f.read_text()) for f in sorted((ROOT / "content" / exam / "review").glob("approvals-*.json"))]


def stamp(items: list[dict], exam: str) -> list[dict]:
    recs = records(exam)
    for it in items:
        rec = next((r for r in recs if r["items"].get(it["question_id"]) == it["version"]), None)
        if rec is None:
            continue
        it["status"] = "approved"
        it["reviewer"] = rec["reviewer"]
        it.setdefault("validation_results", {})["approval"] = {
            "approval_id": rec["approval_id"], "date": rec["date"], "method": rec["method_id"], "provisional": True}
    return items
