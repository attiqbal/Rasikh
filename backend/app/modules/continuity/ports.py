"""What continuity needs from streams that merge later, as interfaces bound at their merge.

- `TimetableSource` (B1, timetable): the lesson slots of a class on a day.
- `LessonSource` (B2, lessons): the published lessons of a class over some days, with their
  sections and standard tags, for printable packs.

B1 and B2 call `TIMETABLE.bind(...)` / `LESSONS.bind(...)` from their own module when they merge.
Until then the empty defaults apply: a closure starts with no remote sessions and teachers add
them, and a pack needs lessons. Tests bind fakes with `.override()`.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import TYPE_CHECKING, Protocol

from app.modules.contracts._binding import Slot
from app.modules.contracts.standards_tags import StandardTag

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


@dataclass(frozen=True)
class LessonSlot:
    slot_ref: str  # B1's slot id, as text
    class_id: uuid.UUID
    subject: str
    starts_at: datetime
    ends_at: datetime
    teacher_id: uuid.UUID | None = None
    tags: tuple[StandardTag, ...] = ()


@dataclass(frozen=True)
class LessonSection:
    heading_ar: str
    heading_en: str
    body: str  # plain text; packs escape it
    language: str = "ar"  # "ar" or "en": the body's language and direction


@dataclass(frozen=True)
class LessonContent:
    lesson_ref: str
    class_id: uuid.UUID
    day: date
    subject: str
    title: str
    language: str  # "ar" or "en"
    sections: Sequence[LessonSection] = field(default_factory=tuple)
    tags: tuple[StandardTag, ...] = ()


class TimetableSource(Protocol):
    def slots_for(self, db: "Session", class_id: uuid.UUID, day: date) -> Sequence[LessonSlot]: ...


class LessonSource(Protocol):
    def lessons_for(self, db: "Session", class_id: uuid.UUID, start: date, end: date
                    ) -> Sequence[LessonContent]: ...


class _NoTimetable:
    def slots_for(self, db: "Session", class_id: uuid.UUID, day: date) -> Sequence[LessonSlot]:
        return ()


class _NoLessons:
    def lessons_for(self, db: "Session", class_id: uuid.UUID, start: date, end: date
                    ) -> Sequence[LessonContent]:
        return ()


TIMETABLE: Slot[TimetableSource] = Slot("b8.timetable")
TIMETABLE.bind(_NoTimetable())
LESSONS: Slot[LessonSource] = Slot("b8.lessons")
LESSONS.bind(_NoLessons())
