"""CFA items are approved exactly when an approval record names their current version (invariant 4)."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("exam", ["cfa-l1", "cfa-l2", "cfa-l3"])
def test_approved_iff_recorded(exam: str) -> None:
    recorded: dict[str, set[int]] = {}
    for f in (ROOT / "content" / exam / "review").glob("approvals-*.json"):
        for qid, ver in json.loads(f.read_text())["items"].items():
            recorded.setdefault(qid, set()).add(ver)
    seen = 0
    for f in (ROOT / "content" / exam / "items").glob("*.json"):
        for it in json.loads(f.read_text())["items"]:
            seen += 1
            want = it["version"] in recorded.get(it["question_id"], set())
            assert (it["status"] == "approved") == want, it["question_id"]
            if want:
                assert it["validation_results"]["approval"]["provisional"] is True
    assert seen
