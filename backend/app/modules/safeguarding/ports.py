"""What the safeguarding queue needs from other modules, as an interface, with an adapter over
WS3's schools service. Notifications go through B0's `contracts.notify`; flags arrive through
`contracts.safeguarding` (bound in `wiring.py`)."""

from collections.abc import Iterable, Sequence
from typing import Protocol
from uuid import UUID

from sqlalchemy import select

from app.modules.policy.store import ScopeChain
from app.modules.schools import models as schools_models
from app.modules.schools.service import Schools
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.query import scoped


class Directory(Protocol):
    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def pupil_school(self, pupil_id: UUID) -> UUID | None:
        """The school of a pupil who has not left, else None."""
        ...
    def school_chain(self, organisation_id: UUID) -> ScopeChain: ...
    def pupil_names(self, organisation_id: UUID, pupil_ids: Iterable[UUID]) -> dict[UUID, str]: ...
    def staff_labels(self, person_ids: Iterable[UUID]) -> dict[UUID, str]: ...
    def welfare_team(self, organisation_id: UUID) -> Sequence[UUID]: ...
    def teachers_of_pupil(self, pupil_id: UUID) -> Sequence[UUID]: ...
    def special_data_allowed(self, pupil_id: UUID) -> bool:
        """True once the school may hold special-nature data (health, disability) about this
        pupil: demo pupils, or a real pupil with recorded parental consent. B0's NCSA-permit
        gate for real pupils sits in front of this at school level."""
        ...


class SchoolsSafeguardingDirectory:
    """`Directory` over WS3's schools service. Internal reads: the queue authorises each call
    itself from memberships."""

    def __init__(self, schools: Schools) -> None:
        self.schools = schools

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]:
        return self.schools.directory.memberships_for(person_id)

    def _pupil(self, pupil_id: UUID) -> schools_models.Pupil | None:
        return self.schools.db.get(schools_models.Pupil, pupil_id)

    def pupil_school(self, pupil_id: UUID) -> UUID | None:
        p = self._pupil(pupil_id)
        return None if p is None or p.left_at is not None else p.organisation_id

    def school_chain(self, organisation_id: UUID) -> ScopeChain:
        return self.schools.school_chain(organisation_id)

    def pupil_names(self, organisation_id: UUID, pupil_ids: Iterable[UUID]) -> dict[UUID, str]:
        return self.schools.pupil_names(organisation_id, pupil_ids)

    def staff_labels(self, person_ids: Iterable[UUID]) -> dict[UUID, str]:
        return self.schools.staff_labels(person_ids)

    def welfare_team(self, organisation_id: UUID) -> Sequence[UUID]:
        row = schools_models.MembershipRow
        stmt = scoped(select(row.person_id), row.organisation_id, {organisation_id}).where(
            row.role == Role.WELFARE_TEAM.value, row.revoked_at.is_(None))
        return sorted(set(self.schools.db.scalars(stmt)), key=str)

    def teachers_of_pupil(self, pupil_id: UUID) -> Sequence[UUID]:
        out: set[UUID] = set()
        for c in self.schools.classes_of_pupil(pupil_id):
            out.update(self.schools.teachers_of(c.id))
        return sorted(out, key=str)

    def special_data_allowed(self, pupil_id: UUID) -> bool:
        p = self._pupil(pupil_id)
        if p is None or p.left_at is not None:
            return False
        return p.generated or p.consent_status == "given"
