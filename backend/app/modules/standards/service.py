"""Service interface of standards (signatures and types only; WS2 implements them)."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.modules.standards.provenance import Provenance


@dataclass(frozen=True)
class Framework:
    id: UUID
    code: str  # e.g. "qa-arabic-native-2024"
    subject: str
    provenance: Provenance
    source_ref: str | None  # citation for official frameworks


@dataclass(frozen=True)
class Standard:
    id: UUID
    framework_id: UUID
    code: str  # e.g. "AR.G5.R.3"
    grade: int
    title_ar: str
    title_en: str | None


class StandardsService(Protocol):
    def framework(self, code: str) -> Framework | None: ...
    def standards_for(self, framework_id: UUID, grade: int) -> Sequence[Standard]: ...
    def standards_for_item(self, question_version_id: UUID) -> Sequence[Standard]: ...
    def prerequisites(self, standard_id: UUID) -> Sequence[Standard]: ...
