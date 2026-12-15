"""Picture and QR sign-in for the youngest pupils (KG to Grade 2 by default). Rasikh 2031, stream
B4 part 2, migration r0017.

A five-year-old cannot type a username and secret. Instead their teacher sets up a classroom
device for the class; on that device only, a pupil taps their name and then their three
pictures (or shows their QR card, if the school allows cards).

- `identity_class_devices`: a browser a teacher set up for one class. Only a hash of its token
  is stored; the token lives in an http-only cookie on that device.
- `identity_picture_secrets`: one pupil's three pictures, hashed like a password, with a lock
  after five wrong tries that only a teacher clears (by issuing new pictures). The optional QR
  card token is stored as a hash too.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, SmallInteger, String, Uuid
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data


class ClassDevice(Base):
    __tablename__ = "identity_class_devices"

    id: Mapped[uuid.UUID] = uuid_pk()
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_classes.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    label: Mapped[str] = mapped_column(String(60))
    created_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PictureSecret(Base):
    __tablename__ = "identity_picture_secrets"

    pupil_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_pupils.id", ondelete="CASCADE"), primary_key=True)
    organisation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("schools_organisations.id"), index=True)
    secret_hash: Mapped[str] = mapped_column(String(255))  # password hash of "a-b-c"
    qr_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    failed_attempts: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    issued_by: Mapped[uuid.UUID] = mapped_column(Uuid)
    issued_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


def _export_pictures(db: Session, pupil_id: uuid.UUID) -> list[dict[str, Any]]:
    # The pictures themselves are a credential: the export says one exists, not which.
    row = db.get(PictureSecret, pupil_id)
    if row is None:
        return []
    return [{"picture_sign_in": True, "qr_card": row.qr_hash is not None,
             "issued_at": row.issued_at.isoformat(),
             "locked": row.locked_at is not None}]


register_personal_data("identity_picture_secrets", "pupil_id", _export_pictures,
                       keyed_by="pupil")

classify("identity_class_devices", Classification.C1,
         "classroom device; expires after 180 days, deleted 30 days after it ends")
classify("identity_picture_secrets", Classification.C3,
         "hashed pupil credential; erased with the pupil")
