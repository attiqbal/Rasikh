"""The learning path: the order Examutor teaches each subject in (content/sat/learning_path.json).

Subjects (Math, Reading and Writing, Test-day skills) hold units in teaching order. A unit lists
its basics videos and its skills; after it comes a unit check, a mixed practice set over the
unit's skills. The size of a unit check is fixed here by deterministic code (`unit-check-v1`),
and its questions are drawn and marked by the normal practice engine.
"""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from app.modules.curriculum import exams

PATH_FILE = exams.content_dir("sat") / "learning_path.json"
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


@lru_cache(maxsize=1)
def raw() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(PATH_FILE.read_text())
    return data


def version() -> str:
    return str(raw()["path_version"])


@lru_cache(maxsize=1)
def units() -> tuple[Unit, ...]:
    return tuple(
        Unit(u["id"], s["id"], u["title"], u["summary"], tuple(u["basics"]), tuple(u["skills"]))
        for s in raw()["subjects"] for u in s["units"])


def unit(unit_id: str) -> Unit | None:
    return next((u for u in units() if u.unit_id == unit_id), None)


def unit_check_plan(u: Unit) -> list[tuple[str, int]]:
    """(skill, questions) for a unit check, in the unit's skill order. Empty if it has no skills."""
    if not u.skills:
        return []
    per = max(UNIT_CHECK_MIN_PER_SKILL, math.ceil(UNIT_CHECK_TARGET / len(u.skills)))
    per = min(per, UNIT_CHECK_MAX // len(u.skills))
    return [(s, per) for s in u.skills]
