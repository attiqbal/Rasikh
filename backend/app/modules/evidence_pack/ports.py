"""What B7 needs from other modules, as interfaces, with adapters over them. B7 never reads
another module's tables.

- `Directory`: WS3's schools service (memberships, classes, rosters, teachers, parent links).
- `PupilConsent`: WS3's pupil rows: a pupil's data is kept only while the school may hold it.
- `StandardsLookup`: WS2's standards (code, grade, subject, provenance).
- `SelfReview`: WS5's self-review pack (rating criteria, the school's own words).
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.policy.store import ScopeChain
from app.modules.schools import models as schools_models
from app.modules.schools.service import NotFound as SchoolNotFound
from app.modules.schools.service import Organisation, SchoolClass, Schools
from app.modules.standards import subjects
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership


class Directory(Protocol):
    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def organisation(self, organisation_id: UUID) -> Organisation | None: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def school_chain(self, organisation_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...
    def teachers_of(self, class_id: UUID) -> Sequence[UUID]: ...
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...


class PupilConsent(Protocol):
    def data_allowed(self, pupil_id: UUID) -> bool: ...


@dataclass(frozen=True)
class StandardInfo:
    id: UUID
    code: str
    grade: int
    subject: str | None
    provenance: Provenance
    title_ar: str | None
    title_en: str | None


class StandardsLookup(Protocol):
    def info(self, ids: Iterable[UUID]) -> dict[UUID, StandardInfo]: ...
    def count_for_grade(self, subject: str, grade: int) -> int: ...
    def for_grade(self, subject: str, grade: int) -> list[StandardInfo]: ...


class SelfReview(Protocol):
    def self_review_pack(self, actor_id: UUID, organisation_id: UUID, school_year: int,
                         subject: str = "arabic") -> dict[str, Any]: ...


# ---- adapters ---------------------------------------------------------------------------------

class SchoolsEvidenceDirectory:
    """`Directory` over WS3's schools service. Internal reads: B7 authorises each call itself."""

    def __init__(self, schools: Schools) -> None:
        self.schools = schools

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]:
        return self.schools.directory.memberships_for(person_id)

    def organisation(self, organisation_id: UUID) -> Organisation | None:
        return self.schools.organisation(organisation_id)

    def school_class(self, class_id: UUID) -> SchoolClass | None:
        try:
            org = self.schools.scope_chain(class_id).school
        except SchoolNotFound:
            return None
        if org is None:
            return None
        return next((c for c in self.schools.classes(org) if c.id == class_id), None)

    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]:
        return self.schools.classes(organisation_id)

    def scope_chain(self, class_id: UUID) -> ScopeChain:
        return self.schools.scope_chain(class_id)

    def school_chain(self, organisation_id: UUID) -> ScopeChain:
        return self.schools.school_chain(organisation_id)

    def pupils_in(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.pupils_in(class_id)

    def teachers_of(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.teachers_of(class_id)

    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool:
        return any(p.id == pupil_id for p in self.schools.children_of(parent_id))


class SchoolsPupilConsent:
    """`PupilConsent` over WS3's pupil rows: demo pupils, and real pupils whose parent's consent
    is recorded and not withdrawn; never a pupil who has left."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def data_allowed(self, pupil_id: UUID) -> bool:
        p = self.db.get(schools_models.Pupil, pupil_id)
        return (p is not None and p.left_at is None
                and p.consent_status in ("not_needed", "given"))


class SqlStandardsLookup:
    """`StandardsLookup` over WS2's standards service."""

    def __init__(self, standards: SqlStandardsService) -> None:
        self.standards = standards

    def info(self, ids: Iterable[UUID]) -> dict[UUID, StandardInfo]:
        wanted = list(ids)
        subj = self.standards.subjects_of(wanted)
        return {sid: StandardInfo(sid, s.code, s.grade, subj.get(sid), f.provenance,
                                  s.title_ar, s.title_en)
                for sid, (s, f) in self.standards.standards_by_id(wanted).items()}

    def count_for_grade(self, subject: str, grade: int) -> int:
        try:
            subj = subjects.get(subject)
        except subjects.UnknownSubject:
            return 0
        # Official frameworks only: placeholder standards never count towards coverage.
        return sum(len(self.standards.standards_for(f.id, grade))
                   for f in self.standards.frameworks_for(subj.code)
                   if f.provenance is Provenance.OFFICIAL)


    def for_grade(self, subject: str, grade: int) -> list[StandardInfo]:
        """Every standard of a subject and grade, official frameworks first."""
        try:
            subj = subjects.get(subject)
        except subjects.UnknownSubject:
            return []
        out = []
        for f in sorted(self.standards.frameworks_for(subj.code),
                        key=lambda f: (f.provenance is not Provenance.OFFICIAL, f.code)):
            for st in self.standards.standards_for(f.id, grade):
                out.append(StandardInfo(st.id, st.code, st.grade, subj.code, f.provenance,
                                        st.title_ar, st.title_en))
        return out
