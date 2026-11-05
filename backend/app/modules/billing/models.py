"""billing tables: the packages on sale, voucher codes, codes used, and what each student has.

No payment provider is connected yet. Until one is, a student gets a package only from a code
that makes it free or from the owner in Admin; both leave a grant here. Prices are whole cents
in USD. A grant keeps a copy of what it gives and when it ends, so editing a package later never
changes what a student already has.
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, created_at_col, uuid_pk


class Package(Base):
    """Something on the Packages page: the free tier, a study plan or an add-on."""

    __tablename__ = "billing_packages"
    __table_args__ = (
        CheckConstraint("kind in ('free','plan','addon')", name="kind"),
        CheckConstraint("price_cents >= 0", name="price"),
        CheckConstraint("access_days is null or access_days > 0", name="access_days"),
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    kind: Mapped[str] = mapped_column(String(8))
    name: Mapped[str] = mapped_column(String(60))
    label: Mapped[str] = mapped_column(String(40), default="", server_default="")
    summary: Mapped[str] = mapped_column(String(200), default="", server_default="")
    price_cents: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    access_days: Mapped[int | None] = mapped_column(Integer)
    # What the server unlocks (keys in billing.service.FEATURES) and the lines students read.
    features: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    bullets: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    highlight: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    sort: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())


class Voucher(Base):
    """A code the owner gives out. `percent` 100 makes a package free."""

    __tablename__ = "billing_vouchers"
    __table_args__ = (
        CheckConstraint("kind in ('percent','amount')", name="kind"),
        CheckConstraint("value > 0 and (kind <> 'percent' or value <= 100)", name="value"),
        CheckConstraint("max_uses >= 0 and uses >= 0", name="uses"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(32), unique=True)  # stored upper-case
    kind: Mapped[str] = mapped_column(String(8))
    value: Mapped[int] = mapped_column(Integer)  # percent, or cents off
    package_ids: Mapped[list[str]] = mapped_column(JSONB, default=list, server_default="[]")
    starts_on: Mapped[date] = mapped_column(Date)
    ends_on: Mapped[date | None] = mapped_column(Date)
    max_uses: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # 0 = no limit
    uses: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    note: Mapped[str] = mapped_column(String(120), default="", server_default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("identity_users.id"))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Redemption(Base):
    """A code used for one student. Once per code per student (invariant 6)."""

    __tablename__ = "billing_redemptions"
    __table_args__ = (UniqueConstraint("voucher_id", "student_profile_id"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    voucher_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("billing_vouchers.id"),
                                                  index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("identity_users.id"))
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True)
    package_id: Mapped[str] = mapped_column(String(40), ForeignKey("billing_packages.id"))
    price_cents: Mapped[int] = mapped_column(Integer)
    discount_cents: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]


class Grant(Base):
    """A package a student has, from a code or from the owner."""

    __tablename__ = "billing_grants"
    __table_args__ = (CheckConstraint("source in ('voucher','admin','payment')", name="source"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    student_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("identity_student_profiles.id", ondelete="CASCADE"), index=True)
    package_id: Mapped[str] = mapped_column(String(40), ForeignKey("billing_packages.id"))
    package_name: Mapped[str] = mapped_column(String(60))
    features: Mapped[list[str]] = mapped_column(JSONB)
    source: Mapped[str] = mapped_column(String(8))
    redemption_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("billing_redemptions.id"))
    granted_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("identity_users.id"))
    paid_cents: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_col()  # type: ignore[assignment]

    def as_dict(self) -> dict[str, Any]:
        return {"id": str(self.id), "package_id": self.package_id, "name": self.package_name,
                "features": self.features, "source": self.source,
                "starts_at": self.starts_at.isoformat(),
                "ends_at": self.ends_at.isoformat() if self.ends_at else None}
