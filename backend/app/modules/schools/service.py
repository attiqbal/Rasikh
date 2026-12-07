"""Service interface of schools (signatures and types only; WS3 implements them)."""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from app.modules.policy.store import ScopeChain


class SchoolType(StrEnum):
    PRIVATE = "private"  # Rasikh serves private schools only (plan, 6 Dec)


@dataclass(frozen=True)
class Organisation:
    id: UUID
    name: str
    region_id: UUID | None
    curriculum_type: str  # reference data, e.g. "national", "british", "american", "ib"
    school_type: SchoolType
    voucher: bool  # takes the government education voucher


@dataclass(frozen=True)
class SchoolClass:
    id: UUID
    organisation_id: UUID
    name: str
    grade: int


class SchoolsService(Protocol):
    def organisation(self, organisation_id: UUID) -> Organisation | None: ...
    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...
