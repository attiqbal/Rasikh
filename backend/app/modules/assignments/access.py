"""Who may do what in B3 (invariant 7), shared by assignments, gradebook and retrieval.

WS3's rule, as in the learning loop and thinking skills: a teacher sees only the classes they are
assigned to; school leaders and admins see every class in their school. Pupils see their own
work in classes they are on the roster of. Parents see their own child only, through links the
school made. Errors are the loop's, so every API maps them the same way (404 for anything the
caller may not see).
"""

from collections.abc import Sequence
from uuid import UUID

from app.modules.assignments.ports import Directory
from app.modules.learning_loop.service import Forbidden, NotFound, Refused
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

__all__ = ["Forbidden", "NotFound", "Refused", "STAFF", "require_class", "require_staff",
           "require_pupil", "require_parent", "require_school_staff", "staff_classes"]

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)


def require_class(d: Directory, class_id: UUID) -> SchoolClass:
    c = d.school_class(class_id)
    if c is None:
        raise NotFound("class")
    return c


def require_staff(d: Directory, actor_id: UUID, class_id: UUID) -> SchoolClass:
    c = require_class(d, class_id)
    for m in d.memberships_for(actor_id):
        if m.organisation_id != c.organisation_id or m.role not in STAFF:
            continue
        if m.role is Role.TEACHER:
            if m.scope_level is Level.CLASS and m.scope_id == class_id:
                return c
        elif m.scope_level is Level.SCHOOL and m.scope_id == c.organisation_id:
            return c
    raise Forbidden("not staff for this class")


def require_school_staff(d: Directory, actor_id: UUID, organisation_id: UUID) -> None:
    """Any teacher, leader or admin of the school (for the school's shared rubric library)."""
    if not any(m.organisation_id == organisation_id and m.role in STAFF
               for m in d.memberships_for(actor_id)):
        raise Forbidden("not staff at this school")


def staff_classes(d: Directory, actor_id: UUID, organisation_id: UUID) -> Sequence[SchoolClass]:
    out = []
    for c in d.classes(organisation_id):
        try:
            out.append(require_staff(d, actor_id, c.id))
        except Forbidden:
            continue
    return out


def require_pupil(d: Directory, pupil_id: UUID, class_id: UUID) -> SchoolClass:
    c = require_class(d, class_id)
    if pupil_id not in set(d.pupils_in(class_id)):
        raise Forbidden("not a pupil in this class")
    return c


def require_parent(d: Directory, parent_id: UUID, pupil_id: UUID, class_id: UUID) -> SchoolClass:
    c = require_pupil(d, pupil_id, class_id)
    if not d.is_parent_of(parent_id, pupil_id):
        raise Forbidden("not this pupil's parent")
    return c
