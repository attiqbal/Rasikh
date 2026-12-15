"""Standard tags on any teaching object (Rasikh 2031, B0): the default implementation of
`contracts.standards_tags`.

One shared table, `standards_object_tags`, keyed by (kind, object id, framework, code). The
code may be a standard (AR.G03.09.02) or one of its outcomes (AR.G03.09.02.01); either way the
row keeps the standard's id, so deleting a framework removes its tags. Classification C1 (no
personal data): the object ids point at rows whose own module holds any personal data.
"""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import ForeignKey, Index, String, Uuid, delete, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, created_at_col
from app.modules.contracts.standards_tags import (
    MAX_TAGS_PER_OBJECT,
    StandardTag,
    UnknownStandard,
)
from app.modules.standards.models import Outcome, Standard

KIND_MAX = 40


class ObjectTag(Base):
    __tablename__ = "standards_object_tags"
    __table_args__ = (Index("ix_standards_object_tags_lookup", "kind", "framework_id", "code"),)

    kind: Mapped[str] = mapped_column(String(KIND_MAX), primary_key=True)
    object_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    framework_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_frameworks.id", ondelete="CASCADE"), primary_key=True)
    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    standard_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("standards_standards.id", ondelete="CASCADE"), index=True)
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]




class DbTagStore:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _standard_id(self, tag: StandardTag) -> uuid.UUID:
        sid = self.db.scalar(select(Standard.id).where(
            Standard.framework_id == tag.framework_id, Standard.code == tag.standard_code))
        if sid is None:
            sid = self.db.scalar(select(Outcome.standard_id).join(
                Standard, Standard.id == Outcome.standard_id).where(
                Standard.framework_id == tag.framework_id, Outcome.code == tag.standard_code))
        if sid is None:
            raise UnknownStandard(tag.standard_code)
        return sid

    def tag_object(self, kind: str, object_id: uuid.UUID, tags: Sequence[StandardTag], *,
                   organisation_id: uuid.UUID | None = None) -> None:
        if not kind or len(kind) > KIND_MAX:
            raise ValueError("kind must be 1-40 characters")
        unique = sorted(set(tags))
        if len(unique) > MAX_TAGS_PER_OBJECT:
            raise ValueError(f"at most {MAX_TAGS_PER_OBJECT} tags per object")
        resolved = [(t, self._standard_id(t)) for t in unique]
        self.db.execute(delete(ObjectTag).where(ObjectTag.kind == kind,
                                                ObjectTag.object_id == object_id))
        for t, sid in resolved:
            self.db.add(ObjectTag(kind=kind, object_id=object_id, framework_id=t.framework_id,
                                  code=t.standard_code, standard_id=sid,
                                  organisation_id=organisation_id))
        self.db.flush()

    def tags_for(self, kind: str, object_id: uuid.UUID) -> list[StandardTag]:
        rows = self.db.execute(select(ObjectTag.framework_id, ObjectTag.code).where(
            ObjectTag.kind == kind, ObjectTag.object_id == object_id)).all()
        return sorted(StandardTag(f, c) for f, c in rows)

    def objects_tagged(self, kind: str, tag: StandardTag, *,
                       organisation_id: uuid.UUID | None = None) -> list[uuid.UUID]:
        q = select(ObjectTag.object_id).where(
            ObjectTag.kind == kind, ObjectTag.framework_id == tag.framework_id,
            ObjectTag.code == tag.standard_code)
        if organisation_id is not None:
            q = q.where(ObjectTag.organisation_id == organisation_id)
        return sorted(self.db.scalars(q), key=str)
