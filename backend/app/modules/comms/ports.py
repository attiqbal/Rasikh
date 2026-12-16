"""What families and messages (B5) need from other modules, as interfaces.

The B0 shared contracts (`app.modules.contracts`: notify, safeguarding, files, privacy) are used
directly; B5 binds the notifier.

- `Directory`: WS3's schools service (memberships, classes, rosters, parent links), adapted by
  `SchoolsCommsDirectory`.
- `People`: what the notifier needs (memberships, pupil sign-ins, school scope chain).
- `WeeklyFacts`: what the learning loop knows about a pupil's week, adapted by `LoopWeeklyFacts`.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.learning_loop.service import LearningLoopService
from app.modules.policy.store import ScopeChain
from app.modules.schools.service import Directory as MembershipRows
from app.modules.schools.service import NotFound as SchoolNotFound
from app.modules.schools.service import SchoolClass, Schools, pupil_by_user
from app.modules.schools.store import chain_for
from app.modules.standards.service import SqlStandardsService
from app.modules.tenancy.memberships import Membership
from app.modules.tenancy.scopes import Level

from .quiet import SCHOOL_TZ


class Directory(Protocol):
    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def school_chain(self, organisation_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...
    def classes_of_pupil(self, pupil_id: UUID) -> Sequence[SchoolClass]: ...
    def teachers_of(self, class_id: UUID) -> Sequence[UUID]: ...
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...
    def parents_of(self, pupil_ids: Iterable[UUID]) -> Mapping[UUID, Sequence[UUID]]: ...
    def pupil_names(self, organisation_id: UUID, pupil_ids: Iterable[UUID]) -> dict[UUID, str]: ...
    def staff_labels(self, person_ids: Iterable[UUID]) -> dict[UUID, str]: ...


class SchoolsCommsDirectory:
    """`Directory` over WS3's schools service."""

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

    def classes(self, organisation_id: UUID) -> Sequence[SchoolClass]:
        return self.schools.classes(organisation_id)

    def scope_chain(self, class_id: UUID) -> ScopeChain:
        return self.schools.scope_chain(class_id)

    def school_chain(self, organisation_id: UUID) -> ScopeChain:
        return self.schools.school_chain(organisation_id)

    def pupils_in(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.pupils_in(class_id)

    def classes_of_pupil(self, pupil_id: UUID) -> Sequence[SchoolClass]:
        return self.schools.classes_of_pupil(pupil_id)

    def teachers_of(self, class_id: UUID) -> Sequence[UUID]:
        return self.schools.teachers_of(class_id)

    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool:
        return any(c.id == pupil_id for c in self.schools.children_of(parent_id))

    def parents_of(self, pupil_ids: Iterable[UUID]) -> Mapping[UUID, Sequence[UUID]]:
        return self.schools.parents_of_many(pupil_ids)

    def pupil_names(self, organisation_id: UUID, pupil_ids: Iterable[UUID]) -> dict[UUID, str]:
        return self.schools.pupil_names(organisation_id, pupil_ids)

    def staff_labels(self, person_ids: Iterable[UUID]) -> dict[UUID, str]:
        return self.schools.staff_labels(person_ids)


# ---- who a notification is for (the notifier has only a session) -----------------------------

class People:
    """The notifier's view of WS3: a person's memberships, whether they are a pupil, and the
    school's scope chain for settings."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.directory = MembershipRows(db)

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]:
        return self.directory.memberships_for(person_id)

    def pupil(self, user_id: UUID) -> tuple[UUID, UUID] | None:
        return pupil_by_user(self.db, user_id)

    def school_chain(self, organisation_id: UUID) -> ScopeChain:
        return chain_for(self.db, Level.SCHOOL, organisation_id)


# ---- weekly facts from the learning loop -----------------------------------------------------

@dataclass(frozen=True)
class PupilWeek:
    """What a pupil worked on in one school week. Standard ids only: no marks or bands."""

    worked_on: tuple[UUID, ...]  # standards with practice or check answers this week
    focus: tuple[UUID, ...]  # the pupil's active focus standards (next steps)


class WeeklyFacts(Protocol):
    def week(self, organisation_id: UUID, pupil_ids: Sequence[UUID], subject: str,
             week: date) -> dict[UUID, PupilWeek]: ...
    def labels(self, standard_ids: Iterable[UUID]) -> dict[str, dict[str, object]]: ...


class LoopWeeklyFacts:
    """`WeeklyFacts` over the learning loop's public reads and WS2's labels."""

    def __init__(self, loop: LearningLoopService, standards: SqlStandardsService) -> None:
        self.loop = loop
        self.standards = standards

    def week(self, organisation_id: UUID, pupil_ids: Sequence[UUID], subject: str,
             week: date) -> dict[UUID, PupilWeek]:
        since = datetime.combine(week, time(0), SCHOOL_TZ)
        until = since + timedelta(days=7)
        rows = self.loop.evidence_for(organisation_id, pupil_ids, since, subject)
        worked: dict[UUID, list[UUID]] = {p: [] for p in pupil_ids}
        for r in rows:
            if r.at < until and r.standard_id not in worked[r.pupil_id]:
                worked[r.pupil_id].append(r.standard_id)
        return {p: PupilWeek(tuple(worked[p]), tuple(
            f.standard_id for f in self.loop.active_focus(organisation_id, p, subject)))
            for p in pupil_ids}

    def labels(self, standard_ids: Iterable[UUID]) -> dict[str, dict[str, object]]:
        return self.standards.labels(standard_ids)
