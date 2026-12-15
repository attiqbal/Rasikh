"""Download endpoint for the local (development) backend's signed links.

In production the bucket serves presigned links itself and this endpoint answers 404. The link
is the permission: the module that owns the file checked the person before signing it."""

import hmac
import time
from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.config import get_settings
from app.modules.files.backends import DEV_SIGNING_KEY, LocalDisk, sign_download
from app.modules.files.models import StoredObject
from app.modules.files.service import backend

router = APIRouter(prefix="/api/v1/files", tags=["files"])
Db = Annotated[Session, Depends(get_db)]
INLINE_TYPES = frozenset({"image/png", "image/jpeg", "image/webp", "image/gif",
                          "application/pdf", "audio/mpeg", "audio/mp4", "video/mp4"})


@router.get("/{file_id}/download")
def download(file_id: UUID, db: Db, exp: Annotated[int, Query()],
             sig: Annotated[str, Query(max_length=128)],
             name: Annotated[str | None, Query(max_length=200)] = None) -> Response:
    store = backend()
    if not isinstance(store, LocalDisk):
        raise HTTPException(404, "Not found")
    key = get_settings().files_url_signing_key or DEV_SIGNING_KEY
    good = hmac.compare_digest(sign_download(key, file_id, exp, name), sig)
    row = db.get(StoredObject, file_id)
    if not good or exp < time.time() or row is None:
        raise HTTPException(404, "Not found")
    disposition = "inline" if row.content_type in INLINE_TYPES else "attachment"
    return Response(store.read(row.storage_key), media_type=row.content_type, headers={
        "Content-Disposition": f"{disposition}; filename*=UTF-8''{quote(name or row.filename)}",
        "Content-Security-Policy": "sandbox; default-src 'none'",
        "X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})
