"""What B8 (meetings and continuity) needs from other modules, as interfaces, with adapters over
WS3's schools service and the policy store. B8 never reads their tables."""

from collections.abc import Iterable, Sequence
from typing import Protocol
from uuid import UUID

from app.modules.learning_loop.ports import Directory as LoopDirectory
from app.modules.learning_loop.ports import SchoolsDirectory
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import Schools


class Directory(LoopDirectory, Protocol):
    def pupil_names(self, organisation_id: UUID, pupil_ids: Iterable[UUID]) -> dict[UUID, str]: ...
    def person_email(self, person_id: UUID) -> str | None: ...
    def children_of(self, parent_id: UUID) -> Sequence[UUID]: ...
    def teachers_of(self, class_id: UUID) -> Sequence[UUID]: ...
    def school_chain(self, organisation_id: UUID) -> ScopeChain: ...
    def classes_of_school(self, organisation_id: UUID) -> Sequence[UUID]: ...
    def parents_of(self, organisation_id: UUID, pupil_ids: Iterable[UUID]
                   ) -> dict[UUID, list[UUID]]: ...
    def pupil_class_ids(self, pupil_id: UUID) -> Sequence[UUID]: ...


class SchoolsB8Directory(SchoolsDirectory):
    """`Directory` over WS3's schools service."""

    def __init__(self, schools: Schools) -> None:
        super().__init__(schools)

    def pupil_names(self, organisation_id: UUID, pupil_ids: Iterable[UUID]) -> dict[UUID, str]:
        return self.schools.pupil_names(organisation_id, pupil_ids)

    def person_email(self, person_id: UUID) -> str | None:
        return self.schools.staff_labels([person_id]).get(person_id)

    def children_of(self, parent_id: UUID) -> Sequence[UUID]:
        return [p.id for p in self.schools.children_of(parent_id)]

    def teachers_of(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.teachers_of(class_id)

    def school_chain(self, organisation_id: UUID) -> ScopeChain:
        return self.schools.school_chain(organisation_id)

    def classes_of_school(self, organisation_id: UUID) -> Sequence[UUID]:
        return [c.id for c in self.schools.classes(organisation_id)]

    def parents_of(self, organisation_id: UUID, pupil_ids: Iterable[UUID]
                   ) -> dict[UUID, list[UUID]]:
        return self.schools.parents_of_school(organisation_id, pupil_ids)

    def pupil_class_ids(self, pupil_id: UUID) -> Sequence[UUID]:
        return [c.id for c in self.schools.classes_of_pupil(pupil_id)]


class PolicySettings:
    """Resolved setting values along a scope chain (as the learning loop resolves them)."""

    def __init__(self, store: SettingStore) -> None:
        self.store = store

    def get(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        d = REGISTRY.get(key)
        others = {d.requires: self.store.records(d.requires, chain)} if d.requires else None
        return resolve(key, self.store.records(key, chain), others=others).value

    def on(self, key: str, chain: ScopeChain) -> bool:
        return self.get(key, chain) is True

    def int(self, key: str, chain: ScopeChain) -> int:
        v = self.get(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def words(self, key: str, chain: ScopeChain) -> list[str]:
        v = self.get(key, chain)
        return [w.strip().lower() for w in str(v).split(",") if w.strip()]
