"""early_warning tables (migration r0022). School-owned; read through `tenancy.query.scoped()`.

A flag stores its reasons (counts and bands) and the rules version, never a score or rank.
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

USERS = "identity_users.id"
PUPILS = "schools_pupils.id"
ORGS = "schools_organisations.id"


class Flag(Base):
    __tablename__ = "early_warning_flags"
    __table_args__ = (
        UniqueConstraint("class_id", "pupil_id", "week_start",
                         name="uq_early_warning_flags_class_pupil_week"),
        CheckConstraint("status in ('open','followed_up')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPILS), index=True)
    week_start: Mapped[date] = mapped_column(Date)
    rules_version: Mapped[str] = mapped_column(String(12))
    reasons: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(12))
    raised_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class FollowUp(Base):
    """What a member of staff did about a flag: the human step every flag needs."""

    __tablename__ = "early_warning_followups"
    __table_args__ = (
        UniqueConstraint("flag_id", "client_key", name="uq_early_warning_followups_client_key"),
        CheckConstraint("action in ('talked_with_pupil','contacted_family','adjusted_teaching',"
                        "'referred_welfare','no_action_needed')", name="action"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    flag_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("early_warning_flags.id"),
                                               index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPILS), index=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    action: Mapped[str] = mapped_column(String(24))
    note: Mapped[str | None] = mapped_column(String(300))
    client_key: Mapped[str] = mapped_column(String(64))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


register_personal_data("early_warning_flags", "pupil_id")
register_personal_data("early_warning_followups", "pupil_id")
classify("early_warning_flags", Classification.C3,
         "until the pupil leaves the class or is erased")
classify("early_warning_followups", Classification.C3,
         "until the pupil leaves the class or is erased")
