"""Database implementation of policy.store.SettingStore (WS3, migration r0002).

Every write is checked with `policy.resolve.check_change` against the levels above, and written
together with its audit entry in one transaction. A repeated identical write changes nothing and
adds no audit entry (invariant 6).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import (
    ChangeRefused,
    Resolved,
    SettingRecord,
    check_change,
    resolve,
)
from app.modules.policy.stamp import EffectiveSettings, effective
from app.modules.policy.store import ScopeChain, SettingChange
from app.modules.schools.models import (
    Authority,
    Organisation,
    SchoolClass,
    SettingAudit,
    SettingValue,
)
from app.modules.tenancy.scopes import Level

loader.load()


class UnknownScope(LookupError):
    pass


def chain_for(db: Session, level: Level, scope_id: UUID) -> ScopeChain:
    """The places above and including (`level`, `scope_id`)."""
    if level is Level.CLASS:
        klass = db.get(SchoolClass, scope_id)
        if klass is None:
            raise UnknownScope(scope_id)
        school = chain_for(db, Level.SCHOOL, klass.organisation_id)
        return ScopeChain(school.nation, school.region, school.school, klass.id)
    if level is Level.SCHOOL:
        org = db.get(Organisation, scope_id)
        if org is None:
            raise UnknownScope(scope_id)
        return ScopeChain(org.nation_id, org.region_id, org.id)
    auth = db.get(Authority, scope_id)
    if auth is None or auth.level != level:
        raise UnknownScope(scope_id)
    if level is Level.REGION:
        return ScopeChain(auth.parent_id, auth.id)
    if level is Level.NATION:
        return ScopeChain(auth.id)
    raise UnknownScope(scope_id)


def _record(row: SettingValue) -> SettingRecord:
    return SettingRecord(
        level=Level(row.level), scope_id=row.scope_id,
        value=None if row.value is None else row.value["v"], locked=row.locked,
        minimum=row.minimum, maximum=row.maximum,
        choices=None if row.choices is None else tuple(row.choices))


def _as_json(r: SettingRecord | None) -> dict[str, Any] | None:
    if r is None:
        return None
    return {"value": r.value, "locked": r.locked, "minimum": r.minimum, "maximum": r.maximum,
            "choices": None if r.choices is None else list(r.choices)}


def _from_json(level: int, scope_id: UUID, raw: dict[str, Any] | None) -> SettingRecord | None:
    if raw is None:
        return None
    return SettingRecord(Level(level), scope_id, raw["value"], raw["locked"], raw["minimum"],
                         raw["maximum"], None if raw["choices"] is None else tuple(raw["choices"]))


class DbSettingStore:
    """policy.store.SettingStore over the schools_setting_* tables."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def records(self, key: str, chain: ScopeChain) -> Sequence[SettingRecord]:
        ids = chain.ids()
        if not ids:
            return []
        rows = self.db.scalars(select(SettingValue).where(
            SettingValue.key == key, SettingValue.scope_id.in_(list(ids.values()))))
        return [_record(r) for r in rows if ids.get(Level(r.level)) == r.scope_id]

    def resolve(self, key: str, chain: ScopeChain) -> Resolved:
        d = REGISTRY.get(key)
        others = {d.requires: self.records(d.requires, chain)} if d.requires else None
        return resolve(key, self.records(key, chain), others=others)

    def resolve_all(self, chain: ScopeChain) -> list[Resolved]:
        return [self.resolve(d.key, chain) for d in REGISTRY]

    def effective(self, chain: ScopeChain) -> EffectiveSettings:
        """The record a report stores so it can always be explained later."""
        return effective(self.resolve_all(chain))

    def write(self, key: str, level: Level, scope_id: UUID, value: Value | None, *, locked: bool,
              actor_id: UUID, reason: str | None = None, minimum: int | None = None,
              maximum: int | None = None,
              choices: tuple[Value, ...] | None = None) -> SettingChange:
        d = REGISTRY.get(key)
        if locked and not d.lockable:
            raise ChangeRefused(f"{key} cannot be locked")
        if (minimum is not None or maximum is not None) and (
                d.type is not int or d.choices is not None):
            raise ChangeRefused(f"{key} has no numeric range to narrow")
        for bound in (minimum, maximum):
            if bound is not None:
                try:
                    d.check_value(bound)
                except ValueError as e:
                    raise ChangeRefused(str(e)) from e
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ChangeRefused("the minimum is above the maximum")
        if choices is not None:
            if d.choices is None or not choices or any(c not in d.choices for c in choices):
                raise ChangeRefused(f"{key}: choices must be some of {d.choices}")
        if level is Level.CLASS and locked:
            raise ChangeRefused("nothing sits below a class, so a class cannot lock a setting")
        chain = chain_for(self.db, level, scope_id)
        check_change(key, level, value, self.records(key, chain))

        row = self.db.scalar(select(SettingValue).where(
            SettingValue.key == key, SettingValue.level == int(level),
            SettingValue.scope_id == scope_id).with_for_update())
        old = None if row is None else _record(row)
        empty = value is None and not locked and minimum is None and maximum is None \
            and choices is None
        new = None if empty else SettingRecord(level, scope_id, value, locked, minimum, maximum,
                                               choices)
        at = datetime.now(UTC)
        change = SettingChange(key, level, scope_id, old, new, actor_id, at, reason)
        if old == new:
            return change  # idempotent: nothing to write or audit
        if new is None and row is not None:
            self.db.delete(row)
        elif row is None:
            if new is None:  # pragma: no cover - old == new above
                return change
            self.db.add(SettingValue(
                key=key, level=int(level), scope_id=scope_id,
                value=None if value is None else {"v": value}, locked=locked, minimum=minimum,
                maximum=maximum, choices=None if choices is None else list(choices),
                updated_by=actor_id))
        else:
            row.value = None if value is None else {"v": value}
            row.locked, row.minimum, row.maximum = locked, minimum, maximum
            row.choices = None if choices is None else list(choices)
            row.updated_by, row.updated_at = actor_id, at
        self.db.add(SettingAudit(key=key, level=int(level), scope_id=scope_id, old=_as_json(old),
                                 new=_as_json(new), actor_id=actor_id, reason=reason))
        self.db.flush()
        return change

    def history(self, key: str, level: Level, scope_id: UUID) -> Sequence[SettingChange]:
        rows = self.db.scalars(select(SettingAudit).where(
            SettingAudit.key == key, SettingAudit.level == int(level),
            SettingAudit.scope_id == scope_id).order_by(SettingAudit.id))
        return [SettingChange(r.key, Level(r.level), r.scope_id,
                              _from_json(r.level, r.scope_id, r.old),
                              _from_json(r.level, r.scope_id, r.new), r.actor_id, r.at, r.reason)
                for r in rows]
