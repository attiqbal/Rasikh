"""national tables (migration r0007). Aggregates only: no table here holds a pupil, a pupil id, a
name, a class or a teacher.

- `national_releases`: one pooling of a period's school aggregates (national-v1), immutable and
  versioned like WS5 snapshots. `data_kind` is 'real' or 'synthetic'; the two never mix, and
  every view of a synthetic release says so.
- `national_cells`: one figure per breakdown (nation, region, curriculum, voucher, school type,
  school), grade, track and standard. A hidden figure keeps only its key and why it is hidden.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk

USERS = "identity_users.id"
STD = "standards_standards.id"
REL = "national_releases.id"


class Release(Base):
    __tablename__ = "national_releases"
    __table_args__ = (
        UniqueConstraint("nation_id", "data_kind", "subject", "school_year", "period_seq",
                         "version"),
        UniqueConstraint("nation_id", "client_key"),
        CheckConstraint("data_kind in ('real','synthetic')", name="data_kind"),
        # A synthetic release names its generator and seed; a real one never has either.
        CheckConstraint("(data_kind = 'synthetic') = (generator is not null)", name="generator"),
        CheckConstraint("(data_kind = 'real') = (created_by is not null)", name="creator"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    nation_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    client_key: Mapped[str] = mapped_column(String(64))  # idempotency (invariant 6)
    data_kind: Mapped[str] = mapped_column(String(10))
    subject: Mapped[str] = mapped_column(String(24))
    school_year: Mapped[int] = mapped_column(SmallInteger)
    period_seq: Mapped[int] = mapped_column(SmallInteger)
    period_name_en: Mapped[str] = mapped_column(String(40))
    period_name_ar: Mapped[str] = mapped_column(String(40))
    version: Mapped[int] = mapped_column(SmallInteger)
    method_version: Mapped[str] = mapped_column(String(24))
    profile_key: Mapped[str | None] = mapped_column(String(40))
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB)
    schools_included: Mapped[int] = mapped_column(Integer)
    schools_left_out: Mapped[dict[str, int]] = mapped_column(JSONB)  # reason -> schools
    # Snapshot ids read (real releases), so any figure can be traced to the school snapshots.
    snapshot_ids: Mapped[list[str]] = mapped_column(JSONB)
    # Display names captured at release time: {"regions": {id: {en, ar}}, "schools": {...}}.
    labels: Mapped[dict[str, Any]] = mapped_column(JSONB)
    generator: Mapped[str | None] = mapped_column(String(32))
    seed: Mapped[int | None] = mapped_column(Integer)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Cell(Base):
    __tablename__ = "national_cells"
    __table_args__ = (
        CheckConstraint(
            "breakdown in ('nation','region','curriculum','voucher','school_type','school')",
            name="breakdown"),
        CheckConstraint("suppressed is null or suppressed in ('pupils','schools','secondary')",
                        name="suppressed"),
        # A hidden figure stores no numbers at all.
        CheckConstraint("suppressed is null or (pupils = 0 and schools = 0 and mean is null "
                        "and reaching is null and participation is null)", name="hidden_empty"),
        UniqueConstraint("release_id", "breakdown", "value", "grade", "track", "standard_key"),
        Index("ix_national_cells_lookup", "release_id", "breakdown", "grade"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    release_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(REL, ondelete="CASCADE"), index=True)
    breakdown: Mapped[str] = mapped_column(String(12))
    value: Mapped[str] = mapped_column(String(40))  # "" for the nation
    grade: Mapped[int] = mapped_column(SmallInteger)  # 0 = all grades
    track: Mapped[str] = mapped_column(String(12))  # "" = all tracks
    standard_key: Mapped[str] = mapped_column(String(36))  # "" = all standards pooled
    standard_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(STD))
    schools: Mapped[int] = mapped_column(Integer)
    roster: Mapped[int] = mapped_column(Integer)
    sat: Mapped[int] = mapped_column(Integer)
    pupils: Mapped[int] = mapped_column(Integer)
    mean: Mapped[float | None] = mapped_column(Float)
    lower: Mapped[float | None] = mapped_column(Float)
    upper: Mapped[float | None] = mapped_column(Float)
    reaching: Mapped[float | None] = mapped_column(Float)
    reaching_lower: Mapped[float | None] = mapped_column(Float)
    reaching_upper: Mapped[float | None] = mapped_column(Float)
    participation: Mapped[float | None] = mapped_column(Float)
    low_participation: Mapped[bool] = mapped_column(Boolean)
    integrity: Mapped[dict[str, int]] = mapped_column(JSONB)
    suppressed: Mapped[str | None] = mapped_column(String(10))
