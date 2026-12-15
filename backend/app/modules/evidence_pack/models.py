"""evidence_pack tables (migration r0020). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

- `evidence_checks`: one supervised check a teacher ran with a class (in class or oral).
- `evidence_check_results`: one pupil on one standard of a check. Corrections add a new row and
  stamp the old one `superseded_at`, so the history stays (no silent edits).
- `evidence_packs`: a frozen, versioned school evidence pack: aggregates only, no pupil names,
  with a SHA-256 of its content so a copy sent to an inspector can be checked.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
ORGS = "schools_organisations.id"
PUPIL = "schools_pupils.id"


class Check(Base):
    __tablename__ = "evidence_checks"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key"),
        CheckConstraint("kind in ('in_class','oral')", name="kind"),
        CheckConstraint("mode in ('written','practical','observed','spoken')", name="mode"),
        CheckConstraint("(kind = 'oral') = (mode = 'spoken')", name="oral_is_spoken"),
        CheckConstraint("conditions in ('closed','open_book')", name="conditions"),
        CheckConstraint("not reportable or supervised", name="only_supervised_reportable"),
        CheckConstraint("cardinality(standard_ids) between 1 and 5", name="standards_count"),
        Index("ix_evidence_checks_org_held", "organisation_id", "held_at"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    client_key: Mapped[str] = mapped_column(String(64))  # idempotency (invariant 6)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    teacher_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    subject: Mapped[str] = mapped_column(String(24))
    grade: Mapped[int] = mapped_column(SmallInteger)
    kind: Mapped[str] = mapped_column(String(10))
    mode: Mapped[str] = mapped_column(String(10))
    conditions: Mapped[str] = mapped_column(String(10))
    title: Mapped[str] = mapped_column(String(120))
    standard_ids: Mapped[list[uuid.UUID]] = mapped_column(ARRAY(Uuid))
    # The teacher confirms the pupils worked in their sight. Recorded, never inferred.
    supervised: Mapped[bool] = mapped_column(Boolean)
    # True only when supervised and every standard is official (placeholder guard).
    reportable: Mapped[bool] = mapped_column(Boolean)
    method_version: Mapped[str] = mapped_column(String(32))
    held_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # server time
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    void_reason: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class CheckResult(Base):
    __tablename__ = "evidence_check_results"
    __table_args__ = (
        CheckConstraint("outcome in ('secure','developing','not_yet','absent')",
                        name="outcome"),
        CheckConstraint("explained is null or explained in ('yes','partly','no')",
                        name="explained"),
        CheckConstraint("(outcome = 'absent') = (score is null)", name="absent_has_no_score"),
        CheckConstraint("(work_ref_kind is null) = (work_ref_id is null)", name="work_ref_pair"),
        CheckConstraint("explained is null or work_ref_id is not null", name="explained_needs_work"),
        Index("ix_evidence_check_results_pupil_standard", "pupil_id", "standard_id"),
        Index("uq_evidence_check_results_live", "check_id", "pupil_id", "standard_id",
              unique=True, postgresql_where="superseded_at is null"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    check_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("evidence_checks.id", ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL, ondelete="CASCADE"))
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    outcome: Mapped[str] = mapped_column(String(10))
    score: Mapped[float | None] = mapped_column(Float)
    next_step: Mapped[str | None] = mapped_column(String(280))  # the pupil sees this
    note: Mapped[str | None] = mapped_column(String(280))  # staff only, never leaves the school
    work_ref_kind: Mapped[str | None] = mapped_column(String(32))
    work_ref_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    explained: Mapped[str | None] = mapped_column(String(6))
    recorded_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("evidence_check_results.id"))


class Pack(Base):
    __tablename__ = "evidence_packs"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key"),
        UniqueConstraint("organisation_id", "school_year", "seq"),
        CheckConstraint("status in ('built','withdrawn')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    client_key: Mapped[str] = mapped_column(String(64))
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    school_year: Mapped[int] = mapped_column(SmallInteger)
    seq: Mapped[int] = mapped_column(SmallInteger)  # version within the year: 1, 2, ...
    pack_version: Mapped[str] = mapped_column(String(32))
    map_version: Mapped[str] = mapped_column(String(32))
    settings_fingerprint: Mapped[str] = mapped_column(String(64))
    content: Mapped[dict[str, Any]] = mapped_column(JSONB)
    sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(10), default="built")
    built_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    built_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
