"""Who may do what, decided from memberships on every request (invariant 7).

Rules:
- Rasikh staff (identity role "admin") create authorities, schools, authority admins and a
  school's first admin. They do not set policy: that belongs to authorities and schools.
- An authority admin sets and locks settings and calendars for their nation or region, and sees
  aggregates only, never a named pupil.
- A school admin runs the school's staff, classes and sign-ins; a school leader sees the whole
  school; a teacher sees only the classes they are assigned to.
- A pupil sees only their own work; a parent only their linked children.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.scopes import Level


@dataclass(frozen=True)
class Actor:
    person_id: UUID
    is_staff: bool  # Rasikh staff (identity role "admin")
    memberships: Sequence[Membership]

    def has(self, role: Role, scope_id: UUID) -> bool:
        return any(m.role is role and m.scope_id == scope_id for m in self.memberships)

    def manages_school(self, org_id: UUID) -> bool:
        return self.has(Role.SCHOOL_ADMIN, org_id)

    def leads_school(self, org_id: UUID) -> bool:
        """School admin or leader: may see every class of the school."""
        return self.has(Role.SCHOOL_ADMIN, org_id) or self.has(Role.SCHOOL_LEADER, org_id)

    def is_staff_of(self, org_id: UUID) -> bool:
        return any(m.organisation_id == org_id and m.role in STAFF_ROLES
                   for m in self.memberships)

    def teaches(self, class_id: UUID) -> bool:
        return any(m.role is Role.TEACHER and m.scope_level is Level.CLASS
                   and m.scope_id == class_id for m in self.memberships)

    def sees_class(self, org_id: UUID, class_id: UUID) -> bool:
        return self.leads_school(org_id) or self.teaches(class_id)

    def authority_scopes(self) -> frozenset[UUID]:
        return frozenset(m.scope_id for m in self.memberships if m.role is Role.AUTHORITY_ADMIN)


STAFF_ROLES = frozenset({Role.SCHOOL_ADMIN, Role.SCHOOL_LEADER, Role.TEACHER, Role.WELFARE_TEAM})
# Roles a school admin may grant inside their school. Authority admins and parents are created
# elsewhere (by Rasikh staff, and by linking a parent to a pupil).
SCHOOL_GRANTABLE = frozenset({Role.SCHOOL_ADMIN, Role.SCHOOL_LEADER, Role.TEACHER,
                              Role.WELFARE_TEAM})
