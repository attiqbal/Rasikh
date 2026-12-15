"""retrieval tables (migration r0016).

A RetrievalSet is a short, low-stakes recall quiz for one class and subject in one school week,
built by code (retrieval-v1) from what the class was taught one, two, four and eight weeks
before. The teacher sees it as "proposed" and publishes or skips it; publishing hands the
standards to the learning loop as practice. Practice is never reported evidence and never marked
in the gradebook.
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"


class RetrievalSet(Base):
    __tablename__ = "retrieval_sets"
    __table_args__ = (
        UniqueConstraint("class_id", "subject", "week_start",
                         name="uq_retrieval_sets_class_subject_week"),
        CheckConstraint("status in ('proposed','published','skipped')", name="status"),
        CheckConstraint("jsonb_array_length(standard_ids) between 1 and 5", name="size"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    subject: Mapped[str] = mapped_column(String(32))
    week_start: Mapped[date] = mapped_column(Date)
    standard_ids: Mapped[list[str]] = mapped_column(JSONB)
    # {standard_id: {"weeks_ago": int, "source": "assignment"|"lesson", "weak_share": float}}
    reasons: Mapped[dict[str, Any]] = mapped_column(JSONB)
    method_version: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(10))
    loop_assignment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("learning_loop_assignments.id"))
    decided_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


# NCSA classification (B0 privacy hook); after the class.
from app.modules.retrieval import privacy as _privacy  # noqa: E402,F401
