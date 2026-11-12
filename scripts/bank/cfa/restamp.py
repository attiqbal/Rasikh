"""Re-apply approval records to every CFA item file in place (no content change).

Run from backend/:  uv run python ../scripts/bank/cfa/restamp.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import approvals  # noqa: E402

for exam in ("cfa-l1", "cfa-l2", "cfa-l3"):
    for f in sorted((ROOT / "content" / exam / "items").glob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        before = json.dumps(doc, sort_keys=True)
        approvals.stamp(doc["items"], exam)
        if json.dumps(doc, sort_keys=True) != before:
            f.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        n = sum(1 for i in doc["items"] if i["status"] == "approved")
        print(f"{f.relative_to(ROOT)}: {n}/{len(doc['items'])} approved")
