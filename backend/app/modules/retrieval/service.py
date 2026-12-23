"""Retrieval service (B3): weekly recall quizzes built by code from what the class was taught.

Rules this service keeps (each has a test):
- The teacher's weekly view proposes one set per subject (retrieval-v1) and stores it once per
  class, subject and week; asking again returns the same set.
- Publishing hands the standards to the learning loop as practice, open until the end of the
  school week. Practice is a study aid: never marked, never in the gradebook, never reported.
- `retrieval.auto_publish` publishes the proposal when the teacher first opens the week;
  otherwise the teacher publishes or skips it. `retrieval.weekly_sets` off: nothing is proposed.
- Staff of the class only (invariant 7); server time (invariant 5).

Taught standards come from `TaughtSource`s: B3's own assignments, and B2's lessons planned for
the class (bound at start-up in `app.main`, so neither stream imports the other).
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.assignments.access import NotFound, Refused, require_staff
from app.modules.assignments.ports import Directory, Standards
from app.modules.gradebook.service import AssignmentCatalog, GradebookService
from app.modules.learning_loop.service import LearningLoopService
from app.modules.learning_loop.wellbeing import SCHOOL_TZ
from app.modules.retrieval import method
from app.modules.retrieval.models import RetrievalSet
from app.modules.tenancy.query import scoped

LOOKBACK_DAYS = 7 * (max(method.GAPS_WEEKS) + 1)


class TaughtSource(Protocol):
    def taught(self, class_id: UUID, since: date, until: date) -> Sequence[method.Taught]: ...


class _LessonPlans(Protocol):
    def taught_standards(self, class_id: UUID, since: date, until: date) -> Sequence[Any]: ...


class LessonsTaught:
    """Standards of lessons planned for the class (B2), on the day planned, not skipped."""

    def __init__(self, lessons: _LessonPlans) -> None:
        self.lessons = lessons

    def taught(self, class_id: UUID, since: date, until: date) -> Sequence[method.Taught]:
        return [method.Taught(t.standard_id, t.subject, t.taught_on, "lesson")
                for t in self.lessons.taught_standards(class_id, since, until) if t.subject]


type SourceFactory = Callable[[Session, Any], TaughtSource]
_EXTRA: list[SourceFactory] = []


def bind_source(factory: SourceFactory) -> None:
    """Add a taught-standards source built per request from (db, schools)."""
    _EXTRA.append(factory)


def extra_sources(db: Session, schools: Any) -> list[TaughtSource]:
    return [f(db, schools) for f in _EXTRA]


class AssignmentsTaught:
    """Standards taught through published assignments, on their due day (school-local)."""

    def __init__(self, catalog: AssignmentCatalog) -> None:
        self.catalog = catalog

    def taught(self, class_id: UUID, since: date, until: date) -> Sequence[method.Taught]:
        out: list[method.Taught] = []
        for a in self.catalog.for_class(class_id):
            if a.status == "draft":
                continue
            day = a.due_at.astimezone(SCHOOL_TZ).date()
            if since <= day < until:
                out.extend(method.Taught(s, a.subject, day, "assignment") for s in a.standard_ids)
        return out


def set_json(r: RetrievalSet) -> dict[str, Any]:
    return {"id": str(r.id), "class_id": str(r.class_id), "subject": r.subject,
            "week_start": r.week_start.isoformat(), "standard_ids": r.standard_ids,
            "reasons": r.reasons, "status": r.status, "method_version": r.method_version,
            "loop_assignment_id": str(r.loop_assignment_id) if r.loop_assignment_id else None,
            "decided_at": r.decided_at.isoformat() if r.decided_at else None}


@dataclass
class RetrievalService:
    db: Session
    directory: Directory
    standards: Standards
    loop: LearningLoopService
    gradebook: GradebookService
    catalog: AssignmentCatalog
    sources: list[TaughtSource] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.sources:
            self.sources = [AssignmentsTaught(self.catalog)]

    def _sets(self, organisation_id: UUID, class_id: UUID, week: date) -> list[RetrievalSet]:
        return list(self.db.scalars(scoped(select(RetrievalSet).where(
            RetrievalSet.class_id == class_id, RetrievalSet.week_start == week),
            RetrievalSet.organisation_id, {organisation_id}).order_by(RetrievalSet.subject)))

    def propose(self, class_id: UUID, now: datetime) -> dict[str, list[method.Pick]]:
        """retrieval-v1 for this week, without storing anything."""
        start = method.week_start(now)
        taught: list[method.Taught] = []
        for src in self.sources:
            taught.extend(src.taught(class_id, start - timedelta(days=LOOKBACK_DAYS), start))
        chain = self.directory.scope_chain(class_id)
        size = self.loop.setting("retrieval.standards_per_set", chain)
        if not isinstance(size, int) or isinstance(size, bool):
            raise TypeError("retrieval.standards_per_set is not a whole number")
        weak = self.gradebook.weak_shares(class_id, self.catalog)
        scopes = list(chain.ids().values())
        return method.choose(taught, start, size, weak,
                             lambda sid: bool(self.standards.practice_items(sid, scopes)))

    def week(self, actor_id: UUID, class_id: UUID, now: datetime) -> dict[str, Any]:
        """The teacher's weekly retrieval view. Stores this week's proposals the first time it is
        opened and, with auto-publish on, publishes them."""
        c = require_staff(self.directory, actor_id, class_id)
        chain = self.directory.scope_chain(class_id)
        start = method.week_start(now)
        if self.loop.setting("retrieval.weekly_sets", chain) is not True:
            return {"enabled": False, "week_start": start.isoformat(), "sets": []}
        have = {r.subject for r in self._sets(c.organisation_id, class_id, start)}
        for subject, picks in self.propose(class_id, now).items():
            if subject in have or not picks:
                continue
            self.db.add(RetrievalSet(
                organisation_id=c.organisation_id, class_id=class_id, subject=subject,
                week_start=start, standard_ids=[str(p.standard_id) for p in picks],
                reasons={str(p.standard_id): {"weeks_ago": p.weeks_ago, "source": p.source,
                                              "weak_share": p.weak_share} for p in picks},
                method_version=method.METHOD_VERSION, status="proposed"))
        self.db.flush()
        sets = self._sets(c.organisation_id, class_id, start)
        if self.loop.setting("retrieval.auto_publish", chain) is True:
            sets = [self.publish(actor_id, r.id, now) if r.status == "proposed" else r
                    for r in sets]
        return {"enabled": True, "week_start": start.isoformat(),
                "sets": [set_json(r) for r in sets]}

    def _set(self, actor_id: UUID, set_id: UUID) -> RetrievalSet:
        r = self.db.get(RetrievalSet, set_id)
        if r is None:
            raise NotFound("retrieval set")
        require_staff(self.directory, actor_id, r.class_id)
        return r

    def publish(self, actor_id: UUID, set_id: UUID, now: datetime) -> RetrievalSet:
        r = self._set(actor_id, set_id)
        if r.status == "published":
            return r
        if r.status == "skipped":
            raise Refused("this week's quiz was skipped")
        end = datetime.combine(r.week_start + timedelta(days=7), time(0), SCHOOL_TZ)
        if end <= now:
            raise Refused("this week is over")
        pa = self.loop.assign_practice(actor_id, r.class_id,
                                       [UUID(s) for s in r.standard_ids], opens_at=now,
                                       closes_at=end, client_key=f"b3-retrieval-{r.id}",
                                       now=now)
        r.status, r.loop_assignment_id, r.decided_by, r.decided_at = ("published", pa.id,
                                                                      actor_id, now)
        self.db.flush()
        return r

    def skip(self, actor_id: UUID, set_id: UUID, now: datetime) -> RetrievalSet:
        r = self._set(actor_id, set_id)
        if r.status == "published":
            raise Refused("already published")
        if r.status != "skipped":
            r.status, r.decided_by, r.decided_at = "skipped", actor_id, now
            self.db.flush()
        return r
