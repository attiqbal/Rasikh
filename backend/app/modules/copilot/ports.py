"""What the AI layer needs from other modules, as interfaces. It never reads their tables.

- `Directory`: WS3's schools service (memberships, classes, rosters, parent links), adapted by
  `learner_intelligence.ports.SchoolsProfileDirectory`.
- `LessonSource`: B2's `LessonsService.lesson_text(class_id, lesson_id)`: the version released
  to that class, pupil-facing text only (no teacher notes, no check answers).
- `TaskSource`: B3's `AssignmentsService.task_for_pupil(assignment_id, pupil_id, now)` and
  `assignment_class(assignment_id)`.
- `StandardLines`: standards' codes and wording for briefs, over WS2's standards service.

`B3Tasks` adapts B3's assignments service; the lessons adapter is `study_space.ports.B2Lessons`.
Both are bound in `api.py` (21 Dec 2026: until then the endpoints answered "not found", so no
pupil could reach the task tutor or ask-this-lesson). `NoLessons` and `NoTasks` stay for tests
and for running the AI layer without B2 or B3.
"""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol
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


class _B3Assignments(Protocol):
    """The part of B3's `AssignmentsService` the tutor reads. A protocol, so this module never
    imports B3 (which reaches the learning loop and scoring)."""

    def task_for_pupil(self, assignment_id: UUID, pupil_id: UUID, now: datetime) -> Any: ...
    def assignment_class(self, assignment_id: UUID) -> UUID | None: ...


class B3Tasks:
    """`TaskSource` over B3's `AssignmentsService` (the pupil must be on the class roster; the
    service decides whether the task is open by server time)."""

    def __init__(self, assignments: _B3Assignments) -> None:
        self.assignments = assignments

    def task_for_pupil(self, assignment_id: UUID, pupil_id: UUID,
                       now: datetime) -> TaskText | None:
        t = self.assignments.task_for_pupil(assignment_id, pupil_id, now)
        if t is None:
            return None
        return TaskText(assignment_id=t.assignment_id, class_id=t.class_id,
                        organisation_id=t.organisation_id, subject=t.subject, title=t.title,
                        instructions=t.instructions, standard_ids=list(t.standard_ids),
                        supervised=t.supervised, open=t.open)

    def assignment_class(self, assignment_id: UUID) -> UUID | None:
        return self.assignments.assignment_class(assignment_id)


# The composition root (app.main) binds how to build B3's task source for a request; the AI
# layer cannot build it itself without importing B3. Unbound (tests, AI layer alone): no task.
type TaskFactory = Callable[[Any, Any], TaskSource]  # (db session, Schools) -> TaskSource
_task_factory: list[TaskFactory] = []


def bind_tasks(factory: TaskFactory) -> None:
    _task_factory[:] = [factory]


def tasks_for(db: Any, schools: Any) -> TaskSource:
    return _task_factory[0](db, schools) if _task_factory else NoTasks()
