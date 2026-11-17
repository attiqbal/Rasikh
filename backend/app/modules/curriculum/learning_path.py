"""The learning path: the order Examutor teaches each subject in
(content/<exam>/learning_path.json, one per live course).

Subjects (Math, Reading and Writing, Test-day skills) hold units in teaching order. A unit lists
its basics videos and its skills; after it comes a unit check, a mixed practice set over the
unit's skills. The size of a unit check is fixed here by deterministic code (`unit-check-v1`),
and its questions are drawn and marked by the normal practice engine.
"""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.modules.curriculum import exams

UNIT_CHECK_VERSION = "unit-check-v1"
# A unit check asks about ten questions, at least two per skill, never more than twenty.
UNIT_CHECK_TARGET = 10
UNIT_CHECK_MIN_PER_SKILL = 2
UNIT_CHECK_MAX = 20


@dataclass(frozen=True)
class Unit:
    unit_id: str
    subject: str
    title: str
    summary: str
    basics: tuple[str, ...]
    skills: tuple[str, ...]
    exam: str = exams.DEFAULT_EXAM
    # False for a unit with no question sets to draw from (an essay unit).
    check: bool = True


def path_file(exam: str = exams.DEFAULT_EXAM) -> Path:
    return exams.content_dir(exam) / "learning_path.json"


def has_path(exam: str) -> bool:
    """Whether a live course has a hand-built path with units (the CFA files are study orders)."""
    return exams.get(exam).status == "live" and path_file(exam).is_file()


@lru_cache(maxsize=8)
def raw(exam: str = exams.DEFAULT_EXAM) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path_file(exam).read_text())
    return data


def version(exam: str = exams.DEFAULT_EXAM) -> str:
    return str(raw(exam)["path_version"])


@lru_cache(maxsize=8)
def units(exam: str = exams.DEFAULT_EXAM) -> tuple[Unit, ...]:
    return tuple(
        Unit(u["id"], s["id"], u["title"], u["summary"], tuple(u["basics"]), tuple(u["skills"]),
             exam, bool(u.get("check", True)))
        for s in raw(exam)["subjects"] for u in s["units"])


def unit(unit_id: str) -> Unit | None:
    """A unit of any live course; unit ids are unique across courses."""
    for e in exams.all_exams():
        if has_path(e.id):
            found = next((u for u in units(e.id) if u.unit_id == unit_id), None)
            if found:
                return found
    return None


def essay_skills(exam: str = exams.DEFAULT_EXAM) -> frozenset[str]:
    """Skills with a lesson but no question sets (units with `check: false`): never offered as a
    practice focus, because there is nothing to draw."""
    if not has_path(exam):
        return frozenset()
    return frozenset(s for u in units(exam) if not u.check for s in u.skills)


def unit_check_plan(u: Unit) -> list[tuple[str, int]]:
    """(skill, questions) for a unit check, in the unit's skill order. Empty if it has no skills."""
    if not u.skills or not u.check:
        return []
    per = max(UNIT_CHECK_MIN_PER_SKILL, math.ceil(UNIT_CHECK_TARGET / len(u.skills)))
    per = min(per, UNIT_CHECK_MAX // len(u.skills))
    return [(s, per) for s in u.skills]
