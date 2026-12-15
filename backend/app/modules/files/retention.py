"""Nightly file housekeeping (run from app/privacy/job.py): delete files past `delete_after`."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.files.models import StoredObject
from app.modules.files.service import DbFileStore


def purge_expired(db: Session, at: datetime) -> int:
    store = DbFileStore(db)
    rows = list(db.scalars(select(StoredObject).where(
        StoredObject.delete_after.is_not(None), StoredObject.delete_after < at).limit(5000)))
    for row in rows:
        store._remove(row)
    return len(rows)
