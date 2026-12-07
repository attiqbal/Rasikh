"""What the loop needs from other modules, as interfaces. WS3 (schools) and WS2 (standards)
implement these; tests use in-memory fakes. The loop never reads their tables directly."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from app.modules.policy.store import ScopeChain
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Membership


class Directory(Protocol):
    """Implemented by WS3's schools service (memberships, classes, rosters)."""

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...


class ItemsByStandard(Protocol):
    """Implemented by WS2's standards service: published practice items linked to a standard,
    and prerequisite links (schema from WS2; weights and links are placeholder data)."""

    def practice_items(self, standard_id: UUID) -> Sequence[UUID]: ...
    def prerequisites(self, standard_id: UUID) -> Sequence[UUID]: ...
