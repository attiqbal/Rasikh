"""What B3 (assignments, gradebook, retrieval) needs from other modules, as interfaces. It never
reads their tables.

- `Directory`: WS3's schools service (memberships, classes, rosters, parent links, a pupil's
  classes), adapted by `SchoolsB3Directory`.
- `Standards`: subjects and codes of WS2 standards, adapted by `SqlB3Standards`.
- B0's shared contracts (`app.modules.contracts`: files, standards_tags, evidence, notify,
  privacy) are called directly; tests use the fakes in `contracts.testing`.
"""

from collections.abc import Iterable, Sequence
from typing import Protocol
from uuid import UUID

from app.modules.contracts.standards_tags import StandardTag
from app.modules.learner_intelligence.ports import Directory as ProfileDirectory
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.schools.service import SchoolClass, Schools
from app.modules.standards.service import SqlStandardsService


class Directory(ProfileDirectory, Protocol):
    def classes_of_pupil(self, pupil_id: UUID) -> Sequence[SchoolClass]: ...
    def teachers_of(self, class_id: UUID) -> Sequence[UUID]: ...


class SchoolsB3Directory(SchoolsProfileDirectory):
    """`Directory` over WS3's schools service."""

    def __init__(self, schools: Schools) -> None:
        super().__init__(schools)

    def classes_of_pupil(self, pupil_id: UUID) -> Sequence[SchoolClass]:
        return self.schools.classes_of_pupil(pupil_id)

    def teachers_of(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.teachers_of(class_id)


class Standards(Protocol):
    def subjects_of(self, standard_ids: Sequence[UUID]) -> dict[UUID, str]: ...
    def tags_of(self, standard_ids: Iterable[UUID]) -> dict[UUID, StandardTag]: ...
    def practice_items(self, standard_id: UUID) -> Sequence[UUID]: ...


class SqlB3Standards:
    """`Standards` over WS2's standards service."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def subjects_of(self, standard_ids: Sequence[UUID]) -> dict[UUID, str]:
        return self.standards.subjects_of(standard_ids)

    def tags_of(self, standard_ids: Iterable[UUID]) -> dict[UUID, StandardTag]:
        return {s.id: StandardTag(s.framework_id, s.code)
                for s in self.standards.by_ids(standard_ids)}

    def practice_items(self, standard_id: UUID) -> Sequence[UUID]:
        return self.standards.items_for_standard(standard_id)
