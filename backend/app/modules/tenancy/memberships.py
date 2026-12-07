"""Memberships replace the single global role column for Rasikh (red-team H2).

A membership says: this person has this role in this organisation, at this scope. A person
can hold many (a teacher in two schools, a parent of children in two schools). The legacy
`role` column on identity users stays for the existing exam-prep accounts.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from app.modules.tenancy.scopes import Level


class Role(StrEnum):
    # Nation or region: sets and locks settings, sees aggregates only.
    AUTHORITY_ADMIN = "authority_admin"
    SCHOOL_ADMIN = "school_admin"  # runs the school's account, classes and sign-ins
    SCHOOL_LEADER = "school_leader"  # principal or deputy; school views
    TEACHER = "teacher"
    WELFARE_TEAM = "welfare_team"  # Finland-style student welfare group (Phase 2 support plans)
    PARENT = "parent"
    PUPIL = "pupil"


# Which scope levels each role may be granted at. Authority roles never sit inside a school.
ROLE_LEVELS: dict[Role, frozenset[Level]] = {
    Role.AUTHORITY_ADMIN: frozenset({Level.NATION, Level.REGION}),
    Role.SCHOOL_ADMIN: frozenset({Level.SCHOOL}),
    Role.SCHOOL_LEADER: frozenset({Level.SCHOOL}),
    Role.TEACHER: frozenset({Level.SCHOOL, Level.CLASS}),
    Role.WELFARE_TEAM: frozenset({Level.SCHOOL}),
    Role.PARENT: frozenset({Level.SCHOOL}),
    Role.PUPIL: frozenset({Level.CLASS}),
}

# Roles that may see sensitive pupil data (support plans, wellbeing check-ins). Such data never
# leaves the school: authority roles are deliberately absent.
SENSITIVE_DATA_ROLES = frozenset({Role.WELFARE_TEAM, Role.SCHOOL_LEADER})

# Roles that only ever see aggregates, never a named pupil.
AGGREGATE_ONLY_ROLES = frozenset({Role.AUTHORITY_ADMIN})


class MembershipError(ValueError):
    pass


@dataclass(frozen=True)
class Membership:
    person_id: UUID
    organisation_id: UUID  # the school, or the authority body for authority roles
    role: Role
    scope_level: Level
    scope_id: UUID  # the class, school, region or nation this membership covers

    def __post_init__(self) -> None:
        if self.scope_level not in ROLE_LEVELS[self.role]:
            raise MembershipError(f"{self.role} cannot be granted at {self.scope_level.name}")


class MembershipDirectory(Protocol):
    """Implemented by the schools module (WS3). Reads only; grants go through its service."""

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...


def organisations_for(memberships: Iterable[Membership], roles: Iterable[Role]) -> frozenset[UUID]:
    """Organisation ids where the person holds any of `roles`. Feed this to `scoped()`."""
    wanted = frozenset(roles)
    return frozenset(m.organisation_id for m in memberships if m.role in wanted)


def has_role(memberships: Iterable[Membership], organisation_id: UUID, *roles: Role) -> bool:
    return any(m.organisation_id == organisation_id and m.role in roles for m in memberships)
