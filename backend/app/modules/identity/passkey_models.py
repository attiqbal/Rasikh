"""Passkeys (WebAuthn) for staff and parents (Rasikh 2031, stream B4 part 2, migration r0017).

- `identity_passkeys`: one passkey per row. Only the public key and the credential id are kept;
  the private key never leaves the person's device.
- `identity_passkey_ceremonies`: one registration or sign-in round trip (the random challenge
  the device signs). Single use, ten minutes.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    LargeBinary,
    String,
    Uuid,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, created_at_col, uuid_pk
from app.modules.contracts.privacy import Classification, classify, register_personal_data


class Passkey(Base):
    __tablename__ = "identity_passkeys"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True)
    credential_id: Mapped[bytes] = mapped_column(LargeBinary, unique=True)
    public_key: Mapped[bytes] = mapped_column(LargeBinary)  # COSE key
    sign_count: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    transports: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    backed_up: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    name: Mapped[str] = mapped_column(String(60))  # the person's own label, e.g. "My iPad"
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PasskeyCeremony(Base):
    __tablename__ = "identity_passkey_ceremonies"
    __table_args__ = (
        CheckConstraint("purpose in ('register','sign_in','verify')", name="purpose"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    purpose: Mapped[str] = mapped_column(String(8))
    challenge: Mapped[bytes] = mapped_column(LargeBinary)
    # register: the signed-in person; verify: the person at the second step; sign_in: unknown
    # until the device answers (discoverable passkeys).
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("identity_users.id", ondelete="CASCADE"), index=True)
    # verify: the second-step ticket this ceremony answers.
    mfa_challenge_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("identity_mfa_challenges.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def _export_passkeys(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    return [{"name": r.name, "added_at": r.created_at.isoformat(),
             "last_used_at": r.last_used_at.isoformat() if r.last_used_at else None}
            for r in db.scalars(select(Passkey).where(Passkey.user_id == user_id))]


def _export_nothing(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    return []  # a one-time challenge: nothing about the person in it


register_personal_data("identity_passkeys", "user_id", _export_passkeys, keyed_by="user")
register_personal_data("identity_passkey_ceremonies", "user_id", _export_nothing,
                       keyed_by="user")

classify("identity_passkeys", Classification.C3,
         "public key of a credential; deleted when the person removes it or the account goes")
classify("identity_passkey_ceremonies", Classification.C3,
         "sign-in round trip; deleted a day after it expires (daily job)")
