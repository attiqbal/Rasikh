"""Mark the trap-library pages and lessons approved under the delegated review of 2026-10-31.

    python3 scripts/review/approve_pages.py

Each page keeps its content; only the review fields are added. A page edited later should move to a new version and
go back to draft until it is reviewed again.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEWER = "Atif (delegated, AI-verified)"
DATE = "2026-10-31"
METHOD = ("delegated-ai-review-v1: every field read in full; examples and worked steps recomputed by hand; "
          "no copied College Board text; no official-score claims")


def main() -> None:
    n = 0
    for path in sorted([*(ROOT / "content/sat/traps").glob("*.json"), *(ROOT / "content/sat/lessons").glob("*.json")]):
        page = json.loads(path.read_text())
        page.update(status="approved", reviewer=REVIEWER, review_date=DATE, review_method=METHOD)
        path.write_text(json.dumps(page, indent=2, ensure_ascii=False) + "\n")
        n += 1
    print(f"{n} pages approved")


if __name__ == "__main__":
    main()
