"""files: stored-object metadata. Classification C3 when `pupil_id` is set (children's data,
special nature under PDPPL Art. 16), else C2 (docs/compliance/DATA_CLASSIFICATION.md)."""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk


class StoredObject(Base):
    __tablename__ = "files_objects"
    __table_args__ = (
        CheckConstraint("size > 0", name="size"),
        CheckConstraint("version >= 1", name="version"),
        CheckConstraint("scope in ('private','class','school','org')", name="scope"),
        Index("ix_files_objects_delete_after", "delete_after",
              postgresql_where="delete_after is not null"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    owner_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)  # identity user id
    pupil_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("schools_pupils.id"), index=True)
    purpose: Mapped[str] = mapped_column(String(40))  # "b3.submission"
    filename: Mapped[str] = mapped_column(Text)
    content_type: Mapped[str] = mapped_column(String(120))
    size: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str] = mapped_column(String(64))
    scope: Mapped[str] = mapped_column(String(8))
    version: Mapped[int] = mapped_column(Integer, default=1)
    replaces_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("files_objects.id", ondelete="SET NULL"))
    # Where the bytes are: "<organisation>/<file id>", never a name a person chose.
    storage_key: Mapped[str] = mapped_column(String(120), unique=True)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    delete_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
