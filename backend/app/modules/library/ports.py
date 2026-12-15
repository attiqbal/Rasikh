"""What the library and lessons need from WS3's schools service (memberships, classes,
rosters, settings), as an interface, adapted by `SchoolsLibraryDirectory`. Files and standard
tags come from B0's contracts (`app.modules.contracts.files`, `.standards_tags`)."""

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import ScopeChain
from app.modules.schools.models import Pupil
from app.modules.schools.service import NotFound as SchoolNotFound
from app.modules.schools.service import SchoolClass, Schools
from app.modules.tenancy.memberships import Membership


class Directory(Protocol):
    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...
    def pupil_classes(self, pupil_id: UUID) -> Sequence[UUID]: ...
    def pupil_school(self, pupil_id: UUID) -> UUID | None: ...
    def class_setting(self, key: str, class_id: UUID) -> Value: ...
    def school_setting(self, key: str, organisation_id: UUID) -> Value: ...


class SchoolsLibraryDirectory:
    """`Directory` over WS3's schools service. Internal reads: the library authorises each
    call itself from memberships and rosters."""

    def __init__(self, schools: Schools) -> None:
        self.schools = schools

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]:
        return self.schools.directory.memberships_for(person_id)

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

    def pupil_classes(self, pupil_id: UUID) -> Sequence[UUID]:
        return [c.id for c in self.schools.classes_of_pupil(pupil_id)]

    def pupil_school(self, pupil_id: UUID) -> UUID | None:
        p = self.schools.db.get(Pupil, pupil_id)
        return None if p is None or p.left_at is not None else p.organisation_id

    def _setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        d = REGISTRY.get(key)
        store = self.schools.store
        others = {d.requires: store.records(d.requires, chain)} if d.requires else None
        return resolve(key, store.records(key, chain), others=others).value

    def class_setting(self, key: str, class_id: UUID) -> Value:
        return self._setting(key, self.schools.scope_chain(class_id))

    def school_setting(self, key: str, organisation_id: UUID) -> Value:
        return self._setting(key, self.schools.school_chain(organisation_id))
