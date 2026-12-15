"""Anonymous family and pupil surveys (migration r0018, B5), the evidence for school rating
criteria 4.2 (responding to pupils' views) and 4.4 (responding to parents' views).

Anonymous by construction: answers are stored only as counts per item and value
(`comms_survey_tallies`), never as rows that a person could be linked back to. Who has answered
(`comms_survey_completions`) is kept apart, only to stop a second answer, and holds no answer.
There is no free text anywhere. Pupils at or below grade 7 (treated as under 13) answer only with
a parent's survey consent (`comms_survey_consents`, append-only).
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    delete,
    select,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

USERS = "identity_users.id"
ORG = "schools_organisations.id"
PUPIL = "schools_pupils.id"


class Survey(Base):
    __tablename__ = "comms_surveys"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key", name="uq_comms_surveys_key"),
        CheckConstraint("audience in ('pupils','parents')", name="audience"),
        CheckConstraint("closes_at > opens_at", name="window"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    audience: Mapped[str] = mapped_column(String(8))
    criterion: Mapped[str] = mapped_column(String(8))  # "4.2" pupils, "4.4" parents
    item_set: Mapped[str] = mapped_column(String(32))  # versioned question set (invariant 3)
    opens_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closes_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    client_key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Completion(Base):
    """That a person answered a survey, and nothing about what they answered."""

    __tablename__ = "comms_survey_completions"
    __table_args__ = (UniqueConstraint("survey_id", "respondent_id",
                                       name="uq_comms_survey_completions"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    survey_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("comms_surveys.id", ondelete="CASCADE"), index=True)
    respondent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(USERS, ondelete="CASCADE"), index=True)


class Tally(Base):
    """How many respondents gave `value` (1-4) to `item`. Counts only."""

    __tablename__ = "comms_survey_tallies"
    __table_args__ = (
        UniqueConstraint("survey_id", "item", "value", name="uq_comms_survey_tallies"),
        CheckConstraint("value between 1 and 4", name="value"),
        CheckConstraint("count >= 0", name="count"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    survey_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("comms_surveys.id", ondelete="CASCADE"), index=True)
    item: Mapped[str] = mapped_column(String(16))
    value: Mapped[int] = mapped_column(SmallInteger)
    count: Mapped[int] = mapped_column(Integer, default=0)


class SurveyConsent(Base):
    """A parent's yes or no to their child (grade 7 or below) answering school surveys.
    Append-only; the latest row counts."""

    __tablename__ = "comms_survey_consents"
    __table_args__ = (CheckConstraint("action in ('give','withdraw')", name="action"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(PUPIL, ondelete="CASCADE"), index=True)
    parent_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    action: Mapped[str] = mapped_column(String(8))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


def _erase_completions(db: "Session", user_id: uuid.UUID) -> int:
    # Only the "has answered" marker goes; the anonymous counts stay (they hold nothing personal).
    ids = list(db.scalars(select(Completion.id).where(Completion.respondent_id == user_id)))
    if ids:
        db.execute(delete(Completion).where(Completion.id.in_(ids)))
    return len(ids)


register_personal_data("comms_survey_completions", "respondent_id",
                       erase_fn=_erase_completions, keyed_by="user")
register_personal_data("comms_survey_consents", "pupil_id")

classify("comms_surveys", Classification.C1, "school: kept while the school's account is open")
classify("comms_survey_tallies", Classification.C1,
         "school: anonymous counts, kept 5 years for inspection evidence")
classify("comms_survey_completions", Classification.C3,
         "user: erased with the account, and 1 year after the survey closes")
classify("comms_survey_consents", Classification.C3, "pupil: erased with the pupil")
