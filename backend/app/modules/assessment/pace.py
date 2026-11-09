"""Pace: how fast a student answers practice questions, against the pace the real test needs.

The test pace per section is fixed by deterministic code from the blueprint (minutes * 60 /
questions, rounded): about 71 s a question in Reading and Writing and 95 s in Math. Times are
the per-question times the practice client reports (`time_ms`); they are a study aid only and
never change marking. Versioned as `pace-v1` (invariant 3).
"""

import json
import statistics
from functools import lru_cache
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.assessment.models import PracticeItem, PracticeSet
from app.modules.curriculum import exams
from app.modules.question_bank.service import skills_of

PACE_VERSION = "pace-v1"
RECENT = 10  # answers per skill that count towards its pace
STRUCTURE = exams.content_dir("sat") / "blueprint/test_structure.json"


@lru_cache(maxsize=1)
def targets() -> dict[str, int]:
    """Seconds per question the real test allows, by section."""
    sections = json.loads(STRUCTURE.read_text())["sections"]
    return {s["section"]: round(s["minutes"] * 60 / s["questions"]) for s in sections}


def median_seconds(times_ms: list[int]) -> int | None:
    return round(statistics.median(times_ms) / 1000) if times_ms else None


def student_pace(db: Session, student_id: UUID) -> dict[str, Any]:
    """Median seconds per question over each skill's last 10 timed practice answers."""
    rows = db.execute(
        select(PracticeItem.question_version_id, PracticeItem.time_ms, PracticeItem.is_correct)
        .join(PracticeSet, PracticeSet.id == PracticeItem.practice_set_id)
        .where(PracticeSet.student_profile_id == student_id,
               PracticeItem.answered_at.is_not(None), PracticeItem.time_ms.is_not(None))
        .order_by(PracticeItem.answered_at)).all()
    skill_of = skills_of(db, list({vid for vid, _, _ in rows}))
    per: dict[str, list[tuple[int, bool]]] = {}
    for vid, ms, ok in rows:
        per.setdefault(skill_of.get(vid, "unknown"), []).append((int(ms or 0), bool(ok)))
    skills = {}
    for skill, answers in per.items():
        recent = answers[-RECENT:]
        skills[skill] = {"timed": len(recent),
                         "median_seconds": median_seconds([ms for ms, _ in recent]),
                         "correct": sum(ok for _, ok in recent)}
    return {"pace_version": PACE_VERSION, "targets": targets(), "skills": skills}
