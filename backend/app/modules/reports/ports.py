"""What reports need from other modules, as interfaces. WS3's schools module implements
`ReportsDirectory` (tests use an in-memory fake until WS3 lands, as WS4 does); `Standards`
adapts WS2's standards service. Reports never read those modules' tables."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.modules.policy.store import ScopeChain
from app.modules.schools.service import Organisation, SchoolClass
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership


class ReportsDirectory(Protocol):
    """Implemented by WS3 (schools): memberships, classes, rosters, teachers, parent links."""

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def organisation(self, organisation_id: UUID) -> Organisation | None: ...
    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...
    def teachers_of(self, class_id: UUID) -> Sequence[UUID]: ...
    def school_chain(self, organisation_id: UUID) -> ScopeChain: ...
    def children_of(self, parent_id: UUID) -> Sequence[UUID]: ...
    def names(self, person_ids: Iterable[UUID]) -> dict[UUID, str]: ...


@dataclass(frozen=True)
class StandardLabel:
    standard_id: UUID
    code: str
    grade: int
    title_ar: str
    title_en: str | None
    framework_code: str
    provenance: Provenance
    text_status: str


class Standards(Protocol):
    def labels(self, ids: Iterable[UUID]) -> dict[UUID, StandardLabel]: ...
    def count_for_grade(self, framework_code: str, grade: int) -> int: ...


class SqlStandards:
    """`Standards` over WS2's standards service."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def labels(self, ids: Iterable[UUID]) -> dict[UUID, StandardLabel]:
        return {sid: StandardLabel(sid, s.code, s.grade, s.title_ar, s.title_en, f.code,
                                   f.provenance, f.text_status)
                for sid, (s, f) in self.standards.standards_by_id(ids).items()}

    def count_for_grade(self, framework_code: str, grade: int) -> int:
        f = self.standards.framework(framework_code)
        return len(self.standards.standards_for(f.id, grade)) if f else 0
