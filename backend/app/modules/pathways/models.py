"""pathways tables (migration r0025).

An Adjustment is a teacher's change to one pupil's route on one standard: pin it as a next step,
skip it for this pupil, confirm it secure from their own judgement, or clear an earlier change.
Rows are append-only; the latest row (by `seq`) per (class, pupil, standard) is the one in
force, so the history of who changed a child's route, when and why, is kept.

The pathway itself is never stored: it is worked out on every read from the continuous
assessment record (B7's evidence events), so it is always live.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, uuid_pk

USERS = "identity_users.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"
STD = "standards_standards.id"

ACTIONS = ("pin", "skip", "confirm", "clear")
REASON_MAX = 300


class Adjustment(Base):
    __tablename__ = "pathways_adjustments"
    __table_args__ = (
        CheckConstraint("action in ('pin','skip','confirm','clear')", name="action"),
        UniqueConstraint("class_id", "client_key", name="uq_pathways_adjustments_class_key"),
        Index("ix_pathways_adjustments_pupil", "class_id", "pupil_id", "standard_id", "at"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS))
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL, ondelete="CASCADE"))
    standard_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(STD))
    action: Mapped[str] = mapped_column(String(8))
    reason: Mapped[str | None] = mapped_column(String(REASON_MAX))
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    client_key: Mapped[str] = mapped_column(String(64))
    # Insertion order: two changes in the same second still apply in the order they were made.
    seq: Mapped[int] = mapped_column(BigInteger, Identity(), unique=True)

# PDPPL export and erase (B0 privacy hook); after the classes, which privacy.py uses.
from app.modules.pathways import privacy as _privacy  # noqa: E402,F401
