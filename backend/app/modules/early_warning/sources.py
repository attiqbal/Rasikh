"""The real learning signals behind early warning and the class pulse, read through the owning
modules' service methods (B3 assignments for handed-in work, the WS4 learning loop for check-in
bands, practice days and live answers). Typed by protocols, so this module imports neither;
`app.main` binds the factories, as it does for B9's task tutor.

Nothing here reads who a pupil is: only what happened in their learning (rules.py).
"""

from collections import defaultdict
from collections.abc import Callable, Sequence
from datetime import datetime, timedelta, timezone
from statistics import median_low
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.early_warning.ports import Directory, NoSignals, SignalSource
from app.modules.early_warning.pulse import AnswerFeed, LiveAnswer, NoAnswers
from app.modules.early_warning.rules import PupilSignals

DOHA = timezone(timedelta(hours=3))
CHECKINS_READ = 3


class WorkRecord(Protocol):
    """B3 `AssignmentsService.work_record`."""

    def work_record(self, class_id: UUID, since: datetime, until: datetime
                    ) -> dict[UUID, tuple[int, int]]: ...


class _CheckRow(Protocol):
    @property
    def pupil_id(self) -> UUID: ...
    @property
    def sitting_id(self) -> UUID: ...
    @property
    def ended_at(self) -> datetime: ...
    @property
    def band(self) -> int | None: ...
    @property
    def low_n(self) -> bool: ...


class _EvidenceRow(Protocol):
    @property
    def pupil_id(self) -> UUID: ...
    @property
    def tier(self) -> str: ...
    @property
    def at(self) -> datetime: ...


class LoopReads(Protocol):
    """WS4 `LearningLoopService` reads (check results, practice evidence, live answers)."""

    def check_results_for(self, organisation_id: UUID, pupil_ids: Sequence[UUID],
                          subject: str | None = None) -> Sequence[_CheckRow]: ...
    def evidence_for(self, organisation_id: UUID, pupil_ids: Sequence[UUID],
                     since: datetime, subject: str | None = None) -> Sequence[_EvidenceRow]: ...
    def live_answers(self, class_id: UUID, assignment_id: UUID, since: datetime
                     ) -> Sequence[tuple[UUID, UUID, int, str, bool]]: ...
    def recent_assignments(self, class_id: UUID, since: datetime) -> list[dict[str, Any]]: ...


def sitting_bands(rows: Sequence[_CheckRow]) -> dict[UUID, tuple[int, ...]]:
    """Each pupil's last check-in bands, oldest first. A sitting's band is the middle (lower
    median) of its standards' bands, leaving out standards with too few answers to judge."""
    by_sitting: dict[UUID, tuple[UUID, datetime, list[int]]] = {}
    for r in rows:
        if r.band is None or r.low_n:
            continue
        by_sitting.setdefault(r.sitting_id, (r.pupil_id, r.ended_at, []))[2].append(r.band)
    per_pupil: dict[UUID, list[tuple[datetime, int]]] = defaultdict(list)
    for pupil, ended, bands in by_sitting.values():
        per_pupil[pupil].append((ended, median_low(bands)))
    return {p: tuple(b for _, b in sorted(xs)[-CHECKINS_READ:]) for p, xs in per_pupil.items()}


class LearningSignals:
    def __init__(self, directory: Directory, work: WorkRecord, loop: LoopReads) -> None:
        self.directory, self.work, self.loop = directory, work, loop

    def signals(self, class_id: UUID, now: datetime) -> Sequence[PupilSignals]:
        c = self.directory.school_class(class_id)
        if c is None:
            return []
        roster = list(self.directory.pupils_in(class_id))
        if not roster:
            return []
        work = self.work.work_record(class_id, now - timedelta(days=14), now)
        bands = sitting_bands(self.loop.check_results_for(c.organisation_id, roster))
        days: dict[UUID, set[Any]] = defaultdict(set)
        for e in self.loop.evidence_for(c.organisation_id, roster, now - timedelta(days=28)):
            if e.tier == "practice":
                days[e.pupil_id].add(e.at.astimezone(DOHA).date())
        return [PupilSignals(pupil_id=p, tasks_due_14d=work.get(p, (0, 0))[0],
                             tasks_missed_14d=work.get(p, (0, 0))[1],
                             checkin_bands=bands.get(p, ()), practice_days_28d=len(days[p]))
                for p in roster]


class LoopAnswers:
    def __init__(self, loop: LoopReads) -> None:
        self.loop = loop

    def answers(self, class_id: UUID, source_ref: UUID, since: datetime
                ) -> Sequence[LiveAnswer]:
        return [LiveAnswer(pupil, str(q), order, answer, correct)
                for pupil, q, order, answer, correct
                in self.loop.live_answers(class_id, source_ref, since)]

    def sources(self, class_id: UUID, since: datetime) -> list[dict[str, Any]]:
        return self.loop.recent_assignments(class_id, since)


class NoSources:
    def sources(self, class_id: UUID, since: datetime) -> list[dict[str, Any]]:
        return []


# ---- late binding (app.main) ----------------------------------------------------------------

type Factory[T] = Callable[[Session, Any], T]
_signals: list[Factory[SignalSource]] = []
_answers: list[Factory[AnswerFeed]] = []
_sources: list[Factory[Any]] = []


def bind(signals: Factory[SignalSource], answers: Factory[AnswerFeed],
         sources: Factory[Any]) -> None:
    _signals[:], _answers[:], _sources[:] = [signals], [answers], [sources]


def signals_for(db: Session, schools: Any) -> SignalSource:
    return _signals[0](db, schools) if _signals else NoSignals()


def answers_for(db: Session, schools: Any) -> AnswerFeed:
    return _answers[0](db, schools) if _answers else NoAnswers()


def sources_for(db: Session, schools: Any) -> Any:
    return _sources[0](db, schools) if _sources else NoSources()
