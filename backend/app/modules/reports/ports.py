"""What reports need from other modules, as interfaces. WS3's schools module implements
`ReportsDirectory` (tests use an in-memory fake until WS3 lands, as WS4 does); `Standards`
adapts WS2's standards service. Reports never read those modules' tables."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Protocol
from uuid import UUID

from app.modules.policy.store import ScopeChain
from app.modules.schools import calendar
from app.modules.schools.service import NotFound as SchoolNotFound
from app.modules.schools.service import Organisation, SchoolClass, Schools
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership


@dataclass(frozen=True)
class PeriodInfo:
    """One term or semester of a school year, from the school's effective calendar (WS3)."""

    school_year: int  # the year the school year starts
    seq: int
    name_en: str
    name_ar: str
    starts_on: date
    ends_on: date


class ReportsDirectory(Protocol):
    """Memberships, classes, rosters (pupil ids), teachers, parent links, calendars and names.
    `SchoolsReportsDirectory` below implements it over WS3's schools service."""

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def organisation(self, organisation_id: UUID) -> Organisation | None: ...
    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...
    def teachers_of(self, class_id: UUID) -> Sequence[UUID]: ...
    def school_chain(self, organisation_id: UUID) -> ScopeChain: ...
    def children_of(self, parent_id: UUID) -> Sequence[UUID]: ...
    def names(self, organisation_id: UUID, ids: Iterable[UUID]) -> dict[UUID, str]: ...
    def periods(self, organisation_id: UUID, school_year: int) -> Sequence[PeriodInfo]: ...


@dataclass(frozen=True)
class StandardLabel:
    standard_id: UUID
    code: str
    grade: int
    title_ar: str | None  # None when the framework is worded in English only (Phase 3)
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


class SchoolsReportsDirectory:
    """`ReportsDirectory` over WS3's schools service. Internal reads: reports authorise each call
    themselves from memberships."""

    def __init__(self, schools: Schools) -> None:
        self.schools = schools

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]:
        return self.schools.directory.memberships_for(person_id)

    def organisation(self, organisation_id: UUID) -> Organisation | None:
        return self.schools.organisation(organisation_id)

    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]:
        return self.schools.classes(organisation_id)

    def school_class(self, class_id: UUID) -> SchoolClass | None:
        try:
            org = self.schools.scope_chain(class_id).school
        except SchoolNotFound:
            return None
        if org is None:
            return None
        return next((c for c in self.schools.classes(org) if c.id == class_id), None)

    def pupils_in(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.pupils_in(class_id)

    def teachers_of(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.teachers_of(class_id)

    def school_chain(self, organisation_id: UUID) -> ScopeChain:
        return self.schools.school_chain(organisation_id)

    def children_of(self, parent_id: UUID) -> Sequence[UUID]:
        return [p.id for p in self.schools.children_of(parent_id)]

    def names(self, organisation_id: UUID, ids: Iterable[UUID]) -> dict[UUID, str]:
        wanted = set(ids)
        pupils = self.schools.pupil_names(organisation_id, wanted)
        return pupils | self.schools.staff_labels(wanted - set(pupils))

    def periods(self, organisation_id: UUID, school_year: int) -> Sequence[PeriodInfo]:
        cal = calendar.effective(self.schools.db, self.school_chain(organisation_id),
                                 f"{school_year}-{school_year + 1}")
        if cal is None:
            return []
        return [PeriodInfo(school_year, t.seq, t.name, t.name_ar or t.name, t.starts_on,
                           t.ends_on) for t in cal.terms]
