"""The siblings discount: the second and every later student of one family pays less.

Decided by code on the server at checkout (invariant 1), with a versioned rule stored on the
order (invariant 3). The rule, `siblings-discount-v1`:

- A family is every student of one parent account (identity.family_profile_ids); a parent who
  studies on the same account counts as a family member.
- The first student is the one with the family's earliest paid order for a study plan or the AI
  tutor. That student always pays the list price.
- Every other student of the family gets the percent off any study plan and any AI tutor package.
- The percent is a billing setting the owner changes in Admin (30 unless changed; 0 switches the
  discount off). It never stacks with a voucher code: checkout applies the bigger of the two.
- An order that was refunded or disputed no longer counts as paid.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.billing.models import Order, Package, Setting

RULE = "siblings-discount-v1"
KEY = "siblings_discount"
DEFAULT_PERCENT = 30
MAX_PERCENT = 90


def percent(db: Session) -> int:
    """The percent off today: the owner's setting, or the default when it was never set."""
    row = db.get(Setting, KEY)
    if row is None:
        return DEFAULT_PERCENT
    value = row.value.get("percent")
    return value if isinstance(value, int) and 0 <= value <= MAX_PERCENT else 0


def set_percent(db: Session, value: int, user_id: UUID) -> int:
    if not 0 <= value <= MAX_PERCENT:
        raise ValueError("percent")
    row = db.get(Setting, KEY)
    if row is None:
        db.add(Setting(key=KEY, value={"percent": value}, updated_by=user_id))
    else:
        row.value = {"percent": value}
        row.updated_by = user_id
    db.flush()
    return value


def covers(pkg: Package) -> bool:
    """Study plans and AI tutor packages take the discount; other add-ons do not."""
    return pkg.active and (pkg.kind == "plan" or "ai_tutor" in (pkg.features or []))


def first_student(db: Session, family: list[UUID]) -> UUID | None:
    """The family's first paying student, or None when nobody in the family has paid yet."""
    if not family:
        return None
    rows = db.execute(
        select(Order.student_profile_id, Package)
        .join(Package, Order.package_id == Package.id)
        .where(Order.student_profile_id.in_(family), Order.status == "paid")
        .order_by(Order.paid_at, Order.created_at, Order.id))
    for student_id, pkg in rows:
        if pkg.kind == "plan" or "ai_tutor" in (pkg.features or []):
            return student_id
    return None


def qualifies(db: Session, student_id: UUID, family: list[UUID]) -> bool:
    first = first_student(db, family)
    return first is not None and first != student_id


def discount_cents(pkg: Package, pct: int) -> int:
    """Rounded up to a whole cent, the same way a percent voucher is."""
    if pct <= 0 or not covers(pkg):
        return 0
    return min((pkg.price_cents * pct + 99) // 100, pkg.price_cents)


def offer(db: Session, student_id: UUID, family: list[UUID],
          packages: list[Package]) -> dict[str, Any]:
    """What the Packages page shows a student: whether the discount applies and each price."""
    pct = percent(db)
    applies = pct > 0 and qualifies(db, student_id, family)
    prices = {}
    if applies:
        for p in packages:
            off = discount_cents(p, pct)
            if off:
                prices[p.id] = {"discount_cents": off, "to_pay_cents": p.price_cents - off}
    return {"percent": pct, "applies": applies, "rule": RULE, "prices": prices}
