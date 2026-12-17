"""What the pathways need from other modules, as interfaces, with the real implementations.

- Directory: WS3's classes, rosters, staff and parent links (B3's directory).
- RouteStandards: WS2's standards, frameworks and prerequisite links.
- EvidenceRecord: the continuous assessment record (B7's evidence events from every stream).
- Materials: lessons released to the pupil, per standard (B2).
"""

from collections.abc import Iterable, Sequence
from datetime import date
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.assignments.ports import Directory, SchoolsB3Directory
from app.modules.contracts.evidence import EvidenceEvent
from app.modules.evidence_pack import sink as evidence_sink
from app.modules.lessons.service import LessonsService
from app.modules.standards.service import Framework, SqlStandardsService, Standard

__all__ = ["Directory", "SchoolsB3Directory", "RouteStandards", "SqlRouteStandards",
           "EvidenceRecord", "SinkEvidenceRecord", "Materials", "LessonMaterials",
           "NoMaterials"]


class RouteStandards(Protocol):
    def frameworks_for(self, subject: str) -> Sequence[Framework]: ...
    def standards_for(self, framework_id: UUID, grade: int) -> Sequence[Standard]: ...
    def prerequisites(self, standard_id: UUID) -> Sequence[Standard]: ...
    def by_ids(self, standard_ids: Iterable[UUID]) -> Sequence[Standard]: ...
    def standard(self, framework_id: UUID, code: str) -> Standard | None: ...
    def labels(self, ids: Iterable[UUID]) -> dict[str, dict[str, Any]]: ...
    def competencies(self, standard_id: UUID) -> Sequence[str]: ...
    def subjects_of(self, standard_ids: Iterable[UUID]) -> dict[UUID, str]: ...
    def items_for_standard(self, standard_id: UUID) -> Sequence[UUID]: ...


class SqlRouteStandards:
    def __init__(self, standards: SqlStandardsService) -> None:
        self.s = standards

    def frameworks_for(self, subject: str) -> Sequence[Framework]:
        return self.s.frameworks_for(subject)

    def standards_for(self, framework_id: UUID, grade: int) -> Sequence[Standard]:
        return self.s.standards_for(framework_id, grade)

    def prerequisites(self, standard_id: UUID) -> Sequence[Standard]:
        return self.s.prerequisites(standard_id)

    def by_ids(self, standard_ids: Iterable[UUID]) -> Sequence[Standard]:
        return self.s.by_ids(standard_ids)

    def standard(self, framework_id: UUID, code: str) -> Standard | None:
        return self.s.standard(framework_id, code)

    def labels(self, ids: Iterable[UUID]) -> dict[str, dict[str, Any]]:
        return self.s.labels(ids)

    def competencies(self, standard_id: UUID) -> Sequence[str]:
        return self.s.competencies(standard_id)

    def subjects_of(self, standard_ids: Iterable[UUID]) -> dict[UUID, str]:
        return self.s.subjects_of(standard_ids)

    def items_for_standard(self, standard_id: UUID) -> Sequence[UUID]:
        return self.s.items_for_standard(standard_id)


class EvidenceRecord(Protocol):
    def events(self, db: Session, organisation_id: UUID,
               pupil_ids: Iterable[UUID]) -> Sequence[EvidenceEvent]: ...
    def retract(self, db: Session, origin_kind: str, origin_ids: Iterable[UUID]) -> int: ...


class SinkEvidenceRecord:
    """B7's stored evidence events (every stream hands its evidence to B7's sink)."""

    def events(self, db: Session, organisation_id: UUID,
               pupil_ids: Iterable[UUID]) -> Sequence[EvidenceEvent]:
        return evidence_sink.events_for(db, organisation_id, pupil_ids)

    def retract(self, db: Session, origin_kind: str, origin_ids: Iterable[UUID]) -> int:
        return evidence_sink.retract(db, origin_kind, origin_ids)


class Materials(Protocol):
    def for_pupil(self, pupil_id: UUID, class_id: UUID,
                  today: date) -> dict[UUID, list[dict[str, Any]]]: ...


class LessonMaterials:
    def __init__(self, lessons: LessonsService) -> None:
        self.lessons = lessons

    def for_pupil(self, pupil_id: UUID, class_id: UUID,
                  today: date) -> dict[UUID, list[dict[str, Any]]]:
        return self.lessons.pupil_lessons_by_standard(pupil_id, class_id, today)


class NoMaterials:
    def for_pupil(self, pupil_id: UUID, class_id: UUID,
                  today: date) -> dict[UUID, list[dict[str, Any]]]:
        return {}
