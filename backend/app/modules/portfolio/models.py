"""portfolio tables (migration r0018, B5): the KG-6 learning portfolio. School-owned rows carry
`organisation_id` and are read through `tenancy.query.scoped()`.

A portfolio item is evidence a family can see (a photo of a model, a recording of reading, a
worksheet, a teacher's note), tagged to standards. It is not a mark: no column here holds a
score, band or grade, and nothing here is reported evidence. Files live in B0's store
(contracts.files, Doha region); rows keep only the file id.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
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
CAPTION_MAX = 500
COMMENT_MAX = 500
FAMILY_NOTE_MAX = 300
KINDS = ("photo", "audio", "video", "document", "note")
# What the work is from: class learning, or life beyond lessons (QNV-6, NDS-11).
AREAS = ("learning", "activity", "sport", "community_service", "arts")
MEDIA = ("photo", "audio", "video")  # recordings or images of the child: need parent consent


class Item(Base):
    __tablename__ = "portfolio_items"
    __table_args__ = (
        UniqueConstraint("pupil_id", "client_key", name="uq_portfolio_items_key"),
        CheckConstraint("kind in ('photo','audio','video','document','note')", name="kind"),
        CheckConstraint("status in ('pending','published','hidden')", name="status"),
        CheckConstraint("area in ('learning','activity','sport','community_service','arts')",
                        name="area"),
        CheckConstraint("added_by_role in ('teacher','pupil')", name="added_by_role"),
        CheckConstraint("caption_language is null or caption_language in ('ar','en')",
                        name="caption_language"),
        CheckConstraint("kind = 'note' or file_id is not null or status = 'hidden'",
                        name="file"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(PUPIL, ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(8))
    area: Mapped[str] = mapped_column(String(20), default="learning", server_default="learning")
    file_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)  # contracts.files StoredFile.id
    caption: Mapped[str | None] = mapped_column(String(CAPTION_MAX))
    caption_language: Mapped[str | None] = mapped_column(String(2))
    standard_ids: Mapped[list[str]] = mapped_column(JSONB)
    added_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    added_by_role: Mapped[str] = mapped_column(String(8))
    status: Mapped[str] = mapped_column(String(10))
    teacher_comment: Mapped[str | None] = mapped_column(String(COMMENT_MAX))
    share_with_family: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    client_key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hidden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FamilyNote(Base):
    """A parent's short note on an item (what the child did at home). Append-only."""

    __tablename__ = "portfolio_family_notes"
    __table_args__ = (
        UniqueConstraint("parent_id", "client_key", name="uq_portfolio_family_notes_key"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("portfolio_items.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS, ondelete="CASCADE"))
    body: Mapped[str] = mapped_column(String(FAMILY_NOTE_MAX))
    client_key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class MediaConsent(Base):
    """A parent's yes or no to photos, audio and video of their child in the portfolio
    (PDPPL: a child's data needs the guardian's consent). Append-only; the latest row wins."""

    __tablename__ = "portfolio_media_consents"
    __table_args__ = (CheckConstraint("action in ('give','withdraw')", name="action"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey(PUPIL, ondelete="CASCADE"), index=True)
    parent_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(USERS))
    action: Mapped[str] = mapped_column(String(8))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# ---- PDPPL export and erase (contracts.privacy) ----------------------------------------------

def _export_items(db: "Session", pupil_id: uuid.UUID) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for it in db.scalars(select(Item).where(Item.pupil_id == pupil_id)
                         .order_by(Item.created_at)):
        notes = db.scalars(select(FamilyNote.body).where(FamilyNote.item_id == it.id))
        out.append({"id": str(it.id), "kind": it.kind, "area": it.area,
                    "caption": it.caption,
                    "standards": it.standard_ids, "teacher_comment": it.teacher_comment,
                    "status": it.status, "file_id": str(it.file_id) if it.file_id else None,
                    "created_at": it.created_at.isoformat(), "family_notes": list(notes)})
    return out


def _erase_items(db: "Session", pupil_id: uuid.UUID) -> int:
    """Delete the files in the bucket, then the rows (family notes cascade)."""
    rows = list(db.execute(select(Item.id, Item.organisation_id, Item.file_id)
                           .where(Item.pupil_id == pupil_id)))
    store = file_store(db)
    for _, org, fid in rows:
        if fid is not None:
            store.delete(fid, organisation_id=org, actor_id=None)
    if rows:
        db.execute(delete(Item).where(Item.pupil_id == pupil_id))
    return len(rows)


register_personal_data("portfolio_items", "pupil_id", _export_items, _erase_items)
register_personal_data("portfolio_media_consents", "pupil_id")

RULE = "pupil: erased with the pupil (consent withdrawn, left plus the school's retention)"
classify("portfolio_items", Classification.C3, f"{RULE}; files deleted from the store with it")
classify("portfolio_family_notes", Classification.C3, "pupil: erased with the item")
classify("portfolio_media_consents", Classification.C3, RULE)
