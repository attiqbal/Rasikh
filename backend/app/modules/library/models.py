"""library tables (migration r0015). School-owned rows carry `organisation_id` and are read
through `tenancy.query.scoped()`.

File bytes live in B0's file store (Doha region); a version keeps only the file id, so r0015 does
not depend on B0's r0013 tables. Versions are never changed after they are written.

Data classification (B0 `classify`, NCSA labels) and retention are registered at the end of this
file.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import ARRAY, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify
from app.modules.library.authorship import register_authorship

USERS = "identity_users.id"
ORG = "schools_organisations.id"
CLASS = "schools_classes.id"

NAME_MAX = 120
TITLE_MAX = 200
DESCRIPTION_MAX = 2000
URL_MAX = 2000
BODY_MAX = 20000
NOTE_MAX = 300
KINDS = ("file", "link", "text")
SCOPES = ("school", "class", "personal")
LANGUAGES = ("ar", "en", "both")


class Folder(Base):
    """A folder: the whole school's, one class's, or one teacher's own."""

    __tablename__ = "library_folders"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key", name="uq_library_folders_key"),
        CheckConstraint(f"scope in {SCOPES}", name="scope"),
        CheckConstraint("(scope = 'school' and class_id is null and owner_id is null) or "
                        "(scope = 'class' and class_id is not null and owner_id is null) or "
                        "(scope = 'personal' and class_id is null)", name="shape"),
        CheckConstraint("char_length(name) between 1 and 120", name="name_length"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    scope: Mapped[str] = mapped_column(String(8))
    class_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(CLASS), index=True)
    # Personal folders: the owner. Null after the owner's personal data is erased (archived).
    owner_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS), index=True)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("library_folders.id"))
    name: Mapped[str] = mapped_column(String(NAME_MAX))
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Resource(Base):
    """A resource in a folder. Its content is in versions; this row holds what is searched."""

    __tablename__ = "library_resources"
    __table_args__ = (
        UniqueConstraint("organisation_id", "client_key", name="uq_library_resources_key"),
        CheckConstraint(f"kind in {KINDS}", name="kind"),
        CheckConstraint(f"language in {LANGUAGES}", name="language"),
        CheckConstraint("grade_min is null or grade_min between 0 and 12", name="grade_min"),
        CheckConstraint("grade_max is null or grade_max between 0 and 12", name="grade_max"),
        CheckConstraint("grade_min is null or grade_max is null or grade_min <= grade_max",
                        name="grade_range"),
        CheckConstraint("char_length(title) between 1 and 200", name="title_length"),
        CheckConstraint("latest_version >= 1", name="latest_version"),
        Index("ix_library_resources_search", "search_document", postgresql_using="gin"),
        Index("ix_library_resources_cross_tags", "cross_tags", postgresql_using="gin"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    folder_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("library_folders.id"),
                                                 index=True)
    kind: Mapped[str] = mapped_column(String(8))
    title: Mapped[str] = mapped_column(String(TITLE_MAX))
    description: Mapped[str | None] = mapped_column(String(DESCRIPTION_MAX))
    language: Mapped[str] = mapped_column(String(4))
    subject: Mapped[str | None] = mapped_column(String(24))
    grade_min: Mapped[int | None] = mapped_column(SmallInteger)
    grade_max: Mapped[int | None] = mapped_column(SmallInteger)
    # Class folders only: pupils of that class may open it (library.pupils_see_resources).
    # QNCF competencies and AI-literacy/data-science strand codes (cross_tags.py). Qatar
    # standard tags live in B0's shared tag table (contracts.standards_tags, kind "b2.resource").
    cross_tags: Mapped[list[str]] = mapped_column(ARRAY(String(32)), default=list,
                                                  server_default="{}")
    pupil_visible: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    latest_version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    search_document: Mapped[object] = mapped_column(TSVECTOR)
    search_method: Mapped[str] = mapped_column(String(16))
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ResourceVersion(Base):
    """One version of a resource's content: a stored file, a link or a short text. Never
    changed after it is written (a new version is added instead)."""

    __tablename__ = "library_resource_versions"
    __table_args__ = (
        UniqueConstraint("resource_id", "number", name="uq_library_resource_versions_number"),
        UniqueConstraint("resource_id", "client_key", name="uq_library_resource_versions_key"),
        CheckConstraint("(file_id is not null)::int + (url is not null)::int"
                        " + (body is not null)::int = 1", name="one_content"),
        CheckConstraint("url is null or url ~ '^https://'", name="https_url"),
        CheckConstraint("size_bytes is null or size_bytes >= 0", name="size"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey(ORG), index=True)
    resource_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("library_resources.id"),
                                                   index=True)
    number: Mapped[int] = mapped_column(Integer)
    file_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True)  # B0 file store id
    file_name: Mapped[str | None] = mapped_column(String(255))
    content_type: Mapped[str | None] = mapped_column(String(127))
    size_bytes: Mapped[int | None] = mapped_column(Integer)
    sha256: Mapped[str | None] = mapped_column(String(64))
    url: Mapped[str | None] = mapped_column(String(URL_MAX))
    body: Mapped[str | None] = mapped_column(Text)
    note: Mapped[str | None] = mapped_column(String(NOTE_MAX))
    client_key: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey(USERS))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


# B0 data classification (contracts.privacy); staff authorship is personal data of the author.
_KEEP = ("Kept while the school's account is active; archived rows stay so published lessons keep "
         "working; deleted with the school's account.")
classify("library_folders", Classification.C2, _KEEP)
classify("library_resources", Classification.C2, _KEEP)
classify("library_resource_versions", Classification.C2, _KEEP)
register_authorship(Folder.__table__, ["owner_id", "created_by"], "name",  # type: ignore[arg-type]
                    archive_owned="owner_id")
register_authorship(Resource.__table__, ["created_by"], "title")  # type: ignore[arg-type]
register_authorship(ResourceVersion.__table__, ["created_by"], "file_name")  # type: ignore[arg-type]
