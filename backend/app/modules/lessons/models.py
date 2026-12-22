"""lessons tables (migration r0015). School-owned rows carry `organisation_id` and are read through
`tenancy.query.scoped()`.

A version is a draft until it is published; a published version is never changed (invariant 4
in spirit: an edit makes a new version). Qatar standard tags live in B0's shared tag table
(contracts.standards_tags, kind "b2.lesson_version"); QNCF competency and AI-literacy tags are in
`cross_tags`.

Data classification (B0 `classify`, NCSA labels) and retention are registered at the end of this
file.
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify
from app.modules.library.authorship import register_authorship

USERS = "identity_users.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"
TITLE_MAX = 200
TEMPLATES = ("rosenshine-v1", "free-v1")


class Lesson(Base):
    """A lesson and its version history. `published_version` is the newest published one."""

    __tablename__ = "lessons_lessons"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key", name="uq_lessons_lessons_key"),
        CheckConstraint("grade between 0 and 12", name="grade"),
        CheckConstraint("subject ~ '^[a-z_]{2,24}$'", name="subject"),
        CheckConstraint("published_version is null or published_version <= latest_version",
                        name="published"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    subject: Mapped[str] = mapped_column(String(24))
    grade: Mapped[int] = mapped_column(SmallInteger)
    # The author. Null after their personal data is erased; the school keeps the lesson.
    owner_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    # The published version this lesson was copied from (plain id: no cycle of foreign keys).
    copied_from_version_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    latest_version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    published_version: Mapped[int | None] = mapped_column(Integer)
    client_key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LessonVersion(Base):
    """One version of a lesson. Sections follow the template stored on the version:
    [{code, minutes?, teacher_notes?: {ar?, en?}, pupil_text?: {ar?, en?},
      checks?: [{ar?, en?}], resource_ids?: [uuid]}]."""

    __tablename__ = "lessons_versions"
    __table_args__ = (
        UniqueConstraint("lesson_id", "number", name="uq_lessons_versions_number"),
        CheckConstraint("status in ('draft','published')", name="status"),
        CheckConstraint(f"template in {TEMPLATES}", name="template"),
        CheckConstraint("language in ('ar','en','both')", name="language"),
        CheckConstraint("char_length(title) between 1 and 200", name="title_length"),
        CheckConstraint("duration_minutes is null or duration_minutes between 5 and 240",
                        name="duration"),
        CheckConstraint("(status = 'published') = (published_at is not null)", name="published"),
        CheckConstraint("drafted_by is null or drafted_by in ('starter','ai','copy')",
                        name="drafted_by"),
        Index("uq_lessons_versions_one_draft", "lesson_id", unique=True,
              postgresql_where=text("status = 'draft'")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    lesson_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("lessons_lessons.id"),
                                                 index=True)
    number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(9), default="draft", server_default="draft")
    template: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(TITLE_MAX))
    language: Mapped[str] = mapped_column(String(4))
    duration_minutes: Mapped[int | None] = mapped_column(SmallInteger)
    sections: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    cross_tags: Mapped[list[str]] = mapped_column(ARRAY(String(32)), default=list,
                                                  server_default="{}")
    # How the first draft began: Rasikh's starter (template and official outcomes), an AI draft
    # from B9's copilot that the teacher then edited and approved, or a copy. Shown on screen.
    drafted_by: Mapped[str | None] = mapped_column(String(8))
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    published_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class VersionResource(Base):
    """A library resource attached to a lesson version. `pinned_version` is set when the
    lesson is published, so pupils see what the teacher published, not a later edit."""

    __tablename__ = "lessons_version_resources"

    version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("lessons_versions.id", ondelete="CASCADE"), primary_key=True)
    resource_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("library_resources.id"), primary_key=True, index=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    section_code: Mapped[str] = mapped_column(String(32))
    position: Mapped[int] = mapped_column(SmallInteger)
    pinned_version: Mapped[int | None] = mapped_column(Integer)


class ClassPlan(Base):
    """A lesson version planned for a class on a day. `slot_ref` names B1's timetable slot once
    B1 lands (a plain id until then)."""

    __tablename__ = "lessons_class_plans"
    __table_args__ = (
        UniqueConstraint("class_id", "client_key", name="uq_lessons_class_plans_key"),
        CheckConstraint("status in ('planned','taught','skipped')", name="status"),
        CheckConstraint("(status = 'taught') = (taught_at is not null)", name="taught"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    lesson_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("lessons_lessons.id"),
                                                 index=True)
    version_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("lessons_versions.id"))
    planned_for: Mapped[date] = mapped_column(Date, index=True)
    slot_ref: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(8), default="planned", server_default="planned")
    released_to_pupils: Mapped[bool] = mapped_column(Boolean, default=True,
                                                     server_default="true")
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    taught_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Live presenting (r0027): the section the teacher is showing now (None when not
    # presenting) and a counter that goes up on every change, so pupils' screens ask only for
    # what is new.
    live_section: Mapped[str | None] = mapped_column(String(32))
    live_seq: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


INK_KINDS = ("worksheet", "letter")


class PupilInk(Base):
    """A pupil's handwriting saved on the server (r0027): their ink on a lesson section's
    worksheet, or their latest try at forming a letter (KG-3). The strokes are a B12 ink
    document in the Doha file store (`file_id`); this row says whose and where. Practice and
    classwork only: never marked, never reported evidence."""

    __tablename__ = "lessons_pupil_ink"
    __table_args__ = (
        CheckConstraint("kind in ('worksheet','letter')", name="kind"),
        CheckConstraint("(kind = 'worksheet') = (plan_id is not null)", name="plan"),
        Index("uq_lessons_pupil_ink_worksheet", "pupil_id", "plan_id", "ref", unique=True,
              postgresql_where=text("kind = 'worksheet'")),
        Index("uq_lessons_pupil_ink_letter", "pupil_id", "class_id", "ref", unique=True,
              postgresql_where=text("kind = 'letter'")),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    kind: Mapped[str] = mapped_column(String(9))
    plan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("lessons_class_plans.id"),
                                                      index=True)
    # The lesson section's code for a worksheet; the letter's code for a letter.
    ref: Mapped[str] = mapped_column(String(32))
    file_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    strokes: Mapped[int] = mapped_column(Integer)
    tries: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LiveInk(Base):
    """The teacher's pen marks on one section of a lesson while presenting it to the class
    (r0027). Inline B12 ink JSON, capped in size; staff work, no pupil data."""

    __tablename__ = "lessons_live_ink"
    __table_args__ = (UniqueConstraint("plan_id", "section_code",
                                       name="uq_lessons_live_ink_section"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("lessons_class_plans.id", ondelete="CASCADE"))
    section_code: Mapped[str] = mapped_column(String(32))
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    ink: Mapped[dict[str, Any]] = mapped_column(JSONB)
    seq: Mapped[int] = mapped_column(Integer)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# B0 data classification (contracts.privacy); staff authorship is personal data of the author.
_KEEP = "Kept while the school's account is active; deleted with the school's account."
classify("lessons_lessons", Classification.C2, _KEEP)
classify("lessons_versions", Classification.C2, _KEEP)
classify("lessons_version_resources", Classification.C2, _KEEP)
classify("lessons_class_plans", Classification.C2,
         "Kept for the school year plus two years (curriculum coverage evidence for licensing), "
         "then deleted.")
classify("lessons_pupil_ink", Classification.C3,
         "A child's handwriting: kept while the pupil is at the school, then erased with the "
         "pupil (privacy.pupil_retention_days_after_leaving) or on consent withdrawal; the "
         "strokes are deleted from the Doha-region store.")
classify("lessons_live_ink", Classification.C2, "Kept with the class plan; deleted with it.")
register_authorship(Lesson.__table__, ["owner_id"], "subject")  # type: ignore[arg-type]
register_authorship(LessonVersion.__table__, ["created_by", "published_by"],  # type: ignore[arg-type]
                    "title")
register_authorship(ClassPlan.__table__, ["created_by"], "planned_for")  # type: ignore[arg-type]
register_authorship(LiveInk.__table__, ["updated_by"], "section_code")  # type: ignore[arg-type]

from app.modules.lessons import privacy as _privacy  # noqa: E402,F401
