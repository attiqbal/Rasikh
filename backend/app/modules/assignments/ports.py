"""What B3 (assignments, gradebook, retrieval) needs from other modules, as interfaces. It never
reads their tables.

- `Directory`: WS3's schools service (memberships, classes, rosters, parent links, a pupil's
  classes), adapted by `SchoolsB3Directory`.
- `Standards`: subjects and codes of WS2 standards, adapted by `SqlB3Standards`.
- B0's shared contracts (`app.modules.contracts`: files, standards_tags, evidence, notify,
  privacy) are called directly; tests use the fakes in `contracts.testing`.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts._binding import Slot
from app.modules.contracts.standards_tags import StandardTag
from app.modules.learner_intelligence.ports import Directory as ProfileDirectory
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.schools.models import Pupil
from app.modules.schools.service import SchoolClass, Schools
from app.modules.standards.service import SqlStandardsService


class Directory(ProfileDirectory, Protocol):
    def classes_of_pupil(self, pupil_id: UUID) -> Sequence[SchoolClass]: ...
    def teachers_of(self, class_id: UUID) -> Sequence[UUID]: ...
    def user_ids_of_pupils(self, pupil_ids: Iterable[UUID]) -> dict[UUID, UUID]: ...


class SchoolsB3Directory(SchoolsProfileDirectory):
    """`Directory` over WS3's schools service."""

    def __init__(self, schools: Schools) -> None:
        super().__init__(schools)

    def classes_of_pupil(self, pupil_id: UUID) -> Sequence[SchoolClass]:
        return self.schools.classes_of_pupil(pupil_id)

    def teachers_of(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.teachers_of(class_id)

    def user_ids_of_pupils(self, pupil_ids: Iterable[UUID]) -> dict[UUID, UUID]:
        """Pupil row id -> their sign-in user id, for notifications (B5's notifier takes user
        ids). WS3 has no public method for this yet, so the adapter reads the pupil rows."""
        ids = list(set(pupil_ids))
        if not ids:
            return {}
        rows = self.schools.db.execute(select(Pupil.id, Pupil.user_id).where(Pupil.id.in_(ids)))
        return {pid: uid for pid, uid in rows}


class Standards(Protocol):
    def subjects_of(self, standard_ids: Sequence[UUID]) -> dict[UUID, str]: ...
    def tags_of(self, standard_ids: Iterable[UUID]) -> dict[UUID, StandardTag]: ...
    def practice_items(self, standard_id: UUID, scopes: Sequence[UUID] = ()
                       ) -> Sequence[UUID]: ...
    def competencies(self, standard_id: UUID) -> Sequence[str]: ...
    def competency_names(self) -> dict[str, tuple[str, str]]: ...


class SqlB3Standards:
    """`Standards` over WS2's standards service."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def subjects_of(self, standard_ids: Sequence[UUID]) -> dict[UUID, str]:
        return self.standards.subjects_of(standard_ids)

    def tags_of(self, standard_ids: Iterable[UUID]) -> dict[UUID, StandardTag]:
        return {s.id: StandardTag(s.framework_id, s.code)
                for s in self.standards.by_ids(standard_ids)}

    def practice_items(self, standard_id: UUID, scopes: Sequence[UUID] = ()) -> Sequence[UUID]:
        return self.standards.items_for_standard(standard_id, scopes=scopes)

    def competencies(self, standard_id: UUID) -> Sequence[str]:
        return self.standards.competencies(standard_id)

    def competency_names(self) -> dict[str, tuple[str, str]]:
        return self.standards.competency_names()


# ---- reading photographed or handwritten work (B9 binds a model-backed reader) --------------

@dataclass(frozen=True)
class ReadText:
    text: str
    method: str  # the versioned reader, e.g. "ocr-v1:<model>"


class HandwritingReader(Protocol):
    def read(self, db: Session, *, organisation_id: UUID, file_id: UUID, content_type: str,
             language_hint: str | None) -> ReadText | None: ...


class _NoReader:
    def read(self, db: Session, *, organisation_id: UUID, file_id: UUID, content_type: str,
             language_hint: str | None) -> ReadText | None:
        return None


READER: Slot[HandwritingReader] = Slot("b3.handwriting_reader")
READER.bind(_NoReader())
