"""exemptions tables (migration r0015).

Data classification C3 and retention: highly sensitive (a fact about a named pupil that can
hint at special-nature data). Kept for the school year it covers plus two years, for licensing
and inspection; erased with the pupil through B0's privacy hook (registered below).

There is deliberately no reason column (PDPPL Article 16): the ministry's decision holds the
reason; Rasikh keeps its reference.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

USERS = "identity_users.id"
ORG = "schools_organisations.id"
PUPIL = "schools_pupils.id"
SUBJECTS = ("arabic", "islamic", "qatar_history")
TABLE = "exemptions_subject_exemptions"


class SubjectExemption(Base):
    """A pupil's exemption from one compulsory subject for one school year."""

    __tablename__ = TABLE
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key", name="uq_exemptions_key"),
        CheckConstraint(f"subject in {SUBJECTS}", name="subject"),
        CheckConstraint("status in ('granted','withdrawn')", name="status"),
        CheckConstraint("academic_year ~ '^[0-9]{4}-[0-9]{4}$'", name="academic_year"),
        CheckConstraint("(status = 'withdrawn') = (withdrawn_at is not null)", name="withdrawn"),
        Index("uq_exemptions_active", "pupil_id", "subject", "academic_year", unique=True,
              postgresql_where=text("status = 'granted'")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    subject: Mapped[str] = mapped_column(String(24))
    academic_year: Mapped[str] = mapped_column(String(9))
    ministry_reference: Mapped[str | None] = mapped_column(String(64))
    decided_on: Mapped[date | None] = mapped_column(Date)
    # The ministry's decision letter, if the school uploads it (B0 file store, pupil_id set).
    document_file_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(9), default="granted",
                                        server_default="granted")
    client_key: Mapped[str] = mapped_column(String(64))
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    recorded_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    withdrawn_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# PDPPL export and erase (B0 contracts.privacy): plain rows keyed by the pupil.
register_personal_data(TABLE, "pupil_id")
classify(TABLE, Classification.C3,
         "Kept for the school year it covers plus two years (licensing and inspection), then "
         "deleted; erased with the pupil.")
