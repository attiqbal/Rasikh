"""What the loop needs from other modules, as interfaces. WS3 (schools) implements `Directory`
(tests use an in-memory fake until it lands); `StandardsItems` adapts WS2's standards service.
The loop never reads their tables directly."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from app.modules.policy.store import ScopeChain
from app.modules.schools.service import SchoolClass
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership


class Directory(Protocol):
    """Implemented by WS3's schools service (memberships, classes, rosters)."""

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...


class ItemsByStandard(Protocol):
    """Published practice items linked to a standard, and its prerequisites. `StandardsItems`
    below implements it over WS2's standards service."""

    def practice_items(self, standard_id: UUID) -> Sequence[UUID]: ...
    def prerequisites(self, standard_id: UUID) -> Sequence[UUID]: ...
    def subjects_of(self, standard_ids: Sequence[UUID]) -> dict[UUID, str]: ...


class StandardsItems:
    """`ItemsByStandard` over WS2's standards service."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def practice_items(self, standard_id: UUID) -> Sequence[UUID]:
        return self.standards.items_for_standard(standard_id)

    def prerequisites(self, standard_id: UUID) -> Sequence[UUID]:
        return [s.id for s in self.standards.prerequisites(standard_id)]

    def subjects_of(self, standard_ids: Sequence[UUID]) -> dict[UUID, str]:
        return self.standards.subjects_of(standard_ids)
