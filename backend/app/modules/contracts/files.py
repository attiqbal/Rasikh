"""contracts.files: storing uploaded files (lesson resources, submissions, portfolio photos,
evidence, offline lesson packs).

Bytes live in a bucket in the Doha region (local disk in development); metadata, versions,
owner, access scope and retention live in the `files_objects` table (B0, migration r0013).

Rules every caller keeps:
- Authorise first (invariant 7). The store checks only that the file belongs to the
  organisation you name; whether *this person* may see it is decided by the module that owns the
  thing the file is attached to (the lesson, the submission). Then ask for a signed URL.
- A file about a pupil names `pupil_id`, so PDPPL export and erase find it. Never put a pupil's
  name in `filename` you choose yourself; a user's own upload keeps its name (it is their data).
- Files are immutable. A new version is a new `put` with `replaces=` the previous id.
- Signed URLs are short-lived (default 5 minutes) and never logged.

    store = file_store(db)
    f = store.put(organisation_id=org, owner_id=teacher, filename="worksheet.pdf",
                  content_type="application/pdf", data=raw, scope=FileScope.CLASS,
                  purpose="b2.resource")
    url = store.get_signed_url(f.id, organisation_id=org)
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

from app.modules.contracts._binding import Slot

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

MAX_BYTES = 50 * 1024 * 1024  # one upload; larger needs a streaming upload (not in B0)
SIGNED_URL_SECONDS = 300

INK_TYPE = "application/vnd.rasikh.ink+json"  # B12 pen strokes
# A page Rasikh wrote itself (escaped). No browser knows the type, so it is always downloaded
# under its .html name and never runs on our own address.
LESSON_PACK_TYPE = "application/vnd.rasikh.lesson-pack"
# Types a browser will not run as a page. HTML, SVG, XML and scripts are refused (stored XSS).
ALLOWED_TYPES = frozenset({
    "application/pdf", "text/plain", "text/csv", "application/json",
    "image/png", "image/jpeg", "image/webp", "image/gif", "image/heic",
    "audio/mpeg", "audio/mp4", "audio/webm", "audio/ogg", "audio/wav",
    "video/mp4", "video/webm",
    "application/msword", "application/vnd.ms-excel", "application/vnd.ms-powerpoint",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/zip",  # QTI and roster files
    INK_TYPE, LESSON_PACK_TYPE,
})


def allowed_type(content_type: str) -> str:
    """The type without its parameters, or `FileError`. Every store uses this one check."""
    ctype = content_type.split(";")[0].strip().lower()
    if ctype not in ALLOWED_TYPES:
        raise FileError("this kind of file is not accepted")
    return ctype


_ZIP = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
_OLD_OFFICE = (b"\xd0\xcf\x11\xe0",)
_OOXML = "application/vnd.openxmlformats-officedocument."
# How a file of each kind begins. The name and the declared type are whatever the sender says;
# the first bytes are what the file is.
_STARTS: dict[str, tuple[bytes, ...]] = {
    "application/pdf": (b"%PDF",),
    "image/png": (b"\x89PNG",),
    "image/jpeg": (b"\xff\xd8",),
    "image/gif": (b"GIF8",),
    "application/zip": _ZIP,
    _OOXML + "wordprocessingml.document": _ZIP,
    _OOXML + "spreadsheetml.sheet": _ZIP,
    _OOXML + "presentationml.presentation": _ZIP,
    "application/msword": _OLD_OFFICE,
    "application/vnd.ms-excel": _OLD_OFFICE,
    "application/vnd.ms-powerpoint": _OLD_OFFICE,
}
# Sound and video come in too many honest shapes to list (each browser records its own), so
# for those only the beginnings that are plainly something else are refused: a program, a web
# page, a document, an archive.
_NOT_MEDIA = (b"MZ", b"\x7fELF", b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe",
              b"#!", b"<", b"%PDF", b"PK\x03\x04")
MISMATCH = "this file is not the kind it says it is"


def check_content(ctype: str, data: bytes) -> None:
    """Refuse a file whose first bytes disagree with the type it claims (`FileError`): a
    program or a web page renamed to look like a picture, a worksheet or a voice note. Every
    store runs this after `allowed_type`. Text, tables and Rasikh's own formats have no fixed
    beginning and are not checked here; they are never served as a page (see ALLOWED_TYPES)."""
    head = data[:16]
    starts = _STARTS.get(ctype)
    if starts is not None:
        ok = head.startswith(starts)
    elif ctype == "image/webp":
        ok = head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    elif ctype == "image/heic":
        ok = head[4:8] == b"ftyp"
    elif ctype.startswith(("audio/", "video/")):
        ok = not data[:64].lstrip().startswith(_NOT_MEDIA)
    else:
        ok = True
    if not ok:
        raise FileError(MISMATCH)


class FileScope(StrEnum):
    """Who the owning module may show the file to. A hint for that module's checks and for the
    retention job, not a permission in itself."""

    PRIVATE = "private"  # the owner (and, for a pupil's file, their teachers and parents)
    CLASS = "class"  # members of the class the owning object belongs to
    SCHOOL = "school"  # staff of the organisation
    PUBLIC_IN_ORG = "org"  # everyone in the organisation, pupils included


class FileError(ValueError):
    """Refused: too large, a type that is not allowed, or an empty file."""


class FileNotFound(LookupError):
    """No such file in this organisation (or it was deleted). Callers answer 404."""


@dataclass(frozen=True)
class StoredFile:
    id: uuid.UUID
    organisation_id: uuid.UUID
    owner_id: uuid.UUID | None  # the person who uploaded it (identity user id)
    pupil_id: uuid.UUID | None  # set when the file is about a pupil (schools_pupils.id)
    purpose: str  # "<stream>.<what>", e.g. "b3.submission"; for retention and export
    filename: str
    content_type: str
    size: int
    sha256: str
    scope: FileScope
    version: int  # 1 for a new file; +1 for each `replaces`
    replaces: uuid.UUID | None
    created_at: datetime
    delete_after: datetime | None  # retention; None = kept until its owner object is deleted


class FileStore(Protocol):
    def put(self, *, organisation_id: uuid.UUID, owner_id: uuid.UUID | None, filename: str,
            content_type: str, data: bytes, scope: FileScope, purpose: str,
            pupil_id: uuid.UUID | None = None, replaces: uuid.UUID | None = None,
            retention_days: int | None = None) -> StoredFile:
        """Store bytes and their metadata in the caller's transaction. Raises FileError."""
        ...

    def get(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID) -> StoredFile:
        """Metadata only. Raises FileNotFound for another organisation's file."""
        ...

    def read(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID) -> bytes:
        """The bytes, for server-side use (building an evidence pack, an offline lesson pack)."""
        ...

    def get_signed_url(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID,
                       expires_in: int = SIGNED_URL_SECONDS,
                       download_name: str | None = None) -> str:
        """A short-lived URL to download the file. Authorise the person before calling."""
        ...

    def delete(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID,
               actor_id: uuid.UUID | None) -> bool:
        """Delete the metadata now and the bytes with it (all versions of this file chain are
        kept unless deleted one by one). Idempotent: False if already gone."""
        ...


class FileStoreFactory(Protocol):
    def __call__(self, db: "Session") -> FileStore: ...


STORE: Slot[FileStoreFactory] = Slot("files", default="app.modules.files.service:DbFileStore")


def file_store(db: "Session") -> FileStore:
    """The file store working in `db`'s transaction."""
    return STORE.get()(db)
