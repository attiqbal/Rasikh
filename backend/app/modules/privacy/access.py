"""Who saw a pupil's data and when (the parent and pupil privacy view). C3, kept 1 year.

One row per (viewer, pupil, what) per hour: repeated views within the hour are folded into the
first row's `count`, so a teacher scrolling a gradebook does not write thousands of rows.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import DateTime, Index, Integer, String, Uuid, select, update
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, uuid_pk

FOLD = timedelta(hours=1)
KEEP_DAYS = 365


class AccessEntry(Base):
    __tablename__ = "privacy_access_log"
    __table_args__ = (Index("ix_privacy_access_log_pupil_at", "pupil_id", "at"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    pupil_id: Mapped[uuid.UUID] = mapped_column(Uuid)  # no FK: erased with the pupil
    viewer_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    what: Mapped[str] = mapped_column(String(60))
    organisation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    object_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    count: Mapped[int] = mapped_column(Integer, default=1)


class DbAccessLog:
    def log_access(self, db: Session, *, viewer_id: uuid.UUID, pupil_ids: Sequence[uuid.UUID],
                   what: str, organisation_id: uuid.UUID | None = None,
                   object_id: uuid.UUID | None = None) -> None:
        now = datetime.now(UTC)
        what = what[:60]
        ids = list(dict.fromkeys(pupil_ids))
        recent = set(db.scalars(select(AccessEntry.pupil_id).where(
            AccessEntry.viewer_id == viewer_id, AccessEntry.what == what,
            AccessEntry.pupil_id.in_(ids), AccessEntry.at > now - FOLD)))
        if recent:
            db.execute(update(AccessEntry).where(
                AccessEntry.viewer_id == viewer_id, AccessEntry.what == what,
                AccessEntry.pupil_id.in_(recent), AccessEntry.at > now - FOLD)
                .values(count=AccessEntry.count + 1, last_at=now))
        for pid in ids:
            if pid not in recent:
                db.add(AccessEntry(pupil_id=pid, viewer_id=viewer_id, what=what,
                                   organisation_id=organisation_id, object_id=object_id,
                                   at=now, last_at=now, count=1))
        db.flush()


DB_ACCESS_LOG = DbAccessLog()


def for_pupil(db: Session, pupil_id: uuid.UUID, since: datetime | None = None
              ) -> list[AccessEntry]:
    q = select(AccessEntry).where(AccessEntry.pupil_id == pupil_id)
    if since is not None:
        q = q.where(AccessEntry.last_at >= since)
    return list(db.scalars(q.order_by(AccessEntry.last_at.desc()).limit(500)))


def purge_old(db: Session, at: datetime) -> int:
    from sqlalchemy import delete

    r = db.execute(delete(AccessEntry).where(AccessEntry.last_at < at - timedelta(days=KEEP_DAYS)))
    return int(r.rowcount or 0)  # type: ignore[attr-defined]
