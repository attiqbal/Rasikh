"""Who may do what in interop, decided from memberships on every request (invariant 7), and the
settings it reads. Anything a caller may not see is NotFound (404), never a hint it exists."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.identity.models import User
from app.modules.policy.registry import Value
from app.modules.schools.access import Actor
from app.modules.schools.service import Schools
from app.modules.schools.store import DbSettingStore, chain_for
from app.modules.tenancy.scopes import Level


class NotFound(LookupError):
    pass


class Refused(ValueError):
    """Valid request, but a setting or a rule says no. The message is shown to the person."""


@dataclass
class Access:
    db: Session
    schools: Schools

    def actor(self, user: User) -> Actor:
        return self.schools.actor(user)

    def setting(self, org_id: UUID, key: str) -> Value:
        return DbSettingStore(self.db).resolve(key, chain_for(self.db, Level.SCHOOL, org_id)).value

    def require_on(self, org_id: UUID, key: str, message: str) -> None:
        if self.setting(org_id, key) is not True:
            raise Refused(message)

    def require_admin(self, actor: Actor, org_id: UUID) -> None:
        if not actor.manages_school(org_id):
            raise NotFound

    def require_staff(self, actor: Actor, org_id: UUID) -> None:
        if not actor.is_staff_of(org_id):
            raise NotFound

    def belongs_to(self, user: User, org_id: UUID) -> bool:
        """A live member of the school: staff with a membership there, or one of its pupils who
        has not left. Suspended or closed accounts never count."""
        if user.status != "active":
            return False
        if any(m.organisation_id == org_id for m in self.schools.actor(user).memberships):
            return True
        pupil = self.schools.pupil_of(user.id)
        return pupil is not None and pupil.organisation_id == org_id
