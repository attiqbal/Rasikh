"""Resolve a setting's effective value for one place (a class, school, region, nation).

Rule: start from the code default; walk from nation down to class. The lowest level that sets a
value wins, unless a higher level has locked the setting or limited its range. A value outside the
range a higher level allows is ignored (and refused when written; see `check_change`).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from uuid import UUID

from app.modules.policy.registry import (
    REGISTRY,
    Registry,
    RegistryError,
    SettingClass,
    SettingDef,
    Value,
)
from app.modules.tenancy.scopes import Level


@dataclass(frozen=True)
class SettingRecord:
    """What one level says about one setting. Any field may be unset."""

    level: Level
    scope_id: UUID
    value: Value | None = None
    locked: bool = False  # levels below may not change it
    minimum: int | None = None  # narrows the range for levels below
    maximum: int | None = None
    choices: tuple[Value, ...] | None = None  # narrows the allowed values for levels below


@dataclass(frozen=True)
class Resolved:
    key: str
    value: Value
    source: Level  # where the winning value came from (PLATFORM = code default)
    locked_at: Level | None  # the highest level that locked it, if any
    minimum: int | None
    maximum: int | None
    choices: tuple[Value, ...] | None
    # True when a measurement setting's value was set below national level: exports must be stamped.
    locally_configured: bool = False
    ignored: tuple[str, ...] = field(default_factory=tuple)  # why lower records were not applied


@dataclass
class _Limits:
    minimum: int | None
    maximum: int | None
    choices: tuple[Value, ...] | None

    def narrow(self, r: SettingRecord) -> None:
        if r.minimum is not None:
            self.minimum = r.minimum if self.minimum is None else max(self.minimum, r.minimum)
        if r.maximum is not None:
            self.maximum = r.maximum if self.maximum is None else min(self.maximum, r.maximum)
        if r.choices is not None:
            self.choices = r.choices if self.choices is None else tuple(
                c for c in self.choices if c in r.choices)

    def allows(self, value: Value) -> bool:
        if self.choices is not None and value not in self.choices:
            return False
        if isinstance(value, int) and not isinstance(value, bool):
            if self.minimum is not None and value < self.minimum:
                return False
            if self.maximum is not None and value > self.maximum:
                return False
        return True


def _ordered(records: Sequence[SettingRecord]) -> list[SettingRecord]:
    levels = [r.level for r in records]
    if len(set(levels)) != len(levels):
        raise RegistryError("one record per level: pass the records of a single scope chain")
    if Level.PLATFORM in levels:
        raise RegistryError("the platform level is the code default")
    return sorted(records, key=lambda r: r.level)


def resolve_def(d: SettingDef, records: Sequence[SettingRecord]) -> Resolved:
    limits = _Limits(d.minimum, d.maximum, d.choices)
    value: Value = d.default
    source = Level.PLATFORM
    locked_at: Level | None = None
    ignored: list[str] = []
    for r in _ordered(records):
        if locked_at is not None:
            ignored.append(f"{r.level.name}: locked at {locked_at.name}")
            continue
        if r.level not in d.levels and (r.value is not None or r.locked):
            ignored.append(f"{r.level.name}: this level may not set {d.key}")
            continue
        if r.value is not None:
            if limits.allows(r.value):
                value, source = r.value, r.level
            else:
                ignored.append(f"{r.level.name}: {r.value!r} is outside the range allowed above")
        limits.narrow(r)
        if r.locked and d.lockable:
            locked_at = r.level
    local = d.setting_class is SettingClass.MEASUREMENT and source > Level.NATION
    return Resolved(d.key, value, source, locked_at, limits.minimum, limits.maximum, limits.choices,
                    local, tuple(ignored))


def resolve(key: str, records: Sequence[SettingRecord], *, registry: Registry = REGISTRY,
            others: Mapping[str, Sequence[SettingRecord]] | None = None) -> Resolved:
    """Resolve `key`. `others` supplies records for any setting this one `requires`."""
    d = registry.get(key)
    out = resolve_def(d, records)
    if d.requires is not None and out.value is True:
        gate_records = (others or {}).get(d.requires, ())
        gate = resolve(d.requires, gate_records, registry=registry, others=others)
        if gate.value is not True:
            return Resolved(key, False, out.source, out.locked_at, out.minimum, out.maximum,
                            out.choices, out.locally_configured,
                            (*out.ignored, f"needs {d.requires} switched on above"))
    return out


class ChangeRefused(ValueError):
    pass


def check_change(key: str, level: Level, value: Value | None, records: Sequence[SettingRecord],
                 *, registry: Registry = REGISTRY) -> None:
    """Raise ChangeRefused unless `level` may set `key` to `value` given the records above it.
    WS3's store calls this before every write; the resolver also ignores bad records, so a value
    that slips past is never applied."""
    d = registry.get(key)
    if level not in d.levels:
        raise ChangeRefused(f"{level.name} may not set {key}")
    if value is not None:
        try:
            d.check_value(value)
        except RegistryError as e:
            raise ChangeRefused(str(e)) from e
    above = [r for r in records if r.level < level]
    limits = _Limits(d.minimum, d.maximum, d.choices)
    for r in _ordered(above):
        if r.locked and d.lockable and r.level in d.levels:
            raise ChangeRefused(f"{key} is locked at {r.level.name}")
        limits.narrow(r)
    if value is not None and not limits.allows(value):
        raise ChangeRefused(f"{value!r} is outside the range allowed above for {key}")
