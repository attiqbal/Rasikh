"""continuity tables (migration r0021, shared with `meetings`). School-owned rows carry
`organisation_id` and are read through `tenancy.query.scoped()`.

Reach checks hold a tap (here today) and, optionally, one practical need code (device, internet,
printed pack). No free text, no feelings, no health data: nothing special-nature.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data

USERS = "identity_users.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"
REACH_RETENTION_DAYS = 90
RECAP_MAX = 1500
WORK_KEY_MAX = 80
REASONS = ("weather", "health", "security", "building", "other")
NEEDS = ("device", "internet", "printed_pack")



class Closure(Base):
    """A period when the school (or some classes) learns remotely."""

    __tablename__ = "continuity_closures"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key", name="uq_continuity_closures_key"),
        CheckConstraint("reason in ('weather','health','security','building','other')",
                        name="reason"),
        CheckConstraint("status in ('active','ended')", name="status"),
        CheckConstraint("ends_on >= starts_on", name="days"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    starts_on: Mapped[date] = mapped_column(Date)
    ends_on: Mapped[date] = mapped_column(Date)
    reason: Mapped[str] = mapped_column(String(10))
    class_ids: Mapped[list[str]] = mapped_column(JSONB)  # empty = the whole school
    status: Mapped[str] = mapped_column(String(8), default="active", server_default="active")
    client_key: Mapped[str] = mapped_column(String(64))
    declared_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    families_notified: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class RemoteSession(Base):
    """One period of the remote timetable: a short live lesson or a self-paced session."""

    __tablename__ = "continuity_remote_sessions"
    __table_args__ = (
        UniqueConstraint("closure_id", "class_id", "slot_ref",
                         name="uq_continuity_remote_sessions_slot"),
        CheckConstraint("mode in ('live','self_paced')", name="mode"),
        CheckConstraint("status in ('planned','cancelled')", name="status"),
        CheckConstraint("ends_at > starts_at", name="times"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    closure_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("continuity_closures.id"),
                                                  index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    day: Mapped[date] = mapped_column(Date, index=True)
    slot_ref: Mapped[str] = mapped_column(String(64))  # B1's slot, or "added:<uuid>"
    subject: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(120))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    mode: Mapped[str] = mapped_column(String(10))
    teacher_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    meeting_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("meetings_meetings.id"))
    explanation_url: Mapped[str | None] = mapped_column(String(500))  # a short recorded talk
    # A short recap for pupils and families who missed it, saved by the teacher (B9's copilot
    # may draft it; it is shown only once a teacher saves it).
    recap: Mapped[str | None] = mapped_column(String(RECAP_MAX))
    recap_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    standard_tags: Mapped[list[str]] = mapped_column(JSONB, default=list)  # "<fw id>:<code>"
    status: Mapped[str] = mapped_column(String(10), default="planned", server_default="planned")


class ReachCheck(Base):
    """Someone heard from a pupil on a closure day: the pupil or a parent tapped "here today",
    a member of staff reached (or tried to reach) the family, or the pupil joined a live lesson."""

    __tablename__ = "continuity_reach_checks"
    __table_args__ = (
        UniqueConstraint("closure_id", "pupil_id", "day", "source",
                         name="uq_continuity_reach_checks_day"),
        CheckConstraint("source in ('pupil','parent','staff')", name="source"),
        CheckConstraint("outcome in ('reached','no_answer')", name="outcome"),
        CheckConstraint("need is null or need in ('device','internet','printed_pack')",
                        name="need"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    closure_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("continuity_closures.id"),
                                                  index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    day: Mapped[date] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(8))
    outcome: Mapped[str] = mapped_column(String(10))
    need: Mapped[str | None] = mapped_column(String(14))
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WelfareFlag(Base):
    """B6 was told about a pupil not reached for several days (one flag per closure)."""

    __tablename__ = "continuity_welfare_flags"
    __table_args__ = (
        UniqueConstraint("closure_id", "pupil_id", name="uq_continuity_welfare_flags_pupil"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    closure_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("continuity_closures.id"),
                                                  index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    flag_id: Mapped[uuid.UUID] = mapped_column(Uuid)  # B6's concern id
    unreached_days: Mapped[int] = mapped_column(SmallInteger)
    raised_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LessonPack(Base):
    """A printable, offline lesson pack (pack-v1) for a class over some days."""

    __tablename__ = "continuity_lesson_packs"
    __table_args__ = (
        UniqueConstraint("class_id", "client_key", name="uq_continuity_lesson_packs_key"),
        CheckConstraint("language in ('ar','en','both')", name="language"),
        CheckConstraint("to_day >= from_day", name="days"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    closure_id: Mapped[uuid.UUID | None] = mapped_column(Uuid,
                                                         ForeignKey("continuity_closures.id"))
    from_day: Mapped[date] = mapped_column(Date)
    to_day: Mapped[date] = mapped_column(Date)
    language: Mapped[str] = mapped_column(String(4))
    file_id: Mapped[uuid.UUID] = mapped_column(Uuid)  # B0 files contract id
    sha256: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer)
    lesson_count: Mapped[int] = mapped_column(SmallInteger)
    method_version: Mapped[str] = mapped_column(String(16))
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class PackWork(Base):
    """A pupil's work on one page of an offline lesson pack, in whichever input they used:
    handwriting (vector strokes in B12's format), typed text, or a photo of paper. Fully
    digital, any device: ink is one first-class input, not the only one. Stored through the
    files contract; saved offline and synced later. A sync that would overwrite a newer version
    is refused as a conflict and shown to the pupil, never overwritten silently."""

    __tablename__ = "continuity_pack_work"
    __table_args__ = (
        UniqueConstraint("pack_id", "pupil_id", "item_key", name="uq_continuity_pack_work_item"),
        CheckConstraint("version >= 1", name="version"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pack_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("continuity_lesson_packs.id"),
                                               index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(PUPIL), index=True)
    item_key: Mapped[str] = mapped_column(String(WORK_KEY_MAX))  # e.g. "<lesson>/<section>/p1"
    version: Mapped[int] = mapped_column(Integer)
    file_id: Mapped[uuid.UUID] = mapped_column(Uuid)  # B0 files contract id
    sha256: Mapped[str] = mapped_column(String(64))
    work_format: Mapped[str] = mapped_column(String(24))  # "b12-ink-v1", "text-v1", "photo"
    client_saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


def _erase_work(db: Session, pupil_id: uuid.UUID) -> int:
    """Erase a pupil's pack work: the stored files first, then the rows."""
    from app.modules.contracts.files import file_store

    rows = list(db.scalars(select(PackWork).where(PackWork.pupil_id == pupil_id)))
    store = file_store(db)
    for r in rows:
        store.delete(r.file_id, organisation_id=r.organisation_id, actor_id=None)
        db.delete(r)
    db.flush()
    return len(rows)


# NCSA classification and retention per table (DATA-1, DATA-6), then PDPPL export and erase.
classify("continuity_closures", Classification.C1, "kept with the school's records")
classify("continuity_remote_sessions", Classification.C1,
         "kept with the closure; no pupil data")
classify("continuity_reach_checks", Classification.C3,
         f"deleted {REACH_RETENTION_DAYS} days after the closure ends; erased with the pupil")
classify("continuity_welfare_flags", Classification.C3,
         "a pointer to B6's concern, kept while the concern is; erased with the pupil")
classify("continuity_pack_work", Classification.C3,
         "a pupil's work (handwriting, typing or photos): kept with the class's work until the "
         "pupil leaves, then erased with its stored files")
classify("continuity_lesson_packs", Classification.C1,
         "kept with the class; lesson content only, no pupil data")
# PDPPL export and erase (B0 privacy hook): plain rows keyed by the pupil.
register_personal_data("continuity_reach_checks", "pupil_id")
register_personal_data("continuity_welfare_flags", "pupil_id")
register_personal_data("continuity_pack_work", "pupil_id", erase_fn=_erase_work)
