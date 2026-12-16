"""Shared test helpers for B2 (lessons, library, exemptions): an in-memory B0 tag store with
the real store's rules, and a world built on the WS9 test world (real WS3 schools, classes,
generated pupils, parent links and setting storage; WS2 placeholder standards)."""

import uuid
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

import pytest
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.contracts import standards_tags
from app.modules.contracts.standards_tags import StandardTag, UnknownStandard
from app.modules.contracts.testing import (
    FakeFileStore,
    LoggedAccess,
    fake_access_log,
    fake_file_store,
)
from app.modules.exemptions.service import ExemptionsService
from app.modules.lessons.service import LessonsService
from app.modules.library.ports import SchoolsLibraryDirectory
from app.modules.library.service import LibraryService
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Role
from tests.test_learner_profile_service import World, _user


@dataclass
class FakeTagStore:
    """`contracts.standards_tags.TagStore` in memory: replaces sets, refuses unknown codes."""

    db: Session | None = None
    tags: dict[tuple[str, uuid.UUID], tuple[list[StandardTag], uuid.UUID | None]] = field(
        default_factory=dict)

    def __call__(self, db: Session) -> "FakeTagStore":
        self.db = db
        return self

    def tag_object(self, kind: str, object_id: uuid.UUID, tags: Sequence[StandardTag], *,
                   organisation_id: uuid.UUID | None = None) -> None:
        assert self.db is not None
        std = SqlStandardsService(self.db)
        for t in tags:
            if std.standard(t.framework_id, t.standard_code) is None:
                raise UnknownStandard(t.standard_code)
        self.tags[(kind, object_id)] = (sorted(set(tags)), organisation_id)

    def tags_for(self, kind: str, object_id: uuid.UUID) -> list[StandardTag]:
        return list(self.tags.get((kind, object_id), ([], None))[0])

    def objects_tagged(self, kind: str, tag: StandardTag, *,
                       organisation_id: uuid.UUID | None = None) -> list[uuid.UUID]:
        return [oid for (k, oid), (ts, org) in self.tags.items()
                if k == kind and tag in ts and (organisation_id is None or org == organisation_id)]


@dataclass
class B2:
    w: World
    db: Session
    library: LibraryService
    lessons: LessonsService
    exemptions: ExemptionsService
    files: FakeFileStore
    tags: FakeTagStore
    colleague: uuid.UUID  # a teacher in school A with no class
    other_class: uuid.UUID  # a second class in school A, not taught by `w.teacher`
    leader: uuid.UUID
    access_log: list[LoggedAccess]


@pytest.fixture
def b2(world: World, session: Session) -> Iterator[B2]:
    s = world.schools
    from app.modules.identity.models import User
    admin = session.get(User, world.admin)
    assert admin is not None
    aa = s.actor(admin)
    colleague, leader = _user(session), _user(session)
    s.grant_staff(aa, base.SCHOOL, colleague.email, Role.TEACHER)
    s.grant_staff(aa, base.SCHOOL, leader.email, Role.SCHOOL_LEADER)
    other = s.create_class(aa, base.SCHOOL, "5B", 5, "2026-2027")
    directory = SchoolsLibraryDirectory(s)
    lib = LibraryService(session, directory, SqlStandardsService(session))
    tags = FakeTagStore()
    with fake_file_store() as files, standards_tags.STORE.override(tags), \
            fake_access_log() as seen:
        yield B2(world, session, lib, LessonsService(session, directory, lib),
                 ExemptionsService(session, directory), files, tags, colleague.id, other.id,
                 leader.id, seen)
