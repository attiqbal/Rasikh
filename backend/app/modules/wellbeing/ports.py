"""What the check-in needs from other modules, with an adapter over the schools service."""

from collections.abc import Iterable, Sequence
from typing import Protocol
from uuid import UUID

from sqlalchemy import select

from app.modules.policy.store import ScopeChain
from app.modules.schools import models as schools_models
from app.modules.schools.service import NotFound as SchoolsNotFound
from app.modules.schools.service import Schools
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped


class Directory(Protocol):
    def pupil_of(self, user_id: UUID) -> UUID | None: ...
    def pupil_school(self, pupil_id: UUID) -> UUID | None:
        """The school of a pupil who has not left, else None."""
        ...
    def data_allowed(self, pupil_id: UUID) -> bool:
        """The school may hold special-nature data about this pupil at all."""
        ...
    def grade_of(self, pupil_id: UUID) -> int | None: ...
    def is_parent_of(self, person_id: UUID, pupil_id: UUID) -> bool: ...
    def teachers_of_pupil(self, pupil_id: UUID) -> Sequence[UUID]: ...
    def teachers_of(self, class_id: UUID) -> Sequence[UUID]: ...
    def class_school(self, class_id: UUID) -> UUID | None: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...
    def welfare_team(self, organisation_id: UUID) -> Sequence[UUID]: ...
    def names(self, organisation_id: UUID, pupil_ids: Iterable[UUID]) -> dict[UUID, str]: ...
    def staff_labels(self, person_ids: Iterable[UUID]) -> dict[UUID, str]: ...
    def class_names(self, organisation_id: UUID) -> dict[UUID, str]:
        """pupil id to the name of a class they are in."""
        ...
    def school_chain(self, organisation_id: UUID) -> ScopeChain: ...


class SchoolsWellbeingDirectory:
    """Internal reads: the service authorises each call itself."""

    def __init__(self, schools: Schools) -> None:
        self.schools = schools

    def _pupil(self, pupil_id: UUID) -> schools_models.Pupil | None:
        p = self.schools.db.get(schools_models.Pupil, pupil_id)
        return None if p is None or p.left_at is not None else p

    def pupil_of(self, user_id: UUID) -> UUID | None:
        p = self.schools.pupil_of(user_id)
        return p.id if p else None

    def pupil_school(self, pupil_id: UUID) -> UUID | None:
        p = self._pupil(pupil_id)
        return p.organisation_id if p else None

    def data_allowed(self, pupil_id: UUID) -> bool:
        p = self._pupil(pupil_id)
        return p is not None and (p.generated or p.consent_status == "given")

    def grade_of(self, pupil_id: UUID) -> int | None:
        return max((c.grade for c in self.schools.classes_of_pupil(pupil_id)), default=None)

    def is_parent_of(self, person_id: UUID, pupil_id: UUID) -> bool:
        return any(p.id == pupil_id for p in self.schools.children_of(person_id))

    def teachers_of_pupil(self, pupil_id: UUID) -> Sequence[UUID]:
        return sorted({t for c in self.schools.classes_of_pupil(pupil_id)
                       for t in self.schools.teachers_of(c.id)}, key=str)

    def teachers_of(self, class_id: UUID) -> Sequence[UUID]:
        try:
            return self.schools.teachers_of(class_id)
        except SchoolsNotFound:
            return []

    def class_school(self, class_id: UUID) -> UUID | None:
        c = self.schools.db.get(schools_models.SchoolClass, class_id)
        return None if c is None or c.archived_at is not None else c.organisation_id

    def pupils_in(self, class_id: UUID) -> Sequence[UUID]:
        try:
            return self.schools.pupils_in(class_id)
        except SchoolsNotFound:
            return []

    def welfare_team(self, organisation_id: UUID) -> Sequence[UUID]:
        row = schools_models.MembershipRow
        return sorted(set(self.schools.db.scalars(
            scoped(select(row.person_id), row.organisation_id, {organisation_id}).where(
                row.role == Role.WELFARE_TEAM.value, row.revoked_at.is_(None)))), key=str)

    def names(self, organisation_id: UUID, pupil_ids: Iterable[UUID]) -> dict[UUID, str]:
        return self.schools.pupil_names(organisation_id, pupil_ids)

    def staff_labels(self, person_ids: Iterable[UUID]) -> dict[UUID, str]:
        return self.schools.staff_labels(person_ids)

    def class_names(self, organisation_id: UUID) -> dict[UUID, str]:
        c, r = schools_models.SchoolClass, schools_models.RosterEntry
        return {p: n for p, n in self.schools.db.execute(
            scoped(select(r.pupil_id, c.name), c.organisation_id, {organisation_id})
            .join(r, r.class_id == c.id).where(c.archived_at.is_(None))
            .order_by(c.grade.desc(), c.name.desc()))}

    def school_chain(self, organisation_id: UUID) -> ScopeChain:
        return self.schools.school_chain(organisation_id)
