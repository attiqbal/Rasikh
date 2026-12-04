"""Write the exam-grade Math candidates (math_exam.py) to content/sat/items/math-exam-candidates.json.

Run from backend/: uv run python ../scripts/bank/gen_math_exam.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bands  # noqa: E402
import math_exam  # noqa: E402
import s6_text  # noqa: E402
from common import ROOT, apply_approvals, apply_versions, write_batch  # noqa: E402

NOTE = ("Exam-grade candidates: individually written Math items, keys checked by code in math_exam.py. "
        "Drafts until an independent blind solve and human review.")

def build_final() -> list[dict]:
    items = math_exam.build()
    for it in items:
        s6_text.apply(it)
        bands.apply_band(it)
    apply_versions(items)
    apply_approvals(items)
    return items


if __name__ == "__main__":
    items = build_final()
    write_batch(ROOT / "content/sat/items/math-exam-candidates.json", "math-exam-candidates", items, NOTE)
    print("math exam candidates", len(items))
