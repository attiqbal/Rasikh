"""What the learner profile needs from other modules, as interfaces. It never reads their tables.

- `Directory`: WS3's schools service (memberships, classes, rosters, parent links). Tests use an
  in-memory fake until WS3 lands, as WS4 does.
- `StandardsInfo`: prerequisites, weights and dependents from WS2, adapted below.
- The learning loop (WS4) is used through `LearningLoopService`'s public methods.
"""

from collections.abc import Iterable, Sequence
from typing import Protocol
from uuid import UUID

from app.modules.learning_loop.ports import Directory as LoopDirectory
from app.modules.schools.service import SchoolClass
from app.modules.standards.service import SqlStandardsService


class Directory(LoopDirectory, Protocol):
    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]: ...
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...


class StandardsInfo(Protocol):
    def prerequisites(self, standard_id: UUID) -> Sequence[UUID]: ...
    def weights(self, standard_ids: Iterable[UUID]) -> dict[UUID, float | None]: ...
    def dependents(self, standard_ids: Iterable[UUID]) -> dict[UUID, int]: ...


class SqlStandardsInfo:
    """`StandardsInfo` over WS2's standards service. Weights and prerequisite links are
    Rasikh-derived (`unofficial_mapping`) until a partner confirms them."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def prerequisites(self, standard_id: UUID) -> Sequence[UUID]:
        return [s.id for s in self.standards.prerequisites(standard_id)]

    def weights(self, standard_ids: Iterable[UUID]) -> dict[UUID, float | None]:
        return {s.id: s.weight for s in self.standards.by_ids(standard_ids)}

    def dependents(self, standard_ids: Iterable[UUID]) -> dict[UUID, int]:
        return self.standards.dependents_count(standard_ids)
