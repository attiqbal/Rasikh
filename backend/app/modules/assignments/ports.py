"""What B3 (assignments, gradebook, retrieval) needs from other modules, as interfaces. It never
reads their tables.

- `Directory`: WS3's schools service (memberships, classes, rosters, parent links, a pupil's
  classes), adapted by `SchoolsB3Directory`.
- `Standards`: subjects and codes of WS2 standards, adapted by `SqlB3Standards`.
- The B0 shared contracts, mirrored here with the signatures in docs/architecture/BUILD_2031.md:
  `FileStore` (contracts.files), `Tagger` (contracts.standards_tags), `EvidenceSink`
  (contracts.evidence), `Notifier` (contracts.notify) and `register_personal_data`
  (contracts.privacy, see privacy.py). Until B0 merges into rasikh-2031 the API wires the
  null implementations below and tests use fakes; when it merges, this file imports the
  contract types instead and the adapters in api.py change. Nothing else in B3 changes.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal, Protocol
from uuid import UUID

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
    def codes_of(self, standard_ids: Iterable[UUID]) -> dict[UUID, str]: ...
    def practice_items(self, standard_id: UUID) -> Sequence[UUID]: ...


class SqlB3Standards:
    """`Standards` over WS2's standards service."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def subjects_of(self, standard_ids: Sequence[UUID]) -> dict[UUID, str]:
        return self.standards.subjects_of(standard_ids)

    def codes_of(self, standard_ids: Iterable[UUID]) -> dict[UUID, str]:
        return {s.id: s.code for s in self.standards.by_ids(standard_ids)}

    def practice_items(self, standard_id: UUID) -> Sequence[UUID]:
        return self.standards.items_for_standard(standard_id)


# ---- B0 contracts (mirrored until B0 merges) ------------------------------------------------

EvidenceSource = Literal["practice", "teacher", "supervised", "oral", "project"]
Urgency = Literal["low", "normal", "high"]


@dataclass(frozen=True)
class StandardTag:
    framework_id: UUID | None
    standard_code: str


@dataclass(frozen=True)
class EvidenceEvent:
    pupil_id: UUID
    standard_code: str
    source: EvidenceSource
    score: float  # 0..1
    at: datetime


class FileStore(Protocol):
    def put(self, *, organisation_id: UUID, owner_id: UUID, name: str, content_type: str,
            data: bytes) -> UUID: ...
    def get_signed_url(self, file_id: UUID, *, viewer_id: UUID) -> str: ...
    def delete(self, file_id: UUID) -> None: ...


class Tagger(Protocol):
    def tag_object(self, kind: str, object_id: UUID, tags: Sequence[StandardTag]) -> None: ...


class EvidenceSink(Protocol):
    def record(self, event: EvidenceEvent) -> None: ...


class Notifier(Protocol):
    def send(self, recipient: UUID, template_key: str, data: dict[str, Any],
             urgency: Urgency) -> None: ...


class NullTagger:
    def tag_object(self, kind: str, object_id: UUID, tags: Sequence[StandardTag]) -> None:
        return None


class NullEvidence:
    def record(self, event: EvidenceEvent) -> None:
        return None


class NullNotifier:
    def send(self, recipient: UUID, template_key: str, data: dict[str, Any],
             urgency: Urgency) -> None:
        return None


class NoFileStore:
    """Until B0's Doha-region store is wired, file uploads are refused (text answers work)."""

    def put(self, *, organisation_id: UUID, owner_id: UUID, name: str, content_type: str,
            data: bytes) -> UUID:
        raise RuntimeError("file storage is not connected yet")

    def get_signed_url(self, file_id: UUID, *, viewer_id: UUID) -> str:
        raise RuntimeError("file storage is not connected yet")

    def delete(self, file_id: UUID) -> None:
        return None
