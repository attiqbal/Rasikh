"""learner_intelligence tables (migration r0006). School-owned rows carry `organisation_id` and are
read through `tenancy.query.scoped()`.

Nothing here is reported evidence: the mastery snapshots are study aids built partly from
practice, so they have no `reportable` column, and reports read WS4's check attainment only.
Organisations, classes and pupils are WS3's rows (schools_*).
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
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
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"


class MasterySnapshot(Base):
    """A pupil's study-aid estimate on one standard, as used for one week's focus draw."""

    __tablename__ = "learner_intelligence_mastery"
    __table_args__ = (UniqueConstraint("pupil_id", "standard_id", "week_start", "method_version",
                                       name="uq_learner_intelligence_mastery_pupil_week"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    subject: Mapped[str] = mapped_column(String(24))  # the standard's subject (r0008)
    week_start: Mapped[date] = mapped_column(Date)
    n: Mapped[int] = mapped_column(SmallInteger)
    correct: Mapped[int] = mapped_column(SmallInteger)
    share: Mapped[float | None] = mapped_column(Float)
    band: Mapped[int | None] = mapped_column(SmallInteger)
    early: Mapped[bool] = mapped_column(Boolean)
    secure: Mapped[bool] = mapped_column(Boolean)
    review_due: Mapped[bool] = mapped_column(Boolean)
    method_version: Mapped[str] = mapped_column(String(24))
    profile_key: Mapped[str] = mapped_column(String(32))
    computed_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class FocusDraw(Base):
    """The log of one week's focus draw for one pupil: every candidate with its scores, the seed,
    the picks, and what happened (applied, waiting for the teacher, or kept the teacher's)."""

    __tablename__ = "learner_intelligence_focus_draws"
    __table_args__ = (
        UniqueConstraint("pupil_id", "class_id", "subject", "week_start", "method_version",
                         name="uq_learner_intelligence_focus_draws_pupil_week"),
        CheckConstraint("status in ('applied','awaiting_teacher','approved','declined',"
                        "'teacher_kept')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    subject: Mapped[str] = mapped_column(String(24))  # one draw per subject a week (r0008)
    week_start: Mapped[date] = mapped_column(Date)
    method_version: Mapped[str] = mapped_column(String(24))
    mastery_version: Mapped[str] = mapped_column(String(24))
    signals_version: Mapped[str] = mapped_column(String(16))
    profile_key: Mapped[str] = mapped_column(String(32))
    seed: Mapped[int] = mapped_column(BigInteger)
    candidates: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    picks: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(16))
    settings_fingerprint: Mapped[str] = mapped_column(String(16))
    notify_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # outside quiet hours
    decided_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Suggestion(Base):
    """A class-level or small-group suggestion for one week. The teacher decides."""

    __tablename__ = "learner_intelligence_suggestions"
    __table_args__ = (
        UniqueConstraint("class_id", "week_start", "kind", "standard_id", "seq",
                         name="uq_learner_intelligence_suggestions_class_week"),
        CheckConstraint("kind in ('class','small_group')", name="kind"),
        CheckConstraint("status in ('suggested','approved','edited','dismissed')",
                        name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    subject: Mapped[str] = mapped_column(String(24))  # r0008
    week_start: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(12))
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    seq: Mapped[int] = mapped_column(SmallInteger)
    pupils: Mapped[list[str]] = mapped_column(JSONB)
    outline: Mapped[str] = mapped_column(String(48))
    status: Mapped[str] = mapped_column(String(10), default="suggested",
                                        server_default="suggested")
    method_version: Mapped[str] = mapped_column(String(16))
    decided_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
