"""The 2026-12-03 difficulty re-tag of approved SAT items (scripts/review/retag_held.py).

Atif decided to apply the re-tags the 2026-11-11 audit had held. A published question is immutable
(invariant 4), so each item moved one band lower as a NEW version, and the approval record names
that version. These tests pin the two promises made in the record: the band moved exactly one
lower, and nothing a student reads or is marked against changed.
"""
import hashlib
import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
REVIEW = REPO / "content/sat/review"
# Bookkeeping the re-tag is allowed to touch; every other field is the approved question.
BOOKKEEPING = {"version", "difficulty_initial", "reviewer", "status", "updated_at"}
VR_BOOKKEEPING = {"approval", "difficulty_before_audit", "difficulty_review"}


def fingerprint(item: dict[str, Any]) -> str:
    kept = {k: v for k, v in item.items() if k not in BOOKKEEPING}
    kept["validation_results"] = {k: v for k, v in (item.get("validation_results") or {}).items()
                                  if k not in VR_BOOKKEEPING}
    blob = json.dumps(kept, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def _load() -> tuple[dict[str, Any], dict[str, Any], dict[str, str]]:
    record = json.loads((REVIEW / "approvals-2026-12-03.json").read_text())
    items = {it["question_id"]: it
             for f in sorted((REPO / "content/sat/items").glob("*.json"))
             for it in json.loads(f.read_text())["items"]}
    before = json.loads((REVIEW / "retag-2026-12-03-fingerprints.json").read_text())["items"]
    return record, items, before


def test_every_held_item_was_retagged_and_none_is_left() -> None:
    record, _items, before = _load()
    held = json.loads((REVIEW / "audit_bands_held.json").read_text())
    assert held["items"] == []
    assert set(held["applied"]) == set(before)
    assert len(before) == 723
    # An item edited after the re-tag (for example the S6 wording fix) moved to a newer version
    # and left this record.
    superseded = set(before) - set(record["items"])
    assert set(record["items"]) <= set(before)
    assert all(_items[qid]["version"] > 2 for qid in superseded), sorted(superseded)[:5]


def test_each_item_moved_exactly_one_band_lower_as_a_new_version() -> None:
    record, items, _before = _load()
    bands = json.loads((REPO / "scripts/bank/audit_bands.json").read_text())
    for qid, version in record["items"].items():
        it = items[qid]
        vr = it["validation_results"]
        assert it["version"] == version and version >= 2, qid
        assert it["status"] == "approved", qid
        assert it["difficulty_initial"] == vr["difficulty_before_audit"] - 1 >= 1, qid
        assert vr["difficulty_review"] == bands["method"], qid


def test_the_question_itself_is_exactly_as_approved_before() -> None:
    _record, items, before = _load()
    kept = json.loads((REVIEW / "approvals-2026-12-03.json").read_text())["items"]
    changed = [qid for qid, mark in before.items()
               if qid in kept and fingerprint(items[qid]) != mark]
    assert changed == []
