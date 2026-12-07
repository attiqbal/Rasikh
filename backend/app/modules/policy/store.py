"""Storage and audit interface. WS3 implements `SettingStore` in the schools module (migration
r0002: setting values, locks and audit). Every change is audited: who, when, old and new."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.policy.registry import Value
from app.modules.policy.resolve import SettingRecord
from app.modules.tenancy.scopes import Level


@dataclass(frozen=True)
class ScopeChain:
    """The places above and including one scope, e.g. a class and its school, region and nation."""

    nation: UUID | None = None
    region: UUID | None = None
    school: UUID | None = None
    klass: UUID | None = None

    def ids(self) -> dict[Level, UUID]:
        pairs = {Level.NATION: self.nation, Level.REGION: self.region,
                 Level.SCHOOL: self.school, Level.CLASS: self.klass}
        return {lvl: sid for lvl, sid in pairs.items() if sid is not None}


@dataclass(frozen=True)
class SettingChange:
    key: str
    level: Level
    scope_id: UUID
    old: SettingRecord | None
    new: SettingRecord | None  # None removes the record (back to inherited)
    actor_id: UUID
    at: datetime  # server time (invariant 5)
    reason: str | None = None


class SettingStore(Protocol):
    def records(self, key: str, chain: ScopeChain) -> Sequence[SettingRecord]:
        """All records for `key` along `chain`, at most one per level."""
        ...

    def write(self, key: str, level: Level, scope_id: UUID, value: Value | None, *, locked: bool,
              actor_id: UUID, reason: str | None = None) -> SettingChange:
        """Validate with `resolve.check_change`, write, and append the audit entry, in one
        transaction. Must be idempotent for a repeated identical write (invariant 6)."""
        ...

    def history(self, key: str, level: Level, scope_id: UUID) -> Sequence[SettingChange]: ...
