"""assignments tables (migration r0016). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`. Organisations, classes and pupils are WS3's rows (schools_*).

- Rubric: criteria with levels and points, each criterion optionally tied to a standard.
  Published rubrics are immutable; an edit creates the next version in the same family.
- Assignment: classwork or homework for one class, tagged to one or more standards (design
  rule 1), with an optional rubric. Times are the server's.
- Submission: one per pupil per assignment; text and file references (files live in B0's
  Doha-region store; only their ids are kept here).
- Feedback: the teacher's marking of one submission round: rubric levels (code adds the points),
  a short comment and one to three next steps the pupil must act on (design rule 5).
- NextStepResponse: what the pupil did about each next step.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"

TITLE_MAX = 200
INSTRUCTIONS_MAX = 4000
TEXT_MAX = 20000
COMMENT_MAX = 1000
STEP_MAX = 300
RESPONSE_MAX = 1000
TASK_TAGS = ("pisa_style",)


class Rubric(Base):
    """A marking rubric. `criteria` is a list of
    {code, en, ar, standard_id|None, levels: [{points, en, ar}, ...]} with levels in ascending
    points. Published versions never change (invariant 4 applied to rubrics)."""

    __tablename__ = "assignments_rubrics"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key", name="uq_assignments_rubrics_key"),
        UniqueConstraint("family_id", "version", name="uq_assignments_rubrics_family_version"),
        CheckConstraint("status in ('draft','published')", name="status"),
        CheckConstraint("version >= 1", name="version"),
        CheckConstraint("max_points >= 1", name="max_points"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    family_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    version: Mapped[int] = mapped_column(SmallInteger)
    title: Mapped[str] = mapped_column(String(TITLE_MAX))
    criteria: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    max_points: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10))
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Assignment(Base):
    """Classwork or homework set for one class."""

    __tablename__ = "assignments_assignments"
    __table_args__ = (
        UniqueConstraint("class_id", "client_key", name="uq_assignments_assignments_key"),
        CheckConstraint("kind in ('classwork','homework')", name="kind"),
        CheckConstraint("status in ('draft','published','closed')", name="status"),
        CheckConstraint("due_at > opens_at", name="due_after_open"),
        CheckConstraint("late_until is null or late_until >= due_at", name="late_after_due"),
        CheckConstraint("max_points is null or max_points >= 1", name="max_points"),
        CheckConstraint("estimated_minutes between 1 and 240", name="minutes"),
        CheckConstraint("jsonb_array_length(standard_ids) between 1 and 5", name="tagged"),
        CheckConstraint("not (supervised and kind = 'homework')", name="supervised_in_class"),
        CheckConstraint("required_input is null or required_input in ('text','ink','file')",
                        name="required_input"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    subject: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(TITLE_MAX))
    instructions: Mapped[str] = mapped_column(Text)
    # WS2 standard ids (strings). Also passed to B0's tag_object; kept here so retrieval and the
    # gradebook can read them without another module's tables.
    standard_ids: Mapped[list[str]] = mapped_column(JSONB)
    # Task tags beyond standards (TASK_TAGS), e.g. "pisa_style": an applied, real-world task in
    # the style of PISA items (NDS-1). Never a predicted PISA score.
    task_tags: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    rubric_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(Rubric.id))
    # Without a rubric: marked out of max_points, or not marked at all when null.
    max_points: Mapped[int | None] = mapped_column(Integer)
    # How pupils may answer: any of "text", "ink" (pen strokes on B12's canvas), "file" (a
    # photo of paper work, a document). Empty: marked in class, nothing to hand in.
    response_types: Mapped[list[str]] = mapped_column(JSONB)
    # The teacher may require one of them (e.g. handwriting for letter formation); otherwise
    # the pupil chooses.
    required_input: Mapped[str | None] = mapped_column(String(8))
    estimated_minutes: Mapped[int] = mapped_column(SmallInteger)
    # Assessed in class under the teacher's eye: no AI tutor, counts as supervised evidence.
    supervised: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    opens_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    late_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(10))
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Submission(Base):
    """One pupil's work on one assignment. `round` goes up each time the pupil resubmits after
    feedback."""

    __tablename__ = "assignments_submissions"
    __table_args__ = (
        UniqueConstraint("assignment_id", "pupil_id", name="uq_assignments_submissions_pupil"),
        CheckConstraint("status in ('draft','submitted','returned')", name="status"),
        CheckConstraint("round >= 1", name="round"),
        CheckConstraint(f"text is null or char_length(text) <= {TEXT_MAX}", name="text_length"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    assignment_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(Assignment.id), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    status: Mapped[str] = mapped_column(String(10))
    round: Mapped[int] = mapped_column(SmallInteger, default=1, server_default="1")
    text: Mapped[str | None] = mapped_column(Text)
    file_ids: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    # Ink answers: stroke files (B12's vector format) in B0's store. Their recognised text, once
    # the pupil confirms it, is kept in `text`.
    ink_ids: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    # Machine readings of photographed or handwritten files, for the teacher only:
    # {file_id: {"text": str, "method": str, "at": iso}}. Never used for a mark.
    transcripts: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict,
                                                        server_default="{}")
    late: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Feedback(Base):
    """The teacher's feedback on one round of a submission. Points are added up by code from the
    chosen rubric levels (invariant 1); `released_at` is when the pupil can see it."""

    __tablename__ = "assignments_feedback"
    __table_args__ = (
        UniqueConstraint("submission_id", "round", name="uq_assignments_feedback_round"),
        CheckConstraint("points is null or (points >= 0 and points <= max_points)",
                        name="points_range"),
        CheckConstraint("jsonb_array_length(next_steps) between 1 and 3", name="next_steps"),
        CheckConstraint(f"comment is null or char_length(comment) <= {COMMENT_MAX}",
                        name="comment_length"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    assignment_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(Assignment.id), index=True)
    submission_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(Submission.id), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    round: Mapped[int] = mapped_column(SmallInteger)
    rubric_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(Rubric.id))
    levels: Mapped[dict[str, int]] = mapped_column(JSONB, default=dict, server_default="{}")
    points: Mapped[int | None] = mapped_column(Integer)
    max_points: Mapped[int | None] = mapped_column(Integer)
    comment: Mapped[str | None] = mapped_column(String(COMMENT_MAX))
    # Spoken feedback recorded by the teacher (a file in B0's store).
    voice_file_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    # The teacher's pen marks over the pupil's work (strokes in B0's store).
    ink_file_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    # [{"text": str, "standard_id": str|None}], one to three steps.
    next_steps: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    method_version: Mapped[str] = mapped_column(String(16))
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class NextStepResponse(Base):
    """The pupil's answer to one next step: what they did. One per step."""

    __tablename__ = "assignments_next_step_responses"
    __table_args__ = (
        UniqueConstraint("feedback_id", "step", name="uq_assignments_next_step_responses_step"),
        CheckConstraint("step between 0 and 2", name="step"),
        CheckConstraint(f"char_length(response) <= {RESPONSE_MAX}", name="response_length"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    feedback_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(Feedback.id), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    step: Mapped[int] = mapped_column(SmallInteger)
    response: Mapped[str] = mapped_column(String(RESPONSE_MAX))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


# PDPPL export and erase (B0 privacy hook); after the classes, which privacy.py uses.
from app.modules.assignments import privacy as _privacy  # noqa: E402,F401
