"""What the national view needs from other modules, as interfaces. `SchoolsNationalDirectory`
implements `NationalDirectory` over the schools module; rule tests use an in-memory fake. The
national module never reads other modules' tables except WS5's snapshot cells through
`inputs.py`."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.modules.policy.resolve import SettingRecord
from app.modules.policy.store import ScopeChain
from app.modules.schools.service import Organisation, Schools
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


class SchoolsNationalDirectory:
    """`NationalDirectory` over the schools module. Internal reads: the national service
    authorises each call itself from memberships."""

    def __init__(self, schools: Schools) -> None:
        self.schools = schools

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]:
        return self.schools.directory.memberships_for(person_id)

    def schools_in(self, nation_id: UUID) -> Sequence[Organisation]:
        return self.schools.schools_in_nation(nation_id)

    def organisation(self, organisation_id: UUID) -> Organisation | None:
        return self.schools.organisation(organisation_id)

    def nation_of(self, organisation_id: UUID) -> UUID | None:
        org = self.schools.organisation(organisation_id)
        return org.nation_id if org else None

    def authority_names(self, ids: Iterable[UUID]) -> dict[UUID, Names]:
        return {k: Names(en, ar) for k, (en, ar) in self.schools.authority_names(ids).items()}

    def school_names(self, ids: Iterable[UUID]) -> dict[UUID, Names]:
        orgs = (self.schools.organisation(i) for i in set(ids))
        return {o.id: Names(o.name, o.name_ar or o.name) for o in orgs if o is not None}


class SettingsRecords(Protocol):
    def records(self, key: str, chain: ScopeChain) -> Sequence[SettingRecord]: ...


class NoDirectory:
    """Nobody holds a role and there are no schools: for making the synthetic demo offline."""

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
