"""What the learner profile needs from other modules, as interfaces. It never reads their tables.

- `Directory`: WS3's schools service (memberships, classes, rosters, parent links), adapted by
  `SchoolsProfileDirectory`.
- `StandardsInfo`: prerequisites, weights and dependents from WS2, adapted below.
- The learning loop (WS4) is used through `LearningLoopService`'s public methods.
"""

from collections.abc import Iterable, Sequence
from typing import Any, Protocol
from uuid import UUID

from app.modules.learning_loop.ports import Directory as LoopDirectory
from app.modules.learning_loop.ports import SchoolsDirectory
from app.modules.schools.service import SchoolClass, Schools
from app.modules.standards.service import SqlStandardsService


class Directory(LoopDirectory, Protocol):
    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]: ...
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...


class SchoolsProfileDirectory(SchoolsDirectory):
    """`Directory` over WS3's schools service: the loop's directory plus the grade's classes and
    verified parent links (the school creates them; parents cannot link themselves)."""

    def __init__(self, schools: Schools) -> None:
        super().__init__(schools)

    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]:
        return self.schools.classes(organisation_id)

    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool:
        return any(c.id == pupil_id for c in self.schools.children_of(parent_id))


class TeacherEvidence(Protocol):
    """Reported evidence (supervised, oral, teacher marks, projects) for the profile: B7's
    `EvidenceService`. Optional: without it the profile shows study aids only."""

    def profile_entries(self, org: UUID, class_id: UUID, pupil_id: UUID, subject: str,
                        audience: str) -> list[dict[str, Any]] | None: ...

    def class_profile_evidence(self, actor_id: UUID, class_id: UUID, subject: str
                               ) -> dict[str, list[dict[str, Any]]]: ...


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
