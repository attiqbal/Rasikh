"""Lessons in the school evidence pack (rating criterion 2.1): how many lessons were planned and
taught in the school year, and how many Qatar standards they carried. Aggregates only; no figure
here is about a pupil or a named teacher."""

from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.contracts.standards_tags import tag_store
from app.modules.lessons.models import ClassPlan, Lesson
from app.modules.lessons.service import TAG_KIND
from app.modules.tenancy.query import scoped


class LessonsSection:
    key: str = "b2.lessons"
    criteria: tuple[str, ...] = ("2.1",)

    def build(self, db: Session, organisation_id: UUID, school_year: int,
              min_pupils: int) -> dict[str, Any]:
        window = (ClassPlan.planned_for >= date(school_year, 8, 1),
                  ClassPlan.planned_for < date(school_year + 1, 8, 1))
        rows = db.execute(scoped(
            select(Lesson.subject, Lesson.grade, func.count(), func.count(ClassPlan.taught_at),
                   func.count(func.distinct(ClassPlan.class_id)))
            .join(Lesson, Lesson.id == ClassPlan.lesson_id).where(*window)
            .group_by(Lesson.subject, Lesson.grade).order_by(Lesson.subject, Lesson.grade),
            ClassPlan.organisation_id, {organisation_id})).all()
        taught = set(db.scalars(scoped(
            select(ClassPlan.version_id).where(*window, ClassPlan.taught_at.is_not(None))
            .distinct(), ClassPlan.organisation_id, {organisation_id})))
        tags = tag_store(db)
        standards = {t for v in taught for t in tags.tags_for(TAG_KIND, v)}
        return {"has_evidence": bool(rows), "lessons_planned": sum(r[2] for r in rows),
                "lessons_taught": sum(r[3] for r in rows),
                "standards_in_taught_lessons": len(standards),
                "by_subject": [{"subject": s, "grade": g, "planned": p, "taught": t,
                                "classes": c} for s, g, p, t, c in rows]}
