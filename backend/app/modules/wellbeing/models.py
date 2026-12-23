"""wellbeing tables (migration r0033). School-owned; read through `tenancy.query.scoped()`.

Data classification C3 (special-nature data about a child). Answers are deleted after the number
of weeks the school keeps them, at once when a parent withdraws, and with the pupil. A parent's
choices are append-only and are the evidence that consent was given.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

USERS = "identity_users.id"
ORG = "schools_organisations.id"
PUPIL = "schools_pupils.id"
CHECKINS, CONSENTS = "wellbeing_checkins", "wellbeing_consents"


class CheckIn(Base):
    """One pupil's answers in one school week."""

    __tablename__ = CHECKINS
    __table_args__ = (
        UniqueConstraint("pupil_id", "client_key", name="uq_wellbeing_checkins_key"),
        UniqueConstraint("pupil_id", "week", name="uq_wellbeing_checkins_week"),
        CheckConstraint("belonging between 1 and 3", name="belonging"),
        CheckConstraint("worry between 1 and 3", name="worry"),
        CheckConstraint("sleep between 1 and 3", name="sleep"),
        CheckConstraint("wants_talk or belonging is not null or worry is not null "
                        "or sleep is not null", name="says_something"),
        CheckConstraint("(followed_up_at is null) = (followed_up_by is null)",
                        name="followed_up"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    week: Mapped[date] = mapped_column(Date)
    belonging: Mapped[int | None] = mapped_column(SmallInteger)
    worry: Mapped[int | None] = mapped_column(SmallInteger)
    sleep: Mapped[int | None] = mapped_column(SmallInteger)
    wants_talk: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    method_version: Mapped[str] = mapped_column(String(16))
    client_key: Mapped[str] = mapped_column(String(64))
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    # An adult has looked in on the pupil. What was said is never written here.
    followed_up_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    followed_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Consent(Base):
    """Append-only: a parent says yes or no to the check-in for their child."""

    __tablename__ = CONSENTS

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    parent_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    granted: Mapped[bool] = mapped_column(Boolean)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


classify(CHECKINS, Classification.C3,
         "wellbeing.checkin_keep_weeks (26 by default), at once when a parent withdraws, and "
         "erased with the pupil")
classify(CONSENTS, Classification.C3, "while the pupil is at the school; erased with the pupil")
register_personal_data(CHECKINS, "pupil_id")
register_personal_data(CONSENTS, "pupil_id")
