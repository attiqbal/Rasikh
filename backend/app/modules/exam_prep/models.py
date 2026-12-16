"""exam_prep tables (migration r0023). School-owned rows carry `organisation_id`.

An enrolment links a school pupil to a study profile on Examutor's exam engine. The engine keeps
its own attempts and practice scores; nothing here stores a score.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    delete,
    select,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

from app.db import Base, uuid_pk

USERS = "identity_users.id"


class Enrolment(Base):
    __tablename__ = "exam_prep_enrolments"
    __table_args__ = (
        CheckConstraint("(ended_at is null) = (ended_by is null)", name="ended_pair"),
        Index("uq_exam_prep_enrolments_live", "pupil_id", "exam_code", unique=True,
              postgresql_where=text("ended_at is null")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_pupils.id", ondelete="CASCADE"), index=True)
    exam_code: Mapped[str] = mapped_column(String(16))
    # The pupil's study profile on the exam engine (identity_student_profiles).
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True)
    enrolled_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    enrolled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))


# ---- PDPPL: classification and personal data (B0 contracts) ---------------------------------
from app.modules.contracts.privacy import (  # noqa: E402
    Classification,
    classify,
    register_personal_data,
)

classify("exam_prep_enrolments", Classification.C3,
         "A child's enrolment; erased with the pupil. The engine's practice attempts follow "
         "the study profile, which is closed at the same time.")


def erase_for_pupil(db: "Session", pupil_id: uuid.UUID) -> int:
    """Erase a pupil's exam prep: their engine study profiles (exam, practice and plan rows
    cascade, as in Examutor's own deletion; AI tutor logs are erased first) and the
    enrolments. Must run before the pupil's sign-in account is deleted, because the profile
    points at it. The consent records are kept as evidence (ids only)."""
    from app.modules.ai_gateway import tutor
    from app.modules.identity.models import StudentProfile

    rows = list(db.scalars(select(Enrolment).where(Enrolment.pupil_id == pupil_id)))
    for pid in {r.student_profile_id for r in rows}:
        tutor.erase_student(db, pid)
        profile = db.get(StudentProfile, pid)
        if profile is not None:
            db.delete(profile)
    db.flush()
    gone = db.execute(delete(Enrolment).where(Enrolment.pupil_id == pupil_id))
    return int(getattr(gone, "rowcount", 0) or 0) or len(rows)


register_personal_data("exam_prep_enrolments", "pupil_id", erase_fn=erase_for_pupil)
