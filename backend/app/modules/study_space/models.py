"""Study space tables (migration r0024). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

No column holds a mark, score, band or rank. Flashcard reviews are a pupil's own study record:
practice signals, never evidence (they leave neither the pupil's view nor, as counts of three
or more pupils, the class's teachers). Pupils' words are kept masked and only until
`expires_at` (`ai.pupil_log_days`). Class, lesson and resource ids are plain UUIDs, as in B9.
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
    Integer,
    SmallInteger,
    String,
    Text,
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


class Notebook(Base):
    """A teacher's notebook for one class: sources, chat and study tools. Pupils of the class
    see it only while `shared` is on."""

    __tablename__ = "study_notebooks"
    __table_args__ = (
        UniqueConstraint("owner_id", "client_key", name="uq_study_notebooks_client_key"),
        CheckConstraint("pupil_mode in ('guide','explain')", name="pupil_mode"),
        CheckConstraint("language in ('ar','en')", name="language"),
        CheckConstraint("char_length(title) between 1 and 200", name="title_length"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    owner_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(200))
    language: Mapped[str] = mapped_column(String(2))
    pupil_mode: Mapped[str] = mapped_column(String(8), default="guide", server_default="guide")
    shared: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    shared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Source(Base):
    """One source in a notebook: a snapshot of a released lesson, a text resource, standards
    wording or the teacher's own note, split into passages (`ai_gateway.notebook`). A snapshot,
    so citations keep pointing at the words that were cited."""

    __tablename__ = "study_sources"
    __table_args__ = (
        UniqueConstraint("notebook_id", "client_key", name="uq_study_sources_client_key"),
        CheckConstraint("kind in ('lesson','resource','standard','note','pdf')", name="kind"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    notebook_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("study_notebooks.id"),
                                                   index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(8))
    ref_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    ref_version: Mapped[int | None] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    language: Mapped[str] = mapped_column(String(4))
    passages: Mapped[list[dict[str, str]]] = mapped_column(JSONB)
    standard_ids: Mapped[list[str]] = mapped_column(JSONB)
    chars: Mapped[int] = mapped_column(Integer)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    added_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Turn(Base):
    """One question in a notebook's chat and what was shown. Asked by a pupil (pupil_id set) or
    by class staff (pupil_id null)."""

    __tablename__ = "study_turns"
    __table_args__ = (
        UniqueConstraint("asked_by", "client_key", name="uq_study_turns_client_key"),
        CheckConstraint("outcome in ('served','not_covered','fell_back','refused','capped',"
                        "'safety','rejected')", name="outcome"),
        CheckConstraint("mode in ('guide','explain')", name="mode"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    notebook_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("study_notebooks.id"),
                                                   index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    pupil_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(PUPILS), index=True)
    asked_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    language: Mapped[str] = mapped_column(String(2))
    mode: Mapped[str] = mapped_column(String(8))
    question: Mapped[str | None] = mapped_column(Text)  # masked
    outcome: Mapped[str] = mapped_column(String(12))
    reason: Mapped[str | None] = mapped_column(String(48))
    points: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)  # with checked citations
    follow_up: Mapped[str | None] = mapped_column(Text)
    closest: Mapped[list[dict[str, str]]] = mapped_column(JSONB)
    prompt_version: Mapped[str] = mapped_column(String(24))
    screen_version: Mapped[str | None] = mapped_column(String(16))
    model: Mapped[str] = mapped_column(String(48))
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Output(Base):
    """A study tool the teacher asked for (study guide, flashcards, practice questions, mind map,
    listen script). A draft until the teacher shares it; pupils see only shared ones. Keeps the
    AI's version so we can measure how much the teacher changed (design rule 6)."""

    __tablename__ = "study_outputs"
    __table_args__ = (
        UniqueConstraint("requested_by", "client_key", name="uq_study_outputs_client_key"),
        CheckConstraint("kind in ('study_guide','flashcards','practice_questions','mind_map',"
                        "'listen')", name="kind"),
        CheckConstraint("status in ('draft','shared','withdrawn','failed')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    notebook_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("study_notebooks.id"),
                                                   index=True)
    client_key: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(20))
    language: Mapped[str] = mapped_column(String(2))
    status: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str | None] = mapped_column(String(48))
    focus: Mapped[str | None] = mapped_column(Text)  # teacher's note, masked
    content: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    ai_content: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    source_ids: Mapped[list[str]] = mapped_column(JSONB)
    dropped: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    edit_share: Mapped[float | None] = mapped_column(Float)
    prompt_version: Mapped[str] = mapped_column(String(24))
    model: Mapped[str] = mapped_column(String(48))
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    requested_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    shared_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    shared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CardReview(Base):
    """Where one pupil is with one flashcard (Leitner boxes 1 to 5, `review.py`). The pupil's
    own study record: never a mark, never evidence."""

    __tablename__ = "study_card_reviews"
    __table_args__ = (
        UniqueConstraint("output_id", "card_id", "pupil_id", name="uq_study_card_reviews_card"),
        CheckConstraint("box between 1 and 5", name="box"),
        CheckConstraint("last_result in ('knew','again')", name="last_result"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORGS), index=True)
    output_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("study_outputs.id"),
                                                 index=True)
    card_id: Mapped[str] = mapped_column(String(8))
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPILS), index=True)
    box: Mapped[int] = mapped_column(SmallInteger)
    due_on: Mapped[date] = mapped_column(Date)
    reviews: Mapped[int] = mapped_column(Integer)
    lapses: Mapped[int] = mapped_column(Integer)
    last_result: Mapped[str] = mapped_column(String(5))
    last_key: Mapped[str] = mapped_column(String(64))
    last_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# PDPPL export and erase (contracts.privacy).
register_personal_data("study_turns", "pupil_id")
register_personal_data("study_card_reviews", "pupil_id")

# NCSA data classification (contracts.privacy.classify), with the retention rule.
C1, C3 = Classification.C1, Classification.C3
classify("study_notebooks", C1, "kept while the class exists; teacher's material, no pupil data")
classify("study_sources", C1, "kept with the notebook; teaching material, no pupil data")
classify("study_outputs", C1, "kept with the notebook; teaching material, no pupil data")
classify("study_turns", C3, "ai.pupil_log_days (180 by default), then deleted")
classify("study_card_reviews", C3, "until the pupil is erased or the output is withdrawn")
