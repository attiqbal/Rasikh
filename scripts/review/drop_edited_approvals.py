"""Drop approval-record entries whose item moved to a new version (the convention of 2026-11-11).

Usage (repo root): python scripts/review/drop_edited_approvals.py
An approval names one exact item version. When an item is edited it gets a new version (bump_versions.py), so the
old entry no longer names a real version and the new version is a draft until a person approves it again.
Each record keeps a note saying how many entries it dropped and why. Running it twice changes nothing.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / "content/sat/review"


def main() -> None:
    versions = {it["question_id"]: it["version"]
                for f in sorted((ROOT / "content/sat/items").glob("*.json"))
                for it in json.loads(f.read_text())["items"]}
    for f in sorted([REVIEW / "approvals.json", *REVIEW.glob("approvals-*.json")]):
        rec = json.loads(f.read_text())
        stale = sorted(q for q, v in rec["items"].items() if versions.get(q) != v)
        if not stale:
            continue
        for q in stale:
            del rec["items"][q]
        rec["approved_count"] = len(rec["items"])
        rec["note_2026_12_04"] = (f"{len(stale)} entries dropped on 2026-12-04: the items were edited in the SAT item audit fix (S6) "
                                  "and moved to a new version, which is a draft until reviewed again.")
        f.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
        print(f"{f.name}: dropped {len(stale)}")  # noqa: T201


if __name__ == "__main__":
    main()
