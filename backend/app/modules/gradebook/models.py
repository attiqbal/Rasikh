"""gradebook tables (migration r0016). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

- Entry: one mark per pupil per assignment (or missing / excused). Every change writes an
  AuditRow; audit rows are never updated.
- Group: a remedial (catch-up) group of pupils below the class's mastery bar on a standard, or
  an enrichment group of pupils well above it (MOE-8). Suggested by code, confirmed by the
  teacher. A group is a teaching plan, never a label shown to pupils or parents.

Marks here are teacher evidence for the school. They are never practice signals and never feed
national figures; only B7's supervised checks and the loop's locked check-ins do that.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"
STD = "standards_standards.id"
ASSIGNMENT = "assignments_assignments.id"
REASON_MAX = 300


class Entry(Base):
    __tablename__ = "gradebook_entries"
    __table_args__ = (
        UniqueConstraint("assignment_id", "pupil_id", name="uq_gradebook_entries_pupil"),
        CheckConstraint("status in ('marked','missing','excused')", name="status"),
        CheckConstraint("source in ('rubric','teacher')", name="source"),
        CheckConstraint("(status = 'marked') = (points is not null)", name="points_when_marked"),
        CheckConstraint("points is null or (points >= 0 and points <= max_points)",
                        name="points_range"),
        CheckConstraint("max_points >= 1", name="max_points"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    assignment_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ASSIGNMENT), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    status: Mapped[str] = mapped_column(String(10))
    points: Mapped[int | None] = mapped_column(Integer)
    max_points: Mapped[int] = mapped_column(Integer)
    # Points per standard, {standard_id: [points, max]}, from rubric criteria tied to standards.
    by_standard: Mapped[dict[str, list[int]]] = mapped_column(
        JSONB, default=dict, server_default="{}")
    source: Mapped[str] = mapped_column(String(8))
    method_version: Mapped[str] = mapped_column(String(16))
    updated_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AuditRow(Base):
    """History of every gradebook change: who, when, before, after and why. Never updated (a
    database trigger refuses it); deleted only by the privacy erase job."""

    __tablename__ = "gradebook_audit"
    __table_args__ = (
        CheckConstraint("action in ('create','change')", name="action"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    entry_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(Entry.id), index=True)
    action: Mapped[str] = mapped_column(String(8))
    before: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    after: Mapped[dict[str, Any]] = mapped_column(JSONB)
    reason: Mapped[str | None] = mapped_column(String(REASON_MAX))
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    # clock_timestamp(), not now(): several changes in one transaction keep their order.
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True),
                                         server_default=func.clock_timestamp())


class Group(Base):
    __tablename__ = "gradebook_groups"
    __table_args__ = (
        UniqueConstraint("class_id", "client_key", name="uq_gradebook_groups_key"),
        CheckConstraint("kind in ('catch_up','enrichment')", name="kind"),
        CheckConstraint("status in ('open','done')", name="status"),
        CheckConstraint("bar_percent between 50 and 100", name="bar"),
        CheckConstraint("jsonb_array_length(pupil_ids) >= 1", name="members"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    bar_percent: Mapped[int] = mapped_column(SmallInteger)
    pupil_ids: Mapped[list[str]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(6))
    method_version: Mapped[str] = mapped_column(String(16))
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# PDPPL export and erase (B0 privacy hook); after the classes, which privacy.py uses.
from app.modules.gradebook import privacy as _privacy  # noqa: E402,F401
