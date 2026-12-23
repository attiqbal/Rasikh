"""Who may do what in the library and in lessons (invariant 7: authorise by ownership on every
request). WS3's rule, as in the learning loop: a teacher reaches a class only through a
class-level membership; school leaders and admins reach every class in their school. Any staff
member of a school (teacher at school or class level, leader, admin) reaches school-wide folders.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from app.modules.library.ports import Directory
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.scopes import Level

STAFF = frozenset({Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN})
LEADERS = frozenset({Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN})


class NotFound(LookupError):
    """Also raised when the caller may not see the thing, so ids cannot be probed."""


class Forbidden(PermissionError):
    pass


class Refused(ValueError):
    """A request that breaks a rule; the message says which. `code`, when given, is for screens
    to translate."""

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


@dataclass
class Access:
    directory: Directory

    def _ms(self, actor_id: UUID) -> Sequence[Membership]:
        return self.directory.memberships_for(actor_id)

    def staff_orgs(self, actor_id: UUID) -> set[UUID]:
        return {m.organisation_id for m in self._ms(actor_id) if m.role in STAFF}

    def is_staff(self, actor_id: UUID, org: UUID) -> bool:
        return org in self.staff_orgs(actor_id)

    def require_staff(self, actor_id: UUID, org: UUID) -> None:
        if not self.is_staff(actor_id, org):
            raise Forbidden("not staff of this school")

    def is_leader(self, actor_id: UUID, org: UUID) -> bool:
        return any(m.organisation_id == org and m.role in LEADERS
                   and m.scope_level is Level.SCHOOL and m.scope_id == org
                   for m in self._ms(actor_id))

    def school_class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def teaches(self, actor_id: UUID, c: SchoolClass) -> bool:
        for m in self._ms(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.role is Role.TEACHER:
                if m.scope_level is Level.CLASS and m.scope_id == c.id:
                    return True
            elif m.scope_level is Level.SCHOOL and m.scope_id == c.organisation_id:
                return True
        return False

    def require_class_staff(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        c = self.school_class(class_id)
        if not self.teaches(actor_id, c):
            raise Forbidden("not staff for this class")
        return c

    def require_pupil(self, pupil_id: UUID, class_id: UUID) -> SchoolClass:
        c = self.school_class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise Forbidden("not a pupil in this class")
        return c

    def on(self, key: str, class_id: UUID) -> bool:
        return self.directory.class_setting(key, class_id) is True

    def school_on(self, key: str, org: UUID) -> bool:
        return self.directory.school_setting(key, org) is True
