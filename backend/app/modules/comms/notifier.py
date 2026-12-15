"""The notifier (contracts.notify, implemented and bound by B5). Other streams call
`contracts.notify.notifier(db).send(...)`; this decides when the person sees it, honouring quiet
hours and digests (quiet-v1), and never sends twice.

Urgency:
- `urgent`: closure and safety only (`URGENT_PREFIXES`). Never held. Anything else asked to be
  urgent is sent as `timely` (a caller cannot buy its way past quiet hours).
- `timely`: delivered now, or when quiet hours end.
- `routine`: for parents, bundled into their daily or weekly digest (`comms.routine_digest`);
  otherwise, and when digests are off, treated as timely.
Who the person is (pupil, parent or staff) and which school's settings apply come from WS3: the
named organisation, else the person's only school. A person with no place in that school is
refused (a notification never leaks to someone outside it).
Pupils' quiet hours are WS0's `wellbeing.quiet_hours_*`; adults' are `comms.adult_quiet_hours_*`.

Notification data carries ids and short labels only (DATA_MAX_CHARS per value); message text and
anything about a child beyond a first name never goes into a notification.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.comms import quiet
from app.modules.comms.models import Digest, Notification
from app.modules.comms.ports import People
from app.modules.contracts.notify import DataValue, NotificationReceipt, Urgency
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.store import DbSettingStore
from app.modules.tenancy.memberships import Role

AUDIENCES = ("parent", "staff", "pupil")
STAFF_ROLES = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN, Role.WELFARE_TEAM)
URGENT_PREFIXES = ("closure.", "safety.")
DATA_MAX_CHARS = 120
DATA_MAX_KEYS = 12


class NotifyRefused(ValueError):
    pass


@dataclass(frozen=True)
class Recipient:
    user_id: UUID
    organisation_id: UUID
    audience: str  # parent, staff or pupil


class Channel(Protocol):
    """A way out of Rasikh besides the in-app inbox (email, push). None is wired yet: the inbox
    is the channel. A channel receives ids, never message text."""

    def deliver(self, recipient_id: UUID, notification_ids: Sequence[UUID]) -> None: ...


class PeopleLike(Protocol):
    def memberships_for(self, person_id: UUID) -> Sequence[Any]: ...
    def pupil(self, user_id: UUID) -> tuple[UUID, UUID] | None: ...
    def school_chain(self, organisation_id: UUID) -> ScopeChain: ...


def _now() -> datetime:
    return datetime.now(UTC)


def _clean(data: Mapping[str, DataValue]) -> dict[str, Any]:
    if len(data) > DATA_MAX_KEYS:
        raise NotifyRefused("too much data in a notification")
    out: dict[str, Any] = {}
    for k, v in data.items():
        if isinstance(v, bool | int | float) or v is None:
            out[k] = v
        elif isinstance(v, UUID):
            out[k] = str(v)
        elif isinstance(v, str):
            if len(v) > DATA_MAX_CHARS:
                raise NotifyRefused(f"notification data {k!r} is too long: ids and labels only")
            out[k] = v
        else:
            raise NotifyRefused(f"notification data {k!r} must be an id, label or number")
    return out


@dataclass
class SqlNotifier:
    db: Session
    people: PeopleLike | None = None
    settings_store: SettingStore | None = None
    clock: Callable[[], datetime] = _now
    channels: list[Channel] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.people is None:
            self.people = People(self.db)
        if self.settings_store is None:
            self.settings_store = DbSettingStore(self.db)

    @property
    def _people(self) -> PeopleLike:
        return self.people if self.people is not None else People(self.db)

    @property
    def _store(self) -> SettingStore:
        return (self.settings_store if self.settings_store is not None
                else DbSettingStore(self.db))

    def setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        REGISTRY.get(key)
        return resolve(key, self._store.records(key, chain)).value

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self.setting(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def quiet_rule(self, organisation_id: UUID, audience: str) -> tuple[int, int, bool]:
        """(start hour, end hour, weekend quiet) for this school and audience."""
        chain = self._people.school_chain(organisation_id)
        weekend = self.setting("comms.quiet_weekend", chain) is True
        if audience == "pupil":
            return (self._int("wellbeing.quiet_hours_start", chain),
                    self._int("wellbeing.quiet_hours_end", chain), weekend)
        return (self._int("comms.adult_quiet_hours_start", chain),
                self._int("comms.adult_quiet_hours_end", chain), weekend)

    def deliver_time(self, organisation_id: UUID, audience: str, now: datetime) -> datetime:
        start, end, weekend = self.quiet_rule(organisation_id, audience)
        return quiet.next_allowed(now, start, end, weekend)

    def recipient(self, user_id: UUID, organisation_id: UUID | None) -> Recipient:
        """Who `user_id` is in the school: a pupil, a parent or staff. Refused when they have no
        place there (or, with no school named, when they belong to more than one)."""
        pupil = self._people.pupil(user_id)
        if pupil is not None and organisation_id in (None, pupil[1]):
            return Recipient(user_id, pupil[1], "pupil")
        ms = [m for m in self._people.memberships_for(user_id)
              if organisation_id is None or m.organisation_id == organisation_id]
        orgs = {m.organisation_id for m in ms}
        if len(orgs) != 1:
            raise NotifyRefused("name the recipient's school" if orgs else "not in this school")
        org = orgs.pop()
        audience = "staff" if any(m.role in STAFF_ROLES for m in ms) else (
            "parent" if any(m.role is Role.PARENT for m in ms) else None)
        if audience is None:
            raise NotifyRefused("not a parent or staff member of this school")
        return Recipient(user_id, org, audience)

    def send(self, recipient: UUID, template_key: str, data: Mapping[str, DataValue],
             urgency: Urgency = Urgency.ROUTINE, *, dedupe_key: str | None = None,
             organisation_id: UUID | None = None) -> NotificationReceipt:
        """contracts.notify.Notifier.send. Idempotent on (recipient, dedupe_key)."""
        n, duplicate = self.queue(self.recipient(recipient, organisation_id), template_key,
                                  data, Urgency(urgency), dedupe_key=dedupe_key)
        return NotificationReceipt(n.id, n.deliver_at if n.status == "pending" else None,
                                   digested=n.digest_period is not None, duplicate=duplicate)

    def queue(self, recipient: Recipient, template_key: str, data: Mapping[str, DataValue],
              urgency: Urgency, *, dedupe_key: str | None = None
              ) -> tuple[Notification, bool]:
        if recipient.audience not in AUDIENCES:
            raise NotifyRefused(f"unknown audience {recipient.audience}")
        if not template_key or len(template_key) > 64:
            raise NotifyRefused("template key")
        if urgency is Urgency.URGENT and not template_key.startswith(URGENT_PREFIXES):
            urgency = Urgency.TIMELY
        clean = _clean(data)
        now = self.clock()
        key = (dedupe_key or f"{template_key}:{sorted(clean.items())}")[:128]
        existing = self.db.scalar(select(Notification).where(
            Notification.recipient_id == recipient.user_id, Notification.dedupe_key == key))
        if existing is not None:
            return existing, True
        chain = self._people.school_chain(recipient.organisation_id)
        start, end, weekend = self.quiet_rule(recipient.organisation_id, recipient.audience)
        period: str | None = None
        if urgency is Urgency.URGENT:
            deliver_at = now
        elif urgency is Urgency.ROUTINE and recipient.audience == "parent" and (
                (p := str(self.setting("comms.routine_digest", chain))) != "off"):
            period = p
            deliver_at = quiet.digest_slot(now, p, start, end, weekend)
        else:
            deliver_at = quiet.next_allowed(now, start, end, weekend)
        n = Notification(organisation_id=recipient.organisation_id,
                         recipient_id=recipient.user_id, audience=recipient.audience,
                         template_key=template_key, data=clean, urgency=urgency.value,
                         dedupe_key=key, status="pending", deliver_at=deliver_at,
                         digest_period=period, method_version=quiet.METHOD_VERSION)
        self.db.add(n)
        self.db.flush()
        if deliver_at <= now:
            self._deliver([n], now)
        return n, False

    def _deliver(self, rows: Sequence[Notification], now: datetime) -> None:
        for r in rows:
            r.status, r.delivered_at = "delivered", now
        self.db.flush()
        by_person: dict[UUID, list[UUID]] = {}
        for r in rows:
            by_person.setdefault(r.recipient_id, []).append(r.id)
        for person, ids in by_person.items():
            for ch in self.channels:
                ch.deliver(person, ids)

    def deliver_due(self) -> dict[str, int]:
        """The scheduled run: deliver everything whose time has come, bundling digest items into
        one digest per person and slot. Safe to run again (delivered rows are skipped)."""
        now = self.clock()
        due = list(self.db.scalars(select(Notification).where(
            Notification.status == "pending", Notification.deliver_at <= now)
            .order_by(Notification.deliver_at, Notification.id).with_for_update(skip_locked=True)))
        digests = 0
        groups: dict[tuple[UUID, str, datetime], list[Notification]] = {}
        for n in due:
            if n.digest_period:
                groups.setdefault((n.recipient_id, n.digest_period, n.deliver_at), []).append(n)
        for (person, period, slot), items in groups.items():
            d = Digest(organisation_id=items[0].organisation_id, recipient_id=person,
                       period=period, slot_at=slot, item_count=len(items))
            self.db.add(d)
            self.db.flush()
            for n in items:
                n.digest_id = d.id
            digests += 1
        self._deliver(due, now)
        return {"delivered": len(due), "digests": digests}

    # ---- the person's inbox ----------------------------------------------------------------

    def inbox(self, user_id: UUID, limit: int = 50) -> list[dict[str, Any]]:
        now = self.clock()
        rows = self.db.scalars(select(Notification).where(
            Notification.recipient_id == user_id, Notification.status == "delivered",
            Notification.deliver_at <= now)
            .order_by(Notification.deliver_at.desc(), Notification.id).limit(limit))
        return [notification_json(n) for n in rows]

    def unread(self, user_id: UUID) -> int:
        now = self.clock()
        return int(self.db.scalar(select(func.count()).select_from(Notification).where(
            Notification.recipient_id == user_id, Notification.status == "delivered",
            Notification.deliver_at <= now, Notification.read_at.is_(None))) or 0)

    def mark_read(self, user_id: UUID, notification_id: UUID) -> None:
        n = self.db.scalar(select(Notification).where(
            Notification.id == notification_id, Notification.recipient_id == user_id,
            Notification.status == "delivered"))
        if n is None:
            raise LookupError("notification")
        if n.read_at is None:
            n.read_at = self.clock()
            self.db.flush()

    def cancel(self, dedupe_prefix: str) -> int:
        """Withdraw pending notifications whose key starts with `dedupe_prefix` (for example
        when a notice is withdrawn before quiet hours end)."""
        rows = list(self.db.scalars(select(Notification).where(
            Notification.status == "pending", Notification.dedupe_key.startswith(dedupe_prefix))))
        for r in rows:
            r.status = "cancelled"
        self.db.flush()
        return len(rows)


def notification_json(n: Notification) -> dict[str, Any]:
    return {"id": str(n.id), "template": n.template_key, "data": n.data, "urgency": n.urgency,
            "at": n.deliver_at.isoformat(), "read": n.read_at is not None,
            "digest_id": str(n.digest_id) if n.digest_id else None}


def bind() -> None:
    """Make B5's notifier the one every stream gets from contracts.notify (called at import of
    the comms package)."""
    from app.modules.contracts import notify

    notify.NOTIFIER.bind(SqlNotifier)
