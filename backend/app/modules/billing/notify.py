"""Billing emails: receipts, access, refunds, and a note to the owner when a payment needs a hand.

Sending never blocks or undoes a payment: a failed send is logged (without the address) and the
order stands. Each builder lives in core.mail.catalog.
"""

import logging
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.core.email import EmailDeliveryError, EmailSender
from app.core.mail import catalog as mail
from app.modules.identity.models import User

log = logging.getLogger("examutor.billing.mail")


def usd(cents: int) -> str:
    return f"USD {cents / 100:,.2f}"


def day(when: datetime | None) -> str:
    return f"{when:%d %B %Y}".lstrip("0") if when else "no end date"


def send(mailer: EmailSender, settings: Settings, to: str, kind: str, **data: Any) -> bool:
    try:
        mailer.send(mail.build(mail.MailContext.from_settings(settings), kind, to, **data))
    except (EmailDeliveryError, KeyError, TypeError) as exc:
        log.error("billing email %s not sent: %s", kind, type(exc).__name__)
        return False
    return True


def tell_owner(db: Session, mailer: EmailSender, settings: Settings, *, order_ref: str,
               amount_cents: int, reason: str) -> None:
    """Email every admin account (or the support address when there is none)."""
    to = list(db.scalars(select(User.email).where(User.role == "admin", User.status == "active")))
    for address in to or [settings.support_email]:
        send(mailer, settings, address, "order_needs_attention", order_ref=order_ref,
             amount=usd(amount_cents), reason=reason)
