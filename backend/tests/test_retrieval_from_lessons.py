# ruff: noqa: F811  (fixtures are imported)
"""Weekly retrieval reads lessons planned for the class (item 31), not only assignments."""

from datetime import date
from uuid import uuid4

import tests.test_learner_profile_service as base
from app.modules.retrieval import service as retrieval
from app.modules.retrieval.service import LessonsTaught
from tests.b2_support import B2, b2  # noqa: F401
from tests.test_b2_lessons import NOW, TODAY, _lesson
from tests.test_learner_profile_service import world  # noqa: F401


def test_lessons_planned_for_the_class_count_as_taught(b2: B2) -> None:
    svc, w = b2.lessons, b2.w
    lid = _lesson(b2, "rt-1")
    svc.publish(w.teacher, lid, NOW)
    svc.plan(w.teacher, base.CLASS, lid, planned_for=TODAY, client_key="rp-1", now=NOW)
    taught = LessonsTaught(svc).taught(base.CLASS, date(2026, 8, 1), date(2026, 9, 30))
    assert [(t.standard_id, t.subject, t.day, t.source) for t in taught] == [
        (w.standards[0], "arabic", TODAY, "lesson")]
    assert LessonsTaught(svc).taught(uuid4(), date(2026, 8, 1), date(2026, 9, 30)) == []


def test_the_app_binds_lessons_as_a_retrieval_source() -> None:
    import app.main  # noqa: F401  (binds at import)

    assert any(True for _ in retrieval._EXTRA)
