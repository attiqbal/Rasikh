"""What the AI layer needs from other modules, as interfaces. It never reads their tables.

- `Directory`: WS3's schools service (memberships, classes, rosters, parent links), adapted by
  `learner_intelligence.ports.SchoolsProfileDirectory`.
- `LessonSource`: B2's `LessonsService.lesson_text(class_id, lesson_id)`: the version released
  to that class, pupil-facing text only (no teacher notes, no check answers).
- `TaskSource`: B3's `AssignmentsService.task_for_pupil(assignment_id, pupil_id, now)` and
  `assignment_class(assignment_id)`.
- `StandardLines`: standards' codes and wording for briefs, over WS2's standards service.

Until B2 and B3 merge, `NoLessons` and `NoTasks` answer "not found", so the endpoints are safe
and tests use fakes. The adapters are swapped in the B9 merge with B2 and B3 (one line each in
`api.py`).
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.policy.store import ScopeChain
from app.modules.schools.service import SchoolClass
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership


class Directory(Protocol):
    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...


@dataclass(frozen=True)
class LessonSection:
    section_id: str  # review, small_steps, worked_example, check_everyone, ...
    kind: str
    heading: str
    body: str
    body_ar: str | None = None  # set when the lesson is written in both languages
    body_en: str | None = None


@dataclass(frozen=True)
class LessonText:
    lesson_id: UUID
    version: int
    class_id: UUID
    organisation_id: UUID
    title: str
    language: str  # "ar", "en" or "both"
    standard_ids: list[UUID]
    standard_codes: list[str]
    sections: list[LessonSection]


class LessonSource(Protocol):
    def lesson_text(self, class_id: UUID, lesson_id: UUID) -> LessonText | None: ...


@dataclass(frozen=True)
class TaskText:
    assignment_id: UUID
    class_id: UUID
    organisation_id: UUID
    subject: str
    title: str
    instructions: str
    standard_ids: list[UUID]
    supervised: bool  # in-class assessed work: the tutor is always off
    open: bool  # published, opened and not past its closing time (server time)
    hints: list[str] = field(default_factory=list)


class TaskSource(Protocol):
    def task_for_pupil(self, assignment_id: UUID, pupil_id: UUID,
                       now: datetime) -> TaskText | None: ...
    def assignment_class(self, assignment_id: UUID) -> UUID | None: ...


class StandardLines(Protocol):
    def lines(self, standard_ids: Iterable[UUID], language: str) -> list[str]: ...


class NoLessons:
    """Until B2's lessons service is merged: no lesson is found."""

    def lesson_text(self, class_id: UUID, lesson_id: UUID) -> LessonText | None:
        return None


class NoTasks:
    """Until B3's assignments service is merged: no task is found."""

    def task_for_pupil(self, assignment_id: UUID, pupil_id: UUID,
                       now: datetime) -> TaskText | None:
        return None

    def assignment_class(self, assignment_id: UUID) -> UUID | None:
        return None


class SqlStandardLines:
    """`StandardLines` over WS2: "CODE: wording", in the language asked where the standard has
    it, else the language it is written in."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def lines(self, standard_ids: Iterable[UUID], language: str) -> list[str]:
        out = []
        for s in self.standards.by_ids(list(standard_ids)):
            text = (s.title_ar or s.title_en) if language == "ar" else (s.title_en or s.title_ar)
            out.append(f"{s.code}: {text or ''}".strip())
        return out
