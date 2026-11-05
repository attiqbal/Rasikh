"""Write the exam-grade Math candidates (math_exam.py) to content/sat/items/math-exam-candidates.json.

Run from backend/: uv run python ../scripts/bank/gen_math_exam.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bands  # noqa: E402
import math_exam  # noqa: E402
from common import ROOT, apply_approvals, apply_versions, write_batch  # noqa: E402

NOTE = ("Exam-grade candidates: individually written Math items, keys checked by code in math_exam.py. "
        "Drafts until an independent blind solve and human review.")

if __name__ == "__main__":
    items = math_exam.build()
    for it in items:
        bands.apply_band(it)
    apply_versions(items)
    apply_approvals(items)
    write_batch(ROOT / "content/sat/items/math-exam-candidates.json", "math-exam-candidates", items, NOTE)
    print("math exam candidates", len(items))
