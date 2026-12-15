"""comms tables (migration r0018, B5). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`. Organisations, classes and pupils are WS3's rows (schools_*).

Nothing here is a mark, band or score. Parent-teacher messages are append-only: there is no
column for an edit or a deletion, and the service has no call that changes a message body.
Notification `data` holds ids and short labels only, never message text.
"""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    delete,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.files import file_store
from app.modules.contracts.privacy import Classification, classify, register_personal_data

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

USERS = "identity_users.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"
PUPIL = "schools_pupils.id"
MESSAGE_MAX = 2000
TOPIC_MAX = 120
NOTICE_TITLE_MAX = 120
NOTICE_BODY_MAX = 4000
WEEKLY_FIELD_MAX = 300


class Digest(Base):
    """One bundle of routine notifications for one person."""

    __tablename__ = "comms_digests"
    __table_args__ = (CheckConstraint("period in ('daily','weekly')", name="period"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    recipient_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(USERS, ondelete="CASCADE"), index=True)
    period: Mapped[str] = mapped_column(String(8))
    slot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    item_count: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Notification(Base):
    """Something Rasikh tells one person (the contracts.notify implementation). It is visible in
    the person's inbox from `deliver_at`, which quiet hours and digests decide."""

    __tablename__ = "comms_notifications"
    __table_args__ = (
        UniqueConstraint("recipient_id", "dedupe_key", name="uq_comms_notifications_dedupe"),
        CheckConstraint("urgency in ('routine','timely','urgent')", name="urgency"),
        CheckConstraint("audience in ('parent','staff','pupil')", name="audience"),
        CheckConstraint("status in ('pending','delivered','cancelled')", name="status"),
        Index("ix_comms_notifications_due", "status", "deliver_at"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    recipient_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(USERS, ondelete="CASCADE"), index=True)
    audience: Mapped[str] = mapped_column(String(8))
    template_key: Mapped[str] = mapped_column(String(64))
    data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    urgency: Mapped[str] = mapped_column(String(8))
    dedupe_key: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(10), default="pending", server_default="pending")
    deliver_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    digest_period: Mapped[str | None] = mapped_column(String(8))
    digest_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("comms_digests.id"))
    method_version: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Notice(Base):
    """A notice from the school or a teacher to families, pupils or staff, in Arabic, English or
    both. Withdrawn notices stay on record."""

    __tablename__ = "comms_notices"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key", name="uq_comms_notices_key"),
        CheckConstraint("audience in ('families','parents','pupils','staff')", name="audience"),
        CheckConstraint("(title_ar is not null and body_ar is not null) or "
                        "(title_en is not null and body_en is not null)", name="language"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    audience: Mapped[str] = mapped_column(String(8))
    title_ar: Mapped[str | None] = mapped_column(String(NOTICE_TITLE_MAX))
    body_ar: Mapped[str | None] = mapped_column(Text)
    title_en: Mapped[str | None] = mapped_column(String(NOTICE_TITLE_MAX))
    body_en: Mapped[str | None] = mapped_column(Text)
    needs_ack: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    urgent: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    author_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    client_key: Mapped[str] = mapped_column(String(64))
    published_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class NoticeReceipt(Base):
    """That one person opened (and, where asked, acknowledged) a notice."""

    __tablename__ = "comms_notice_receipts"
    __table_args__ = (UniqueConstraint("notice_id", "user_id", name="uq_comms_notice_receipts"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    notice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("comms_notices.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS, ondelete="CASCADE"))
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Thread(Base):
    """A logged conversation between one parent and one member of staff about one pupil."""

    __tablename__ = "comms_threads"
    __table_args__ = (
        UniqueConstraint("started_by", "client_key", name="uq_comms_threads_key"),
        CheckConstraint("status in ('open','closed')", name="status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(PUPIL, ondelete="CASCADE"), index=True)
    parent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(USERS, ondelete="CASCADE"), index=True)
    staff_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    topic: Mapped[str] = mapped_column(String(TOPIC_MAX))
    status: Mapped[str] = mapped_column(String(6), default="open", server_default="open")
    started_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    client_key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Message(Base):
    """One message in a thread. Never edited or deleted. `deliver_at` is when the other side
    sees it (quiet hours). `concern_flag` records that it went to the welfare queue."""

    __tablename__ = "comms_messages"
    __table_args__ = (
        UniqueConstraint("thread_id", "sender_id", "client_key", name="uq_comms_messages_key"),
        CheckConstraint("sender_role in ('parent','staff')", name="sender_role"),
        CheckConstraint(f"char_length(body) <= {MESSAGE_MAX}", name="body_length"),
        CheckConstraint("char_length(body) > 0 or voice_file_id is not null", name="content"),
        CheckConstraint("translation_kind is null or translation_kind in "
                        "('sender_reviewed','reader_requested')", name="translation_kind"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    thread_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("comms_threads.id", ondelete="CASCADE"), index=True)
    sender_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    sender_role: Mapped[str] = mapped_column(String(6))
    body: Mapped[str] = mapped_column(Text)
    # A voice note (contracts.files, purpose "b5.voice_note"), with or without text.
    voice_file_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    # The other language: drafted by AI and reviewed by the sender before sending, or asked for
    # by the reader (labelled on screen as an automatic translation).
    translation: Mapped[str | None] = mapped_column(Text)
    translation_language: Mapped[str | None] = mapped_column(String(2))
    translation_kind: Mapped[str | None] = mapped_column(String(18))
    client_key: Mapped[str] = mapped_column(String(64))
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deliver_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    concern_flag: Mapped[str | None] = mapped_column(String(24))  # why it went to welfare
    screen_version: Mapped[str] = mapped_column(String(24))


class ThreadView(Base):
    """A school leader opened a thread they are not part of (oversight is recorded)."""

    __tablename__ = "comms_thread_views"

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    thread_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("comms_threads.id", ondelete="CASCADE"), index=True)
    viewer_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    viewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WeeklyMessage(Base):
    """The weekly message to one pupil's family (weekly-v1): drafted from the week's learning,
    edited and approved by the teacher, then sent. Never sent unapproved."""

    __tablename__ = "comms_weekly_messages"
    __table_args__ = (
        UniqueConstraint("class_id", "pupil_id", "subject", "week_start",
                         name="uq_comms_weekly_messages_week"),
        CheckConstraint("status in ('draft','approved','sent','skipped')", name="status"),
        CheckConstraint("note_source is null or note_source in ('ar','en')",
                        name="note_source"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(PUPIL, ondelete="CASCADE"), index=True)
    subject: Mapped[str] = mapped_column(String(16))
    week_start: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(8), default="draft", server_default="draft")
    method_version: Mapped[str] = mapped_column(String(16))
    # What the draft was built from: standard ids worked on and in focus (no marks).
    worked_on: Mapped[list[str]] = mapped_column(JSONB)
    next_steps: Mapped[list[str]] = mapped_column(JSONB)
    home_tip_key: Mapped[str | None] = mapped_column(String(48))
    # The teacher's own words (optional) in Arabic and English: written in `note_source`, the
    # other language typed by the teacher or drafted by AI and approved with the message.
    note_ar: Mapped[str | None] = mapped_column(String(WEEKLY_FIELD_MAX))
    note_en: Mapped[str | None] = mapped_column(String(WEEKLY_FIELD_MAX))
    note_source: Mapped[str | None] = mapped_column(String(2))
    note_ai_drafted: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    edited: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    approved_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    skipped_reason: Mapped[str | None] = mapped_column(String(24))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class WeeklyRead(Base):
    """One parent's copy of a sent weekly message: delivered and, once opened, read. The reach
    figure (families reached weekly, the L2 gate) is counted from these."""

    __tablename__ = "comms_weekly_reads"
    __table_args__ = (
        UniqueConstraint("message_id", "parent_id", name="uq_comms_weekly_reads"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("comms_weekly_messages.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(USERS, ondelete="CASCADE"), index=True)
    delivered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ---- PDPPL export and erase (contracts.privacy) ----------------------------------------------

def _export_threads(db: "Session", pupil_id: uuid.UUID) -> list[dict[str, Any]]:
    """Each thread about the pupil with its messages (the logged conversation is the record)."""
    out: list[dict[str, Any]] = []
    for t in db.scalars(select(Thread).where(Thread.pupil_id == pupil_id)
                        .order_by(Thread.created_at)):
        msgs = db.scalars(select(Message).where(Message.thread_id == t.id)
                          .order_by(Message.sent_at, Message.id))
        out.append({"thread_id": str(t.id), "topic": t.topic, "status": t.status,
                    "created_at": t.created_at.isoformat(),
                    "messages": [{"from": m.sender_role, "body": m.body,
                                  "voice_note": m.voice_file_id is not None,
                                  "translation": m.translation,
                                  "sent_at": m.sent_at.isoformat()} for m in msgs]})
    return out


def _erase_threads(db: "Session", pupil_id: uuid.UUID) -> int:
    """Threads go with their messages and views (foreign keys cascade), voice notes with them
    from the file store. Flags already raised to the welfare team keep only a reference, which
    then points at nothing."""
    ids = list(db.scalars(select(Thread.id).where(Thread.pupil_id == pupil_id)))
    store = file_store(db)
    for fid, org in db.execute(select(Message.voice_file_id, Message.organisation_id).where(
            Message.thread_id.in_(ids), Message.voice_file_id.is_not(None))):
        if fid is not None:
            store.delete(fid, organisation_id=org, actor_id=None)
    if ids:
        db.execute(delete(Thread).where(Thread.id.in_(ids)))
    return len(ids)


register_personal_data("comms_threads", "pupil_id", _export_threads, _erase_threads)
register_personal_data("comms_weekly_messages", "pupil_id")  # reads cascade
register_personal_data("comms_notifications", "recipient_id", keyed_by="user")
register_personal_data("comms_notice_receipts", "user_id", keyed_by="user")
register_personal_data("comms_digests", "recipient_id", keyed_by="user")

PUPIL_RULE = "erased with the pupil (consent withdrawn, left plus the school's retention)"
classify("comms_notifications", Classification.C2,
         "user: erased with the account; delivered rows older than 1 year may be purged")
classify("comms_digests", Classification.C2, "user: erased with the account")
classify("comms_notices", Classification.C2, "school: kept while the school's account is open")
classify("comms_notice_receipts", Classification.C2, "user: erased with the account")
classify("comms_threads", Classification.C3, f"pupil: {PUPIL_RULE}")
classify("comms_messages", Classification.C3, f"pupil: {PUPIL_RULE}, with its thread")
classify("comms_thread_views", Classification.C3, "pupil: erased with the thread")
classify("comms_weekly_messages", Classification.C3, f"pupil: {PUPIL_RULE}")
classify("comms_weekly_reads", Classification.C3, "pupil: erased with the weekly message")
