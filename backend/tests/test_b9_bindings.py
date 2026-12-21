"""B9's task tutor and ask-this-lesson read real B2 lessons and B3 tasks (21 Dec 2026).

Before this, `copilot.api` returned `NoLessons()` and `NoTasks()`, so no pupil could reach either
feature through the API. The AI layer may not import B3 (it reaches the learning loop and
scoring), so the composition root binds B3's task source; lessons come straight from B2.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

import app.main  # noqa: F401  (binds the task source)
from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.copilot import api as copilot_api
from app.modules.copilot.ports import B3Tasks, NoTasks, TaskText, tasks_for
from app.modules.identity.service import IdentityService
from app.modules.schools.service import Schools
from app.modules.study_space.ports import B2Lessons


def test_the_app_binds_b3_tasks_and_b2_lessons(session: Session,
                                               mail: FakeEmailSender) -> None:
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    assert isinstance(tasks_for(session, schools), B3Tasks)
    assert isinstance(copilot_api.get_tasks(session, schools), B3Tasks)
    lessons = copilot_api.get_lessons(object())  # type: ignore[arg-type]
    assert isinstance(lessons, B2Lessons)


@dataclass(frozen=True)
class _B3Text:
    assignment_id: uuid.UUID
    class_id: uuid.UUID
    organisation_id: uuid.UUID
    subject: str
    title: str
    instructions: str
    standard_ids: tuple[uuid.UUID, ...]
    supervised: bool
    open: bool
    hints: tuple[dict[str, Any], ...] = ()


class _Assignments:
    def __init__(self, t: _B3Text | None) -> None:
        self.t = t

    def task_for_pupil(self, assignment_id: uuid.UUID, pupil_id: uuid.UUID,
                       now: datetime) -> _B3Text | None:
        return self.t

    def assignment_class(self, assignment_id: uuid.UUID) -> uuid.UUID | None:
        return self.t.class_id if self.t else None


def test_b3_tasks_maps_the_task_and_keeps_none() -> None:
    std = uuid.uuid4()
    t = _B3Text(uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), "science", "Plants",
                "Explain photosynthesis.", (std,), supervised=True, open=False)
    got = B3Tasks(_Assignments(t)).task_for_pupil(t.assignment_id, uuid.uuid4(),
                                                  datetime.now(UTC))
    assert got == TaskText(t.assignment_id, t.class_id, t.organisation_id, "science", "Plants",
                           "Explain photosynthesis.", [std], supervised=True, open=False)
    assert B3Tasks(_Assignments(t)).assignment_class(t.assignment_id) == t.class_id
    assert B3Tasks(_Assignments(None)).task_for_pupil(uuid.uuid4(), uuid.uuid4(),
                                                      datetime.now(UTC)) is None
    assert isinstance(NoTasks().task_for_pupil(uuid.uuid4(), uuid.uuid4(), datetime.now(UTC)),
                      type(None))
