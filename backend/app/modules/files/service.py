"""`DbFileStore`: the default implementation of `contracts.files.FileStore`.

Metadata is written in the caller's transaction; bytes are written to the backend first. If the
caller's transaction rolls back, the bytes are left without a row. They hold no index entry and
no link can be signed for them; a reconciliation sweep is an open item
(docs/compliance/DATA_RESIDENCY.md). Deleting removes the row and the bytes at once.
"""

import hashlib
import re
import unicodedata
import uuid
from datetime import UTC, datetime, timedelta
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.modules.admin_audit import service as audit
from app.modules.contracts.files import (
    MAX_BYTES,
    SIGNED_URL_SECONDS,
    FileError,
    FileNotFound,
    FileScope,
    StoredFile,
)
from app.modules.files.backends import BlobBackend, build_backend
from app.modules.files.models import StoredObject

# Types a browser will not run as a page. HTML, SVG, XML and scripts are refused (stored XSS).
ALLOWED_TYPES = frozenset({
    "application/pdf", "text/plain", "text/csv",
    "image/png", "image/jpeg", "image/webp", "image/gif", "image/heic",
    "audio/mpeg", "audio/mp4", "audio/webm", "audio/ogg", "audio/wav",
    "video/mp4", "video/webm",
    "application/msword", "application/vnd.ms-excel", "application/vnd.ms-powerpoint",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/zip",  # QTI and offline lesson packs
})
PURPOSE_RE = re.compile(r"^[a-z0-9]+\.[a-z0-9_]+$")
MAX_SIGNED_URL_SECONDS = 3600


@lru_cache
def backend() -> BlobBackend:
    return build_backend(get_settings())


def clean_filename(name: str) -> str:
    """Keep the person's own name (Arabic included) but drop paths and control characters."""
    base = name.replace("\\", "/").rsplit("/", 1)[-1]
    base = "".join(c for c in unicodedata.normalize("NFC", base)
                   if unicodedata.category(c)[0] != "C").strip(" .")
    return base[:200] or "file"


def _out(row: StoredObject) -> StoredFile:
    return StoredFile(
        id=row.id, organisation_id=row.organisation_id, owner_id=row.owner_id,
        pupil_id=row.pupil_id, purpose=row.purpose, filename=row.filename,
        content_type=row.content_type, size=row.size, sha256=row.sha256,
        scope=FileScope(row.scope), version=row.version, replaces=row.replaces_id,
        created_at=row.created_at, delete_after=row.delete_after)


class DbFileStore:
    def __init__(self, db: Session, blobs: BlobBackend | None = None) -> None:
        self.db = db
        self.blobs = blobs or backend()

    def _row(self, file_id: uuid.UUID, organisation_id: uuid.UUID) -> StoredObject:
        row = self.db.get(StoredObject, file_id)
        if row is None or row.organisation_id != organisation_id:
            raise FileNotFound(str(file_id))
        return row

    def put(self, *, organisation_id: uuid.UUID, owner_id: uuid.UUID | None, filename: str,
            content_type: str, data: bytes, scope: FileScope, purpose: str,
            pupil_id: uuid.UUID | None = None, replaces: uuid.UUID | None = None,
            retention_days: int | None = None) -> StoredFile:
        if not data:
            raise FileError("empty file")
        if len(data) > MAX_BYTES:
            raise FileError("file too large")
        ctype = content_type.split(";")[0].strip().lower()
        if ctype not in ALLOWED_TYPES:
            raise FileError("this kind of file is not accepted")
        if not PURPOSE_RE.match(purpose):
            raise FileError("purpose must look like 'b3.submission'")
        if retention_days is not None and retention_days < 1:
            raise FileError("retention_days must be at least 1")
        version, previous = 1, None
        if replaces is not None:
            previous = self._row(replaces, organisation_id)
            version = previous.version + 1
        file_id = uuid.uuid4()
        key = f"{organisation_id}/{file_id}"
        self.blobs.write(key, data, ctype)
        delete_after = (datetime.now(UTC) + timedelta(days=retention_days)
                        if retention_days else None)
        row = StoredObject(
            id=file_id, organisation_id=organisation_id, owner_id=owner_id, pupil_id=pupil_id,
            purpose=purpose, filename=clean_filename(filename), content_type=ctype,
            size=len(data), sha256=hashlib.sha256(data).hexdigest(), scope=FileScope(scope),
            version=version, replaces_id=previous.id if previous else None, storage_key=key,
            delete_after=delete_after)
        self.db.add(row)
        self.db.flush()
        self.db.refresh(row)
        return _out(row)

    def get(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID) -> StoredFile:
        return _out(self._row(file_id, organisation_id))

    def read(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID) -> bytes:
        return self.blobs.read(self._row(file_id, organisation_id).storage_key)

    def get_signed_url(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID,
                       expires_in: int = SIGNED_URL_SECONDS,
                       download_name: str | None = None) -> str:
        row = self._row(file_id, organisation_id)
        expires_in = max(30, min(expires_in, MAX_SIGNED_URL_SECONDS))
        name = clean_filename(download_name) if download_name else row.filename
        return self.blobs.signed_url(row.storage_key, row.id, expires_in, name)

    def delete(self, file_id: uuid.UUID, *, organisation_id: uuid.UUID,
               actor_id: uuid.UUID | None) -> bool:
        row = self.db.get(StoredObject, file_id)
        if row is None or row.organisation_id != organisation_id:
            return False
        self._remove(row)
        audit.record(self.db, actor_id, "file_deleted", "files_object", str(file_id),
                     {"purpose": row.purpose})
        return True

    def _remove(self, row: StoredObject) -> None:
        self.blobs.remove(row.storage_key)
        self.db.delete(row)
        self.db.flush()

    # ---- privacy (registered in app/modules/privacy/existing.py) ---------------------
    def export_pupil(self, pupil_id: uuid.UUID) -> list[dict[str, object]]:
        rows = self.db.scalars(select(StoredObject).where(StoredObject.pupil_id == pupil_id))
        return [{"id": str(r.id), "purpose": r.purpose, "filename": r.filename,
                 "content_type": r.content_type, "size": r.size,
                 "created_at": r.created_at.isoformat(), "version": r.version,
                 "note": "Ask the school for a copy of the file itself."} for r in rows]

    def erase_pupil(self, pupil_id: uuid.UUID) -> int:
        rows = list(self.db.scalars(select(StoredObject).where(
            StoredObject.pupil_id == pupil_id).order_by(StoredObject.version.desc())))
        for r in rows:
            self._remove(r)
        return len(rows)

    def erase_owner(self, user_id: uuid.UUID) -> int:
        """A staff member's account is erased: their uploads stay with the school (the school
        is the controller of teaching material) but no longer name them."""
        n = 0
        for r in self.db.scalars(select(StoredObject).where(StoredObject.owner_id == user_id)):
            r.owner_id = None
            n += 1
        self.db.flush()
        return n
