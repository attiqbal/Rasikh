"""Lessons: short, original, reviewed teaching units for one skill.

Lessons live in `content/sat/lessons/*.json` so people can review them like questions. A lesson
is shown to students only once its status is `approved` (or, for a private test with
`EXAMUTOR_SERVE_UNREVIEWED_ITEMS`, while it is still a draft, clearly labelled). Block kinds:
text, worked_example, key_points, and checkpoint (a real practice question on the lesson's
skill, drawn and marked by the practice engine, never by the lesson file).
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.config import Settings
from app.modules.curriculum import exams

LESSON_DIR = exams.content_dir("sat") / "lessons"
BLOCK_KINDS = ("text", "worked_example", "key_points", "checkpoint")
SERVABLE = ("approved",)


class LessonError(ValueError):
    pass


@dataclass(frozen=True)
class Lesson:
    lesson_id: str
    skill_id: str
    title: str
    summary: str
    minutes: int
    status: str
    version: int
    blocks: tuple[dict[str, Any], ...]

    @property
    def unreviewed(self) -> bool:
        return self.status not in SERVABLE


def validate(raw: dict[str, Any]) -> Lesson:
    try:
        blocks = tuple(raw["blocks"])
        for b in blocks:
            if b["type"] not in BLOCK_KINDS:
                raise LessonError(f"unknown block type {b['type']!r}")
            if b["type"] == "worked_example" and not (b.get("problem") and b.get("steps")):
                raise LessonError("a worked example needs a problem and steps")
            if b["type"] == "text" and not b.get("body"):
                raise LessonError("a text block needs a body")
            if b["type"] == "key_points" and not b.get("items"):
                raise LessonError("key points need items")
        if not any(b["type"] == "checkpoint" for b in blocks):
            raise LessonError("a lesson needs at least one checkpoint")
        return Lesson(raw["lesson_id"], raw["skill_id"], raw["title"], raw["summary"],
                      int(raw["minutes"]), raw["status"], int(raw["version"]), blocks)
    except KeyError as exc:
        raise LessonError(f"missing field {exc}") from exc


def load_all(directory: Path = LESSON_DIR) -> list[Lesson]:
    """The SAT's lessons, or those of any folder."""
    return [validate(json.loads(p.read_text())) for p in sorted(directory.glob("*.json"))]


def visible(settings: Settings, exam: str | None = None) -> list[Lesson]:
    """Lessons a student may open: one exam's, or every exam's when no exam is given.

    Lesson and skill ids are unique across exams, so a lookup by id searches all of them while
    lists shown to a student ask for their course.
    """
    chosen = [exam] if exam else [e.id for e in exams.all_exams()]
    found: list[Lesson] = []
    for code in chosen:
        if code == exams.DEFAULT_EXAM:
            found += load_all()
            continue
        folder = exams.content_dir(code) / "lessons"
        if folder.is_dir():
            found += load_all(folder)
    return [lesson for lesson in found if not lesson.unreviewed or settings.serve_unreviewed_items]


def public(lesson: Lesson, detail: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {
        "lesson_id": lesson.lesson_id, "skill_id": lesson.skill_id, "title": lesson.title,
        "summary": lesson.summary, "minutes": lesson.minutes, "unreviewed": lesson.unreviewed,
        "version": lesson.version}
    if detail:
        out["blocks"] = list(lesson.blocks)
    return out


def block_text(block: dict[str, Any]) -> str:
    """A block as plain notes for the tutor. A checkpoint has none: it is a practice question."""
    kind = block["type"]
    if kind == "text":
        return f"{block.get('title', '')}. {block['body']}".strip(". ")
    if kind == "key_points":
        return f"{block.get('title', '')}: " + " ".join(block["items"])
    if kind == "worked_example":
        steps = " ".join(f"Step {i}: {s}" for i, s in enumerate(block["steps"], 1))
        return f"{block.get('title', '')}. Problem: {block['problem']} {steps} Answer: " \
               f"{block.get('answer', '')}"
    return ""


def notes_upto(lesson: Lesson, block_index: int, limit: int = 6000) -> tuple[str, str]:
    """(notes before the current block, the current block) for blocks the student has reached."""
    reached = [block_text(b) for b in lesson.blocks[: block_index + 1]]
    current = reached[-1] if reached else ""
    before = " ".join(t for t in reached[:-1] if t)
    return before[-limit:], current[:limit]
