"""B2's answer to B8's `LessonSource` port: the published lessons planned for a class over some
days, for closure-mode lesson packs.

Only what pupils may see leaves here: the pupil text of each section (never teacher notes or
check questions) of lessons released to the class. Standards come from the version's tags.
"""
from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import select

from app.modules.continuity.ports import LessonContent, LessonSection
from app.modules.contracts.standards_tags import StandardTag, tag_store
from app.modules.lessons import template as templates
from app.modules.lessons.models import ClassPlan, Lesson, LessonVersion
from app.modules.lessons.service import TAG_KIND
from app.modules.schools.models import SchoolClass
from app.modules.tenancy.query import scoped

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def _plans(db: Session, org: uuid.UUID, class_id: uuid.UUID, start: date, end: date
           ) -> list[tuple[ClassPlan, LessonVersion, Lesson]]:
    q = (scoped(select(ClassPlan, LessonVersion, Lesson), ClassPlan.organisation_id, {org})
         .join(LessonVersion, LessonVersion.id == ClassPlan.version_id)
         .join(Lesson, Lesson.id == ClassPlan.lesson_id)
         .where(ClassPlan.class_id == class_id, ClassPlan.planned_for >= start,
                ClassPlan.planned_for <= end, ClassPlan.status != "skipped",
                ClassPlan.released_to_pupils.is_(True), LessonVersion.status == "published")
         .order_by(ClassPlan.planned_for, ClassPlan.created_at))
    return [(p, v, les) for p, v, les in db.execute(q).all()]


def planned_tags(db: Session, org: uuid.UUID, class_id: uuid.UUID, day: date,
                 slot_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, list[StandardTag]]:
    """Standards of the lesson planned in each timetable slot on `day` (for B1's source)."""
    wanted = set(slot_ids)
    store = tag_store(db)
    return {p.slot_ref: store.tags_for(TAG_KIND, v.id)
            for p, v, _ in _plans(db, org, class_id, day, day)
            if p.slot_ref is not None and p.slot_ref in wanted}


def _text(value: Any, lang: str) -> str:
    if isinstance(value, dict):
        v = value.get(lang)
        return v.strip() if isinstance(v, str) else ""
    return ""


def _sections(v: LessonVersion) -> list[LessonSection]:
    try:
        tpl = templates.get(v.template)
    except KeyError:
        tpl = None
    langs = ("ar", "en") if v.language == "both" else (v.language,)
    out: list[LessonSection] = []
    for s in v.sections or []:
        code = str(s.get("code", ""))
        d = tpl.section(code) if tpl else None
        for lang in langs:
            body = _text(s.get("pupil_text"), lang)
            if body:
                out.append(LessonSection(heading_ar=d.title_ar if d else code,
                                         heading_en=d.title_en if d else code,
                                         body=body, language=lang))
    return out


class PlannedLessons:
    def lessons_for(self, db: Session, class_id: uuid.UUID, start: date, end: date
                    ) -> Sequence[LessonContent]:
        cls = db.get(SchoolClass, class_id)
        if cls is None:
            return []
        store = tag_store(db)
        return [LessonContent(
            lesson_ref=str(p.id), class_id=class_id, day=p.planned_for, subject=les.subject,
            title=v.title, language="ar" if v.language == "both" else v.language,
            sections=tuple(_sections(v)), tags=tuple(store.tags_for(TAG_KIND, v.id)))
            for p, v, les in _plans(db, cls.organisation_id, class_id, start, end)]


SOURCE = PlannedLessons()
