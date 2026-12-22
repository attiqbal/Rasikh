"""Assignments and feedback in the school evidence pack (rating criteria 3.2 and 3.3): work set,
work handed in, feedback released and next steps acted on, and catch-up groups. Aggregates
only; figures about pupils are hidden below the school's minimum number."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.assignments.models import Assignment, Feedback, NextStepResponse, Submission
from app.modules.gradebook.models import Group
from app.modules.tenancy.query import scoped


class GradebookSection:
    key: str = "b3.gradebook"
    criteria: tuple[str, ...] = ("3.2", "3.3")

    def build(self, db: Session, organisation_id: UUID, school_year: int,
              min_pupils: int) -> dict[str, Any]:
        start = datetime(school_year, 8, 1, tzinfo=UTC)
        end = datetime(school_year + 1, 8, 1, tzinfo=UTC)
        org = {organisation_id}

        def one(stmt: Any, column: Any) -> Any:
            return db.execute(scoped(stmt, column, org)).one()

        set_work = one(select(func.count()).select_from(Assignment).where(
            Assignment.status != "draft", Assignment.opens_at >= start,
            Assignment.opens_at < end), Assignment.organisation_id)[0]
        pupils, handed_in = one(select(
            func.count(func.distinct(Submission.pupil_id)), func.count()).where(
            Submission.submitted_at >= start, Submission.submitted_at < end),
            Submission.organisation_id)
        released = one(select(func.count()).select_from(Feedback).where(
            Feedback.released_at >= start, Feedback.released_at < end),
            Feedback.organisation_id)[0]
        acted_on = one(select(func.count(func.distinct(NextStepResponse.feedback_id))).where(
            NextStepResponse.created_at >= start, NextStepResponse.created_at < end),
            NextStepResponse.organisation_id)[0]
        groups, finished = one(select(func.count(), func.count(Group.done_at)).select_from(
            Group).where(Group.created_at >= start, Group.created_at < end),
            Group.organisation_id)
        out: dict[str, Any] = {
            "has_evidence": bool(handed_in or groups), "assignments_set": set_work,
            "groups_opened": groups, "groups_finished": finished}
        if pupils < min_pupils:
            return out | {"hidden": "too_few_pupils"}
        return out | {"hidden": None, "pupils": pupils, "handed_in": handed_in,
                      "feedback_released": released, "feedback_acted_on": acted_on,
                      "acted_on_share": round(acted_on / released, 3) if released else None}
