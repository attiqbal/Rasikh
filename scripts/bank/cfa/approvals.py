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


def bumped(exam: str) -> dict[str, int]:
    """Versions of generated items whose content changed after approval (content/<exam>/review/version_bumps.json).

    A generator always writes version 1; when a later fix changes an item that keeps its id, the new version is
    recorded here so the builder stamps it (invariant 4: an edit is a new version, never an in-place change).
    """
    path = ROOT / "content" / exam / "review" / "version_bumps.json"
    return json.loads(path.read_text()) if path.exists() else {}


def apply_bumps(items: list[dict], exam: str) -> list[dict]:
    bumps = bumped(exam)
    for it in items:
        it["version"] = max(it["version"], bumps.get(it["question_id"], 1))
    return items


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
