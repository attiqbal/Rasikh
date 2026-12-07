"""What readiness needs from other modules, as interfaces. It never reads their tables.

- `Directory`: WS3's schools service (memberships, classes, rosters, parent links), adapted by
  `SchoolsReadinessDirectory`.
- `StandardsScope`: the standards of one subject, grade and track, adapted from WS2 below.
- The learning loop (WS4) is used through `LearningLoopService.check_results_for`, which returns
  supervised check results only.
"""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from app.modules.learning_loop.ports import Directory as LoopDirectory
from app.modules.learning_loop.ports import SchoolsDirectory
from app.modules.readiness.method import ScopeStandard
from app.modules.schools.service import Schools
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import SqlStandardsService


class Directory(LoopDirectory, Protocol):
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...


class SchoolsReadinessDirectory(SchoolsDirectory):
    """`Directory` over WS3's schools service: the loop's directory plus verified parent links
    (the school creates them; parents cannot link themselves)."""

    def __init__(self, schools: Schools) -> None:
        super().__init__(schools)

    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool:
        return any(c.id == pupil_id for c in self.schools.children_of(parent_id))


class StandardsScope(Protocol):
    def in_scope(self, framework_code: str, grade: int, stream: str | None
                 ) -> Sequence[ScopeStandard]: ...
    def provenance(self, framework_code: str) -> Provenance | None: ...


class SqlStandardsScope:
    """`StandardsScope` over WS2's standards service. A grade's standards for a track are the
    track's own plus those common to every track (no stream). With no track recorded, only the
    common ones are in scope."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def in_scope(self, framework_code: str, grade: int, stream: str | None
                 ) -> Sequence[ScopeStandard]:
        fw = self.standards.framework(framework_code)
        if fw is None:
            return []
        return [ScopeStandard(s.id, s.code, s.grade, s.weight)
                for s in self.standards.standards_for(fw.id, grade)
                if s.stream is None or s.stream == stream]

    def provenance(self, framework_code: str) -> Provenance | None:
        fw = self.standards.framework(framework_code)
        return fw.provenance if fw else None
