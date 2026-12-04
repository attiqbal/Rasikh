""""Ask examiner": procedural help during a mock, like raising a hand on test day.

The examiner answers questions about the test (timing, tools, the break, connection trouble,
feeling unwell), never about the questions in it. Written answers live in the web app; anything
they do not cover is stored here for a person on the support team. Nothing here is sent to an
AI and nothing here changes the clock (invariants 1 and 5): extra minutes, if a problem on our
side cost a student time, are a separate decision by staff. Until staff have a tool for that,
the app tells students plainly that messages are read after the test.
"""

import re
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import func, select

from app.modules.assessment.exam import LIVE, Conflict, ExamService
from app.modules.assessment.models import ExamHelpRequest
from app.modules.identity.models import User

TOPICS = ("timing", "calculator", "tools", "break", "connection", "device", "unwell", "other")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<!\d)(?:\+?\d[\s().-]?){7,15}(?!\d)")
_TAGS = re.compile(r"<[^>]*>")
MAX_PER_ATTEMPT = 20  # a stuck student can ask again; this only stops runaway loops


def clean_message(text: str) -> tuple[str, bool]:
    """The message without e-mail addresses, phone numbers or markup (invariant 8), and whether
    anything was removed. The student is told, so nobody wonders why a detail went missing."""
    cleaned = _PHONE.sub("[number]", _EMAIL.sub("[email]", _TAGS.sub("", text))).strip()
    return cleaned, cleaned != text.strip()


@dataclass
class ExamHelpService:
    exam: ExamService

    def ask(self, user: User, attempt_id: UUID, topic: str, message: str) -> dict[str, Any]:
        attempt = self.exam.owned_attempt(user, attempt_id)  # NotFound if not theirs
        self.exam.settle(attempt)
        if attempt.status not in LIVE:
            raise Conflict("This exam has ended, so the examiner is no longer on hand.")
        db = self.exam.db
        count = db.scalar(select(func.count()).select_from(ExamHelpRequest).where(
            ExamHelpRequest.exam_attempt_id == attempt.id)) or 0
        if count >= MAX_PER_ATTEMPT:
            raise Conflict("You have sent the most messages allowed for one exam.")
        module = self.exam._open(attempt) if attempt.status == "in_progress" else None
        left = None
        if module is not None:
            left = max(0, int((module.deadline_at - self.exam.now()).total_seconds()))
        text, redacted = clean_message(message)
        if not text:
            raise Conflict("Write a short message about the problem, without contact details.")
        request = ExamHelpRequest(
            exam_attempt_id=attempt.id, topic=topic, message=text,
            section=module.section if module else None,
            module_no=module.module_no if module else None, seconds_left=left)
        db.add(request)
        db.flush()
        return {**self._view(request), "redacted": redacted}

    def list(self, user: User, attempt_id: UUID) -> list[dict[str, Any]]:
        attempt = self.exam.owned_attempt(user, attempt_id)
        rows = self.exam.db.scalars(select(ExamHelpRequest).where(
            ExamHelpRequest.exam_attempt_id == attempt.id).order_by(ExamHelpRequest.created_at))
        return [self._view(r) for r in rows]

    @staticmethod
    def _view(r: ExamHelpRequest) -> dict[str, Any]:
        return {"id": str(r.id), "topic": r.topic, "message": r.message, "status": r.status,
                "section": r.section, "module_no": r.module_no, "seconds_left": r.seconds_left,
                "created_at": r.created_at.isoformat() if r.created_at else None}
