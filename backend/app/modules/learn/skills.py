"""The student's skill map: every SAT skill with a mastery level and what to practise next."""

import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.assessment.service import skill_results
from app.modules.curriculum import exams, learning_path
from app.modules.learn import mastery
from app.modules.question_bank.service import skills_of

CATALOGUE = exams.content_dir("sat") / "blueprint/skills.json"  # the SAT default


@dataclass(frozen=True)
class SkillInfo:
    skill_id: str
    name: str
    section: str
    domain: str


def catalogue(exam: str = exams.DEFAULT_EXAM) -> list[SkillInfo]:
    data = json.loads((exams.content_dir(exam) / "blueprint/skills.json").read_text())
    return [SkillInfo(s["skill_id"], s["name"], s["section"], s["domain"]) for s in data["skills"]]


def skill_map(db: Session, student_id: UUID,
              exam: str = exams.DEFAULT_EXAM) -> dict[str, Any]:
    rows = skill_results(db, student_id)
    skill_of = skills_of(db, list({v for v, _, _ in rows}))
    per_skill: dict[str, list[bool]] = {}
    for vid, ok, _when in rows:  # oldest first
        per_skill.setdefault(skill_of.get(vid, "unknown"), []).append(ok)
    skills = []
    for info in catalogue(exam):
        res = per_skill.get(info.skill_id, [])
        skills.append({
            "skill_id": info.skill_id, "name": info.name, "section": info.section,
            "domain": info.domain, "level": mastery.level(res), "answered": len(res),
            "recent_accuracy": mastery.accuracy(res)})
    skip = learning_path.essay_skills(exam)
    return {"mastery_version": mastery.MASTERY_VERSION, "skills": skills,
            "focus": _focus([s for s in skills if s["skill_id"] not in skip])}


def _focus(skills: list[dict[str, Any]]) -> str | None:
    """The skill to practise next: the weakest with 3 or more answers, else an untouched one."""
    started = [s for s in skills if s["level"] == "building" and s["answered"] >= 3]
    if started:
        return str(min(started, key=lambda s: s["recent_accuracy"] or 0)["skill_id"])
    fresh = [s for s in skills if s["level"] == "not_started"]
    return str(fresh[0]["skill_id"]) if fresh else None
