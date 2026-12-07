"""What the national view needs from other modules, as interfaces. WS3's schools module
implements `NationalDirectory` (tests use an in-memory fake until WS3's adapter is wired, as WS4
and WS5 do). The national module never reads other modules' tables except WS5's snapshot cells
through `inputs.py`."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.modules.policy.resolve import SettingRecord
from app.modules.policy.store import ScopeChain
from app.modules.schools.service import Organisation
from app.modules.tenancy.memberships import Membership


@dataclass(frozen=True)
class Names:
    en: str
    ar: str


class NationalDirectory(Protocol):
    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def schools_in(self, nation_id: UUID) -> Sequence[Organisation]: ...
    def organisation(self, organisation_id: UUID) -> Organisation | None: ...
    def nation_of(self, organisation_id: UUID) -> UUID | None: ...
    def authority_names(self, ids: Iterable[UUID]) -> dict[UUID, Names]: ...
    def school_names(self, ids: Iterable[UUID]) -> dict[UUID, Names]: ...


class SettingsRecords(Protocol):
    def records(self, key: str, chain: ScopeChain) -> Sequence[SettingRecord]: ...


class NoDirectory:
    """Until WS3's adapter is wired: nobody holds an authority role, so only the synthetic demo
    can be opened."""

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]:
        return ()

    def schools_in(self, nation_id: UUID) -> Sequence[Organisation]:
        return ()

    def organisation(self, organisation_id: UUID) -> Organisation | None:
        return None

    def nation_of(self, organisation_id: UUID) -> UUID | None:
        return None

    def authority_names(self, ids: Iterable[UUID]) -> dict[UUID, Names]:
        return {}

    def school_names(self, ids: Iterable[UUID]) -> dict[UUID, Names]:
        return {}


class DefaultSettings:
    """No stored values: every setting resolves to its safe default."""

    def records(self, key: str, chain: ScopeChain) -> Sequence[SettingRecord]:
        return ()
