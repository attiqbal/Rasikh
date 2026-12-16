"""What the study space needs from other modules, as interfaces. It never reads their tables.

- `Directory` and `LessonSource`: the same ports as B9 (`copilot.ports`): WS3's schools service
  and B2's `LessonsService.lesson_text` (released, pupil-facing text only).
- `ResourceSource`: B2's library, for text resources the teacher may read.
- `StandardLines`: standards' codes and wording, over WS2.
"""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.modules.copilot.ports import (
    Directory,
    LessonSection,
    LessonSource,
    LessonText,
    StandardLines,
)
from app.modules.lessons.service import LessonsService
from app.modules.library.service import LibraryService, NotFound

__all__ = ["B2Lessons", "Directory", "LessonSource", "LibraryResources", "ResourceSource",
           "ResourceText", "StandardLines"]


@dataclass(frozen=True)
class ResourceText:
    resource_id: UUID
    organisation_id: UUID
    version: int
    title: str
    language: str
    body: str
    standard_ids: list[UUID]


class ResourceSource(Protocol):
    def text_resource(self, actor_id: UUID, resource_id: UUID) -> ResourceText | None:
        """The latest version's text, if the actor may read the resource and it is text."""
        ...


class LibraryResources:
    """`ResourceSource` over B2's `LibraryService` (staff read rights; text resources only:
    reading files such as PDFs is a later step)."""

    def __init__(self, library: LibraryService) -> None:
        self.library = library

    def text_resource(self, actor_id: UUID, resource_id: UUID) -> ResourceText | None:
        lib = self.library
        try:
            r = lib.readable(actor_id, resource_id)
            v = lib.version(resource_id)
        except NotFound:
            return None
        if v.body is None:
            return None
        sids = lib.standard_ids([resource_id]).get(resource_id, [])
        return ResourceText(r.id, r.organisation_id, v.number, r.title, r.language, v.body,
                            sids)


class B2Lessons:
    """`LessonSource` over B2's `LessonsService.lesson_text` (released, pupil-facing text only).
    B2 has its own `LessonText` type; this copies it into the AI layer's port type."""

    def __init__(self, lessons: LessonsService) -> None:
        self.lessons = lessons

    def lesson_text(self, class_id: UUID, lesson_id: UUID) -> LessonText | None:
        t = self.lessons.lesson_text(class_id, lesson_id)
        if t is None:
            return None
        return LessonText(t.lesson_id, t.version, t.class_id, t.organisation_id, t.title,
                          t.language, list(t.standard_ids), list(t.standard_codes),
                          [LessonSection(s.section_id, s.kind, s.heading, s.body,
                                         s.body_ar or None, s.body_en or None)
                           for s in t.sections])
