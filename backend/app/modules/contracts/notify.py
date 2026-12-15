"""contracts.notify: sending a notification to one person (B5 implements; everyone calls).

The notifier, not the caller, honours wellbeing rules: quiet hours (`wellbeing.quiet_hours_*`),
daily digests and the recipient's language. So callers never check the clock themselves.

- `template_key` is "<stream>.<event>" (e.g. "b3.assignment_set"); its wording lives in
  web/messages and the B5 templates, in Arabic and English. `data` holds ids, counts and short
  labels for the template, never free text written by a pupil and never secrets (invariant 8).
- `urgency`: ROUTINE may be held for the digest; TIMELY is delivered at the next allowed time;
  URGENT (a closure, a safety matter) goes through quiet hours. Do not use URGENT for anything a
  family can read tomorrow morning.
- `dedupe_key`: the same key for the same recipient sends once (invariant 6).
"""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

from app.modules.contracts._binding import Slot

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

DataValue = str | int | float | bool | None


class Urgency(StrEnum):
    ROUTINE = "routine"
    TIMELY = "timely"
    URGENT = "urgent"


@dataclass(frozen=True)
class NotificationReceipt:
    id: uuid.UUID | None  # None when nothing was stored (not yet bound, or deduplicated)
    deliver_after: datetime | None  # when quiet hours or the digest hold it
    digested: bool = False
    duplicate: bool = False


class Notifier(Protocol):
    def send(self, recipient: uuid.UUID, template_key: str, data: Mapping[str, DataValue],
             urgency: Urgency = Urgency.ROUTINE, *, dedupe_key: str | None = None,
             organisation_id: uuid.UUID | None = None) -> NotificationReceipt:
        """`recipient` is an identity user id. Joins the caller's transaction."""
        ...


class NotifierFactory(Protocol):
    def __call__(self, db: "Session") -> Notifier: ...


class _NotYetBound:
    """Before B5 merges, notifications are accepted and dropped (nothing is deployed from the
    2031 branch before B5 lands). `app.modules.contracts.unbound()` lists this so a production
    start can refuse to run without the real notifier."""

    def __init__(self, db: "Session") -> None:
        self.db = db

    def send(self, recipient: uuid.UUID, template_key: str, data: Mapping[str, DataValue],
             urgency: Urgency = Urgency.ROUTINE, *, dedupe_key: str | None = None,
             organisation_id: uuid.UUID | None = None) -> NotificationReceipt:
        return NotificationReceipt(id=None, deliver_after=None)


NOTIFIER: Slot[NotifierFactory] = Slot("notify")
NOTIFIER.bind(_NotYetBound)


def notifier(db: "Session") -> Notifier:
    return NOTIFIER.get()(db)
