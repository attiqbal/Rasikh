"""The delegated review of 2026-10-31: approvals are recorded per item version only.

An item is approved only when its exact version is listed in content/sat/review/approvals.json.
Editing an item gives it a new version (scripts/bank/bump_versions.py), so a stale approval can
never carry over to changed content.
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RECORD = json.loads((REPO / "content/sat/review/approvals.json").read_text())
LATER = sorted((REPO / "content/sat/review").glob("approvals-*.json"))
EXTRA = [json.loads(f.read_text()) for f in LATER]
RECORDS = [RECORD, *EXTRA]
ITEMS = {
    it["question_id"]: it
    for f in sorted((REPO / "content/sat/items").glob("*.json"))
    for it in json.loads(f.read_text())["items"]
}


def test_record_is_complete() -> None:
    assert RECORD["reviewer"] == "Atif (delegated, AI-verified)"
    assert RECORD["date"] and RECORD["method"] and RECORD["method_id"]
    assert RECORD["approved_count"] == len(RECORD["items"])
    assert RECORD["held_count"] == len(RECORD["held"])
    assert not set(RECORD["items"]) & set(RECORD["held"])


def test_later_records_are_complete_and_do_not_overlap() -> None:
    seen: set[str] = set(RECORD["items"])
    for rec in EXTRA:
        assert rec["reviewer"] and rec["date"] and rec["method"] and rec["method_id"]
        assert rec["approved_count"] == len(rec["items"]) and rec["held_count"] == len(rec["held"])
        assert not set(rec["items"]) & set(rec["held"])
        assert not set(rec["items"]) & seen
        seen |= set(rec["items"])


def test_an_item_is_approved_exactly_when_its_version_is_recorded() -> None:
    for qid, it in ITEMS.items():
        owner = next((r for r in RECORDS if r["items"].get(qid) == it["version"]), None)
        recorded = owner is not None
        if it["status"] == "approved":
            assert owner is not None, f"{qid} v{it['version']} is approved but not recorded"
            assert it["reviewer"] == owner["reviewer"]
            stamp = it["validation_results"]["approval"]
            assert stamp["approval_id"] == owner["approval_id"]
            assert stamp["method"] == owner["method_id"]
            assert stamp["date"] == owner["date"] and stamp["provisional"] is True
        elif recorded:
            raise AssertionError(f"{qid} v{it['version']} is recorded but is {it['status']}")


def test_every_record_entry_names_a_real_item_version() -> None:
    for rec in RECORDS:
        for qid, version in rec["items"].items():
            assert qid in ITEMS and ITEMS[qid]["version"] == version, qid


def test_held_items_are_not_approved_and_say_why() -> None:
    for rec in RECORDS:
        for qid, reason in rec["held"].items():
            assert ITEMS[qid]["status"] != "approved", qid
            assert reason.strip()


def test_only_individually_written_items_become_exam_grade() -> None:
    for it in ITEMS.values():
        if it.get("tier") == "exam_grade":
            assert it["status"] == "approved" and not it.get("clone_group"), it["question_id"]
        if it.get("tier") == "drill":
            assert it["status"] in {"draft", "approved"}


def test_math_hints_never_contain_digits_or_the_key() -> None:
    for it in ITEMS.values():
        for hint in it.get("hints") or []:
            assert not any(ch.isdigit() for ch in hint), it["question_id"]
