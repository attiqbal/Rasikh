"""The exam registry: which exams Examutor teaches, and where each one's content lives.

`content/exams.json` lists every exam (live or planned). Each live exam has its own content folder
(`content/<content_dir>/`) with the same layout as `content/sat`: blueprint, items, lessons,
plans, traps, scoring. Code that reads content asks this module for the folder instead of
hard-coding a path, so a second exam is a new folder plus a registry entry
(docs/architecture/ADDING_AN_EXAM.md).
"""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

CONTENT = Path(__file__).resolve().parents[4] / "content"
REGISTRY = CONTENT / "exams.json"
DEFAULT_EXAM = "sat"
STAGES = ("university-entry", "graduate-entry", "profession", "skill-certs", "school")


@dataclass(frozen=True)
class Exam:
    id: str
    name: str
    short: str
    status: str  # "live" (can be enrolled in) or "planned"
    listed: bool  # named on the public site
    content_dir: str
    stage: str = ""  # where it sits in the catalogue: see STAGES
    subject: str = ""  # which subject shelf
    disclaimer: str = ""  # trademark and non-affiliation line shown with this exam
    score_label: str = ""  # how the exam is scored, e.g. "400 to 1600" or "Pass or fail"


class UnknownExam(ValueError):
    pass


@lru_cache(maxsize=1)
def all_exams() -> tuple[Exam, ...]:
    raw = json.loads(REGISTRY.read_text(encoding="utf-8"))["exams"]
    return tuple(Exam(e["id"], e["name"], e["short"], e["status"], bool(e["listed"]),
                      e["content_dir"], e.get("stage", ""), e.get("subject", ""),
                      e.get("disclaimer", ""), e.get("score_label", "")) for e in raw)


def get(exam_id: str) -> Exam:
    found = next((e for e in all_exams() if e.id == exam_id), None)
    if found is None:
        raise UnknownExam(exam_id)
    return found


def live(exam_id: str) -> Exam:
    """The exam if students can enrol in it now; UnknownExam otherwise."""
    exam = get(exam_id)
    if exam.status != "live":
        raise UnknownExam(exam_id)
    return exam


def content_dir(exam_id: str = DEFAULT_EXAM) -> Path:
    """Folder holding an exam's blueprint, items, lessons, plans, traps and scoring files."""
    return CONTENT / get(exam_id).content_dir
