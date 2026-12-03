"""Apply the held difficulty re-tags of the 2026-11-11 audit to approved SAT items (2026-12-03).

Usage (repo root): python scripts/review/retag_held.py, then regenerate the banks
(scripts/bank/gen_math.py and gen_rw.py).

The audit (scripts/review/audit_bands.py) found 723 approved SAT items easier than tagged and
left them unchanged in content/sat/review/audit_bands_held.json for a person to decide. Atif
decided on 2026-12-03 to apply them. For each held item this script:

- records the band one lower in scripts/bank/audit_bands.json (never more than one band);
- pins the next version in scripts/bank/item_versions.json, because a published question is
  immutable and an edit ships as a new version (invariant 4);
- moves the approval from the record that named the old version to
  content/sat/review/approvals-2026-12-03.json, which names the new version.

Only the difficulty band and its bookkeeping change. The question, options, key and explanation
of every item stay exactly as approved: backend/tests/test_difficulty_retag.py checks each new
version against a fingerprint of the question taken before the change
(content/sat/review/retag-2026-12-03-fingerprints.json). Bands stay estimates until real response data
calibrate them (SCORING_MODEL.md). Running it twice changes nothing.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / "content/sat/review"
HELD = REVIEW / "audit_bands_held.json"
BANDS = ROOT / "scripts/bank/audit_bands.json"
VERSIONS = ROOT / "scripts/bank/item_versions.json"
RECORD = REVIEW / "approvals-2026-12-03.json"
HAND_KEPT = ROOT / "content/sat/items/batch-001.json"  # not generated: edited in place
APPROVAL_ID = "retag-2026-12-03"
REVIEWER = "Atif (approved 2026-12-03, AI-verified)"
METHOD_ID = "difficulty-retag-v1"
METHOD = (
    "Atif decided on 2026-12-03 to apply the difficulty re-tags that the 2026-11-11 audit had held "
    "for him. Each item here was approved before at its previous version. The audit's blind solve "
    "rated it easier than tagged, so its band moves one lower (never more) and it ships as a new "
    "version. Nothing else changed: the question, options, key, explanation and rationales are "
    "identical to the version approved earlier, which a test checks, so the earlier content review "
    "still stands. Approval is provisional until pilot response statistics exist; difficulty bands "
    "are estimates.")


def dump(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def main() -> None:
    held_doc = json.loads(HELD.read_text())
    held = set(held_doc["items"])
    if not held:
        print("nothing held; already applied")
        return
    items = {it["question_id"]: it
             for f in sorted((ROOT / "content/sat/items").glob("*.json"))
             for it in json.loads(f.read_text())["items"] if it["question_id"] in held}
    assert set(items) == held, sorted(held - set(items))[:5]
    bands = json.loads(BANDS.read_text())
    versions = json.loads(VERSIONS.read_text())
    records = {f: json.loads(f.read_text()) for f in sorted(REVIEW.glob("approvals*.json"))}
    approved: dict[str, int] = {}
    moved: dict[Path, list[str]] = {}
    for qid, it in sorted(items.items()):
        band, version = it["difficulty_initial"], it["version"]
        assert it["status"] == "approved" and band > 1, qid
        owner = next(f for f, r in records.items() if r["items"].get(qid) == version)
        del records[owner]["items"][qid]
        moved.setdefault(owner, []).append(qid)
        bands["bands"][qid] = band - 1
        versions[qid] = version + 1
        approved[qid] = version + 1
    for f, qids in moved.items():
        rec = records[f]
        rec["approved_count"] = len(rec["items"])
        rec["note_2026_12_03"] = (
            f"{len(qids)} items moved to approvals-2026-12-03.json: their difficulty band was "
            "re-tagged one lower (Atif, 2026-12-03), which made a new version of each. The content "
            "approved here is unchanged in the new version.")
        dump(f, rec)
    bands["bands"] = dict(sorted(bands["bands"].items()))
    dump(BANDS, bands)
    dump(VERSIONS, dict(sorted(versions.items())))
    dump(RECORD, {"approval_id": APPROVAL_ID, "reviewer": REVIEWER, "date": "2026-12-03",
                  "method_id": METHOD_ID, "method": METHOD, "approved_count": len(approved),
                  "held_count": 0, "held": {}, "items": approved})
    # The hand-kept batch is not built by a generator, so its item is changed here.
    batch = json.loads(HAND_KEPT.read_text())
    for it in batch["items"]:
        if it["question_id"] in held:
            vr = it["validation_results"]
            vr["difficulty_before_audit"] = it["difficulty_initial"]
            vr["difficulty_review"] = bands["method"]
            vr["approval"] = {"approval_id": APPROVAL_ID, "date": "2026-12-03",
                              "method": METHOD_ID, "provisional": True}
            it["difficulty_initial"] -= 1
            it["version"] += 1
            it["reviewer"] = REVIEWER
            it["updated_at"] = "2026-12-03"
    HAND_KEPT.write_text(json.dumps(batch, indent=2, ensure_ascii=False) + "\n")
    held_doc["note"] = ("Applied on 2026-12-03 by Atif's decision (scripts/review/retag_held.py): "
                        f"{len(held)} approved items moved one band lower as new versions, recorded "
                        "in approvals-2026-12-03.json.")
    held_doc["applied"] = sorted(held)
    held_doc["items"] = []
    dump(HELD, held_doc)
    print(f"{len(approved)} items re-tagged")


if __name__ == "__main__":
    main()
