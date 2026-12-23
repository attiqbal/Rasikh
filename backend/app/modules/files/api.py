"""Download endpoint for signed file links, whichever store holds the bytes.

The link is the permission: the module that owns the file checked the person before signing it.
Answers one byte range when asked, because Safari plays no sound or video without it."""

import hmac
import re
import time
from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.config import get_settings
from app.modules.files.backends import link_key, sign_download
from app.modules.files.models import StoredObject
from app.modules.files.service import backend

router = APIRouter(prefix="/api/v1/files", tags=["files"])
Db = Annotated[Session, Depends(get_db)]
INLINE_TYPES = frozenset({"image/png", "image/jpeg", "image/webp", "image/gif",
                          "application/pdf", "audio/mpeg", "audio/mp4", "audio/webm",
                          "audio/ogg", "audio/wav", "video/mp4", "video/webm"})
RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")


def byte_range(header: str | None, size: int) -> tuple[int, int] | None:
    """The first and last byte asked for; None when the whole file should be sent. Raises
    `ValueError` when the range starts past the end."""
    m = RANGE.match(header or "")
    if m is None or m.groups() == ("", ""):
        return None
    first, last = m.groups()
    if not first:  # the last N bytes
        start, end = max(0, size - int(last)), size - 1
    else:
        start, end = int(first), min(int(last) if last else size - 1, size - 1)
    if start >= size:
        raise ValueError("range")
    return None if end < start else (start, end)


@router.get("/{file_id}/download")
def download(file_id: UUID, db: Db, exp: Annotated[int, Query()],
             sig: Annotated[str, Query(max_length=128)],
             name: Annotated[str | None, Query(max_length=200)] = None,
             range_: Annotated[str | None, Header(alias="Range", max_length=60)] = None,
             ) -> Response:
    good = hmac.compare_digest(
        sign_download(link_key(get_settings()), file_id, exp, name).encode(), sig.encode())
    row = db.get(StoredObject, file_id)
    if not good or exp < time.time() or row is None:
        raise HTTPException(404, "Not found")
    disposition = "inline" if row.content_type in INLINE_TYPES else "attachment"
    data = backend().read(row.storage_key)
    try:
        part = byte_range(range_, len(data))
    except ValueError:
        return Response(status_code=416, headers={"Content-Range": f"bytes */{len(data)}"})
    ranged = {} if part is None else {"Content-Range": f"bytes {part[0]}-{part[1]}/{len(data)}"}
    body = data if part is None else data[part[0]:part[1] + 1]
    return Response(body, 200 if part is None else 206, media_type=row.content_type, headers={
        **ranged, "Accept-Ranges": "bytes",
        "Content-Disposition": f"{disposition}; filename*=UTF-8''{quote(name or row.filename)}",
        # Browsers refuse to show a PDF in a sandboxed page; a PDF never runs as one.
        "Content-Security-Policy": ("frame-ancestors 'none'" if row.content_type
                                    == "application/pdf" else "sandbox; default-src 'none'"),
        "X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})
