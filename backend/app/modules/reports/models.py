"""reports tables (migration r0004). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

- Snapshots are immutable. Taking one again (after an exclusion, say) adds a new version; reports
  read the latest version, and every version stays so a past report can be explained.
- `reports_snapshot_cells` holds aggregates only. It is the only snapshot table that may ever feed
  anything outside the school (WS10, national and regional figures, only `tier_scope = 'national'`).
- `reports_snapshot_pupils` holds each pupil's frozen result per standard. It never leaves the
  school.
- Support plans and their history are sensitive and never leave the school.
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
STD = "standards_standards.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"
SNAP = "reports_snapshots.id"


class Snapshot(Base):
    __tablename__ = "reports_snapshots"
    __table_args__ = (
        UniqueConstraint("organisation_id", "subject", "school_year", "period_seq", "version"),
        UniqueConstraint("organisation_id", "client_key"),
        CheckConstraint("evidence in ('reported','placeholder_preview')", name="evidence"),
        CheckConstraint("ends_on > starts_on", name="ends_after_start"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    client_key: Mapped[str] = mapped_column(String(64))  # idempotency (invariant 6)
    subject: Mapped[str] = mapped_column(String(24))
    school_year: Mapped[int] = mapped_column(SmallInteger)
    period_seq: Mapped[int] = mapped_column(SmallInteger)
    period_name_en: Mapped[str] = mapped_column(String(40))
    period_name_ar: Mapped[str] = mapped_column(String(40))
    starts_on: Mapped[date] = mapped_column(Date)
    ends_on: Mapped[date] = mapped_column(Date)
    version: Mapped[int] = mapped_column(SmallInteger)
    # 'reported': only official, supervised, unflagged results. 'placeholder_preview': also
    # results whose only fault is placeholder data, for demos; never exported or sent onward.
    evidence: Mapped[str] = mapped_column(String(20))
    method_version: Mapped[str] = mapped_column(String(24))
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB)
    settings_fingerprint: Mapped[str] = mapped_column(String(16))
    locally_configured: Mapped[list[str]] = mapped_column(JSONB)
    profile_keys: Mapped[list[str]] = mapped_column(JSONB)
    # School reference data at the time, for grouping (region, curriculum, type, voucher).
    school: Mapped[dict[str, Any]] = mapped_column(JSONB)
    integrity: Mapped[dict[str, Any]] = mapped_column(JSONB)  # school-wide totals
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class SnapshotCell(Base):
    """One aggregate: a group of pupils (school, grade or class; optionally one track) on one
    standard or on all standards pooled (`standard_id` null)."""

    __tablename__ = "reports_snapshot_cells"
    __table_args__ = (
        CheckConstraint("level in ('school','grade','class')", name="level"),
        CheckConstraint("tier_scope in ('reported','national')", name="tier_scope"),
        CheckConstraint("(level = 'class') = (class_id is not null)", name="class_cells"),
        CheckConstraint("pupils_with_result <= sat", name="results_within_sat"),
        Index("ix_reports_snapshot_cells_lookup", "snapshot_id", "level", "tier_scope"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(SNAP, ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    level: Mapped[str] = mapped_column(String(8))
    tier_scope: Mapped[str] = mapped_column(String(10))
    grade: Mapped[int | None] = mapped_column(SmallInteger)
    class_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(CLASS))
    track: Mapped[str | None] = mapped_column(String(12))  # null: all tracks
    standard_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(STD))
    roster: Mapped[int] = mapped_column(Integer)
    sat: Mapped[int] = mapped_column(Integer)
    pupils_with_result: Mapped[int] = mapped_column(Integer)
    answers: Mapped[int] = mapped_column(Integer)
    correct: Mapped[int] = mapped_column(Integer)
    mean_share: Mapped[float | None] = mapped_column(Float)  # mean of pupils' shares
    lower: Mapped[float | None] = mapped_column(Float)
    upper: Mapped[float | None] = mapped_column(Float)
    below_minimum: Mapped[int] = mapped_column(Integer)  # pupils below the minimum
    below_lower: Mapped[float | None] = mapped_column(Float)  # Wilson range of that share
    below_upper: Mapped[float | None] = mapped_column(Float)
    bands: Mapped[dict[str, Any]] = mapped_column(JSONB)  # {profile: {band: pupils}}
    small_group: Mapped[bool] = mapped_column(Boolean)
    integrity: Mapped[dict[str, Any]] = mapped_column(JSONB)
    teacher_ids: Mapped[list[str]] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))


class SnapshotPupil(Base):
    """A pupil's frozen result on one standard in a snapshot. Inside the school only."""

    __tablename__ = "reports_snapshot_pupils"
    __table_args__ = (UniqueConstraint("snapshot_id", "pupil_id", "standard_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(SNAP, ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    grade: Mapped[int] = mapped_column(SmallInteger)
    track: Mapped[str | None] = mapped_column(String(12))
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    sitting_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("learning_loop_sittings.id"))
    tier: Mapped[str] = mapped_column(String(16))
    n: Mapped[int] = mapped_column(SmallInteger)
    correct: Mapped[int] = mapped_column(SmallInteger)
    share: Mapped[float] = mapped_column(Float)
    lower: Mapped[float] = mapped_column(Float)
    upper: Mapped[float] = mapped_column(Float)
    band: Mapped[int] = mapped_column(SmallInteger)
    band_best: Mapped[int] = mapped_column(SmallInteger)
    band_worst: Mapped[int] = mapped_column(SmallInteger)
    below_minimum: Mapped[bool] = mapped_column(Boolean)
    low_n: Mapped[bool] = mapped_column(Boolean)
    profile_key: Mapped[str] = mapped_column(String(32))
    method_version: Mapped[str] = mapped_column(String(24))


class Exclusion(Base):
    """A check sitting the school left out of its period evidence, with the reason and who did
    it. Counted in every snapshot's integrity data, so exclusions are visible, not silent."""

    __tablename__ = "reports_exclusions"
    __table_args__ = (
        CheckConstraint("reason in ('absent_or_ill','accommodation_not_given','technical_problem',"
                        "'new_arrival','other')", name="reason"),
        Index("uq_reports_exclusions_active", "sitting_id", unique=True,
              postgresql_where=text("withdrawn_at is null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    sitting_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("learning_loop_sittings.id"), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL))
    reason: Mapped[str] = mapped_column(String(24))
    excluded_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    excluded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    withdrawn_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PackView(Base):
    """When a teacher first opened their class pack for a snapshot. Leaders see teacher-level
    results only after this (or a week after the snapshot): the teacher sees it first."""

    __tablename__ = "reports_pack_views"
    __table_args__ = (UniqueConstraint("snapshot_id", "teacher_id", "class_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(SNAP, ondelete="CASCADE"))
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS))
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SupportPlan(Base):
    """Tiered support (Finland): level 1 help in class, level 2 an individual plan agreed with the
    parents, level 3 referral to specialist support. Rasikh suggests; the school decides.
    Sensitive: never leaves the school."""

    __tablename__ = "reports_support_plans"
    __table_args__ = (
        CheckConstraint("level between 1 and 3", name="level"),
        CheckConstraint("status in ('open','closed')", name="status"),
        CheckConstraint("closed_reason is null or closed_reason in "
                        "('met','moved_school','escalated','other')", name="closed_reason"),
        CheckConstraint("(status = 'closed') = (closed_at is not null)", name="closed_has_time"),
        Index("uq_reports_support_plans_open", "pupil_id", "subject", unique=True,
              postgresql_where=text("status = 'open'")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS))
    subject: Mapped[str] = mapped_column(String(24))
    level: Mapped[int] = mapped_column(SmallInteger)
    standard_ids: Mapped[list[str]] = mapped_column(JSONB)
    # What the school will do, in its words. Learning actions only: no health or family details.
    actions: Mapped[str] = mapped_column(String(500))
    review_on: Mapped[date] = mapped_column(Date)
    parent_agreed_on: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(8), default="open", server_default="open")
    closed_reason: Mapped[str | None] = mapped_column(String(16))
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SupportEvent(Base):
    """Append-only history of a support plan: who changed what, when, numbered in order."""

    __tablename__ = "reports_support_events"
    __table_args__ = (
        UniqueConstraint("plan_id", "seq"),
        CheckConstraint("kind in ('opened','level_changed','reviewed','parent_agreed','closed')",
                        name="kind"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("reports_support_plans.id", ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    seq: Mapped[int] = mapped_column(SmallInteger)
    kind: Mapped[str] = mapped_column(String(16))
    detail: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SelfReviewNote(Base):
    """The school's own judgement and improvement actions against one rating criterion for a
    school year. Rasikh never writes a judgement: it only lays out the evidence it holds."""

    __tablename__ = "reports_self_review_notes"
    __table_args__ = (UniqueConstraint("organisation_id", "school_year", "criterion"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    school_year: Mapped[int] = mapped_column(SmallInteger)
    criterion: Mapped[str] = mapped_column(String(8))  # e.g. "3.2"
    judgement: Mapped[str] = mapped_column(String(2000), server_default="")
    actions: Mapped[str] = mapped_column(String(2000), server_default="")
    updated_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
