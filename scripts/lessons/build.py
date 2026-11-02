"""Write the lesson drafts to content/sat/lessons. Run from the repo root: python3 scripts/lessons/build.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import math_lessons  # noqa: E402
import rw_lessons  # noqa: E402
from common import write  # noqa: E402

if __name__ == "__main__":
    paths = write(rw_lessons.build() + math_lessons.build())
    print(f"wrote {len(paths)} lessons")  # noqa: T201
