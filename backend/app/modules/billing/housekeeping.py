"""Nightly billing chores: close orders nobody paid, drop old webhook bookkeeping, and tell
students their pass is about to end. Every step is safe to repeat."""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.email import EmailSender
from app.core.models import IdempotencyKey
from app.modules.billing import notify
from app.modules.billing.models import Grant, Order, StripeEvent
from app.modules.billing.payments import STALE_AFTER
from app.modules.identity.models import StudentProfile, User

REMIND_DAYS = (7, 1)  # a pass ending in a week, and the day before
EVENT_KEEP = timedelta(days=60)  # Stripe stops re-sending after about 3 days


def expire_stale_orders(db: Session, at: datetime) -> int:
    """A Stripe page lives 24 hours; after 48 the order is closed (a late payment still counts)."""
    rows = list(db.scalars(select(Order).where(
        Order.status == "pending", Order.created_at < at - STALE_AFTER)))
    for o in rows:
        o.status = "expired"
    return len(rows)


def purge_bookkeeping(db: Session, at: datetime) -> dict[str, int]:
    events = db.execute(delete(StripeEvent).where(StripeEvent.received_at < at - EVENT_KEEP))
    keys = db.execute(delete(IdempotencyKey).where(IdempotencyKey.expires_at < at))
    return {"stripe_events": events.rowcount or 0,  # type: ignore[attr-defined]
            "idempotency_keys": keys.rowcount or 0}  # type: ignore[attr-defined]


def remind_ending(db: Session, mailer: EmailSender, settings: Settings,
                  at: datetime) -> int:
    """Email the guardian once at each of REMIND_DAYS before a paid pass ends. The window is a
    day wide, so a nightly run sends each reminder once."""
    sent = 0
    for days in REMIND_DAYS:
        lo, hi = at + timedelta(days=days - 1), at + timedelta(days=days)
        grants = db.scalars(select(Grant).where(
            Grant.revoked_at.is_(None), Grant.source == "payment",
            Grant.ends_at > lo, Grant.ends_at <= hi))
        for g in grants:
            profile = db.get(StudentProfile, g.student_profile_id)
            owner = db.get(User, (profile.guardian_user_id or profile.login_user_id)
                           ) if profile else None
            if owner is None or g.ends_at is None:
                continue
            if notify.send(mailer, settings, owner.email, "plan_ending_soon",
                           name=profile.nickname if profile else "", plan=g.package_name,
                           ends=notify.day(g.ends_at), days_left=days):
                sent += 1
    return sent


def run(db: Session, mailer: EmailSender, settings: Settings, at: datetime) -> dict[str, Any]:
    return {"orders_expired": expire_stale_orders(db, at),
            "bookkeeping_deleted": purge_bookkeeping(db, at),
            "ending_reminders_sent": remind_ending(db, mailer, settings, at)}
