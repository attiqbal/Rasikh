"""Reviewed difficulty bands (from the independent ChatGPT and Fable reviews) applied to generated items.

reviewed_bands.json maps question_id to the band a reviewer assigned after solving the item. Bands feed the score
estimate, so mock forms should prefer them: each item records `difficulty_basis` ("reviewed" or "author") and keeps the
author's band in `difficulty_author` when a reviewer changed it.
"""
from __future__ import annotations

import json
from pathlib import Path

REVIEWED = json.loads((Path(__file__).resolve().parent / "reviewed_bands.json").read_text())
# One band lower where the 2026-11-11 blind solve found a draft easier than tagged
# (scripts/review/audit_bands.py). Drafts only; difficulty_basis is left as it was.
_AUDIT = json.loads((Path(__file__).resolve().parent / "audit_bands.json").read_text())
AUDIT_METHOD, AUDIT = _AUDIT["method"], _AUDIT["bands"]


def apply_audit_band(item: dict) -> dict:
    band = AUDIT.get(item["question_id"])
    if band is not None and band != item["difficulty_initial"]:
        item["validation_results"]["difficulty_before_audit"] = item["difficulty_initial"]
        item["validation_results"]["difficulty_review"] = AUDIT_METHOD
        item["difficulty_initial"] = band
    return item


def apply_band(item: dict, override: int | None = None) -> dict:
    band = override if override is not None else REVIEWED.get(item["question_id"])
    if item["skill_id"] == "RW-EOI-02" and override is None:
        # Reviews of rhetorical synthesis predate the v2 rewrite (PR #13), so those bands no longer describe these items.
        band = None
    if band is not None and band != item["difficulty_initial"]:
        item["validation_results"]["difficulty_author"] = item["difficulty_initial"]
        item["difficulty_initial"] = band
    item["validation_results"]["difficulty_basis"] = "reviewed" if band is not None else "author"
    return apply_audit_band(item)
