"""Reviewed difficulty bands (from the independent ChatGPT and Fable reviews) applied to generated items.

reviewed_bands.json maps question_id to the band a reviewer assigned after solving the item. Bands feed the score
estimate, so mock forms should prefer them: each item records `difficulty_basis` ("reviewed" or "author") and keeps the
author's band in `difficulty_author` when a reviewer changed it.
"""
from __future__ import annotations

import json
from pathlib import Path

REVIEWED = json.loads((Path(__file__).resolve().parent / "reviewed_bands.json").read_text())


def apply_band(item: dict, override: int | None = None) -> dict:
    band = override if override is not None else REVIEWED.get(item["question_id"])
    if item["skill_id"] == "RW-EOI-02" and override is None:
        # Reviews of rhetorical synthesis predate the v2 rewrite (PR #13), so those bands no longer describe these items.
        band = None
    if band is not None and band != item["difficulty_initial"]:
        item["validation_results"]["difficulty_author"] = item["difficulty_initial"]
        item["difficulty_initial"] = band
    item["validation_results"]["difficulty_basis"] = "reviewed" if band is not None else "author"
    return item
