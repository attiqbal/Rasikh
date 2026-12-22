"""What the loop needs from other modules, as interfaces, and adapters over WS3's schools
service (`SchoolsDirectory`) and WS2's standards service (`StandardsItems`). The loop never reads
their tables directly."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from app.modules.policy.store import ScopeChain
from app.modules.schools.service import NotFound as SchoolNotFound
from app.modules.schools.service import SchoolClass, Schools
from app.modules.standards.service import SqlStandardsService, Standard
from app.modules.tenancy.memberships import Membership


class Directory(Protocol):
    """Memberships, classes, rosters (pupil row ids) and scope chains. See SchoolsDirectory."""

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...


class ItemsByStandard(Protocol):
    """Published practice items linked to a standard, and its prerequisites. `StandardsItems`
    below implements it over WS2's standards service."""

    def practice_items(self, standard_id: UUID, scopes: Sequence[UUID] = ()
                       ) -> Sequence[UUID]: ...
    def prerequisites(self, standard_id: UUID) -> Sequence[UUID]: ...
    def subjects_of(self, standard_ids: Sequence[UUID]) -> dict[UUID, str]: ...
    def standards_by_id(self, standard_ids: Sequence[UUID]) -> Sequence[Standard]: ...


class StandardsItems:
    """`ItemsByStandard` over WS2's standards service."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def practice_items(self, standard_id: UUID, scopes: Sequence[UUID] = ()) -> Sequence[UUID]:
        return self.standards.items_for_standard(standard_id, scopes=scopes)

    def prerequisites(self, standard_id: UUID) -> Sequence[UUID]:
        return [s.id for s in self.standards.prerequisites(standard_id)]

    def subjects_of(self, standard_ids: Sequence[UUID]) -> dict[UUID, str]:
        return self.standards.subjects_of(standard_ids)

    def standards_by_id(self, standard_ids: Sequence[UUID]) -> Sequence[Standard]:
        """Code and framework of each standard (to hand evidence on by standard code)."""
        return self.standards.by_ids(standard_ids)


class SchoolsDirectory:
    """`Directory` over WS3's schools service. Internal reads: the loop authorises each call
    itself from memberships and rosters."""

    def __init__(self, schools: Schools) -> None:
        self.schools = schools

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]:
        return self.schools.directory.memberships_for(person_id)

    def school_class(self, class_id: UUID) -> SchoolClass | None:
        try:
            org = self.schools.scope_chain(class_id).school
        except SchoolNotFound:
            return None
        if org is None:
            return None
        return next((c for c in self.schools.classes(org) if c.id == class_id), None)

    def scope_chain(self, class_id: UUID) -> ScopeChain:
        return self.schools.scope_chain(class_id)

    def pupils_in(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.pupils_in(class_id)
