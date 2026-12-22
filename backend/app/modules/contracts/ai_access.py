"""contracts.ai_access: the one gate in front of every AI feature (D4: teachers can allow or
restrict AI for their class).

B9 implements it (app/modules/copilot/access.py) and binds it to `ACCESS`. The decision combines,
in this order, and stops at the first refusal:
  1. the authority's permission for pupil AI use (nation/region setting),
  2. the school's setting (`pupils.ai_help_enabled`, existing),
  3. the teacher's allow/restrict for the class and feature (D4),
  4. under-13 rules (the class grade stands in for age; pupils have no birth date) and the
     parent's AI consent where one is needed.
Teacher-only features (`COPILOT`) are asked with `pupil_id=None` and skip pupil rules 3-4 that
concern pupils, but still need steps 1-2 where the authority or school switched AI off.

Until B9 binds, every call is refused with reason `not_available`: no AI reaches a pupil by
default. Callers show `reason` to explain a refusal (screens have wording for each code).
"""

import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

from app.modules.contracts._binding import Slot

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


class AiFeature(StrEnum):
    COPILOT = "copilot"  # teacher drafts (lesson, quiz, feedback wording); teacher-facing
    TASK_TUTOR = "task_tutor"  # hints inside a set task, logged
    ASK_LESSON = "ask_lesson"  # lesson-grounded answers with citations
    FEEDBACK_DRAFTS = "feedback_drafts"  # teacher-approved AI feedback on writing (WS13)
    HANDWRITING_READ = "handwriting_read"  # OCR of a pupil's photographed work for the teacher (B3)
    AI_SUBJECT_GENAI = "ai_subject_genai"  # pupils use GenAI inside AI-subject lessons (B11)
    STUDY_SPACE = "study_space"  # pupils ask a teacher's shared notebook, with checked citations
    ORAL_TRANSCRIBE = "oral_transcribe"  # a draft transcript of a pupil's oral check (B7)


# Features that send a pupil's words or work to a model, whoever sees the result.
PUPIL_FACING = frozenset({AiFeature.TASK_TUTOR, AiFeature.ASK_LESSON,
                          AiFeature.FEEDBACK_DRAFTS, AiFeature.HANDWRITING_READ,
                          AiFeature.AI_SUBJECT_GENAI, AiFeature.STUDY_SPACE,
                          AiFeature.ORAL_TRANSCRIBE})


class AiRefusal(StrEnum):
    NOT_AVAILABLE = "not_available"  # no implementation bound, or the feature is not built
    NOT_PERMITTED = "not_permitted"  # the authority has not permitted pupil AI use
    SCHOOL_OFF = "school_off"  # the school's setting is off
    CLASS_RESTRICTED = "class_restricted"  # the teacher restricted it for this class
    UNDER_MIN_GRADE = "under_min_grade"  # below the grade allowed for this feature
    NO_PARENT_CONSENT = "no_parent_consent"
    NOT_IN_CLASS = "not_in_class"  # the pupil is not on this class's roster


@dataclass(frozen=True)
class AiDecision:
    allowed: bool
    reason: AiRefusal | None = None  # None when allowed

    def __bool__(self) -> bool:
        return self.allowed


class AiAccess(Protocol):
    def ai_allowed(self, db: "Session", class_id: uuid.UUID | None, pupil_id: uuid.UUID | None,
                   feature: AiFeature) -> AiDecision: ...


class _NotYetBound:
    def ai_allowed(self, db: "Session", class_id: uuid.UUID | None, pupil_id: uuid.UUID | None,
                   feature: AiFeature) -> AiDecision:
        return AiDecision(False, AiRefusal.NOT_AVAILABLE)


ACCESS: Slot[AiAccess] = Slot("ai_access")
ACCESS.bind(_NotYetBound())


def ai_allowed(db: "Session", class_id: uuid.UUID | None, pupil_id: uuid.UUID | None,
               feature: AiFeature | str) -> AiDecision:
    """Ask before any AI call. `class_id` None only for a teacher-facing feature outside a class."""
    return ACCESS.get().ai_allowed(db, class_id, pupil_id, AiFeature(feature))
