"""Timetable service (Rasikh 2031 B1): the only way other modules and the API use the timetable.

Who may do what (invariant 7; anything else is NotFound, so ids cannot be probed):
- A school admin allocates teachers to a class and subject (this also assigns them to the class
  through WS3, which is what lets a teacher open the class), and runs staff CSV imports.
- A school admin or leader keeps the subjects, the bell schedule and the weekly timetable.
- Any staff member of the school reads the subjects, periods and whole-school timetable (cover).
- A teacher sees their own week and the classes they teach; a pupil sees their own classes; a
  parent sees their linked children's. Whether pupils and parents see teacher names is the
  setting `timetable.families_see_teacher` (off by default).

Rules this service keeps (each has a test): periods fall on the school's teaching days
(`timetable.school_days`) and never overlap within a day; a lesson goes in a lesson period of
the class's academic year; a class, a teacher and a room are never in two places at once (week
"all" clashes with A and B); week A/B is accepted only on a two-week cycle; ending an allocation
removes its lessons. Creating calls are idempotent (by natural key here, and by Idempotency-Key in
the API).
"""

import csv
import io
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import one_at_a_time
from app.modules.identity.models import User
from app.modules.identity.service import normalise_email
from app.modules.policy import loader
from app.modules.policy.catalogue_b1 import SCHOOL_DAY_SETS
from app.modules.policy.registry import Value
from app.modules.policy.store import ScopeChain
from app.modules.schools import service as schools_service
from app.modules.schools.access import Actor
from app.modules.schools.service import SchoolClass, Schools
from app.modules.standards.subjects import SUBJECTS
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.timetable import minutes, solver
from app.modules.timetable.models import (
    PERIOD_KINDS,
    WEEKS,
    Allocation,
    Period,
    Slot,
    StaffImport,
    Subject,
)

MAX_IMPORT_ROWS = 2000
IMPORT_ROLES = {"teacher": Role.TEACHER, "school_leader": Role.SCHOOL_LEADER,
                "school_admin": Role.SCHOOL_ADMIN, "welfare_team": Role.WELFARE_TEAM}
CODE_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")


class NotFound(LookupError):
    pass


class Refused(ValueError):
    """The request is understood but breaks a rule. `code` is stable for the web to translate."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class Clash(Refused):
    """Two lessons in one place at one time. `what` is class, teacher or room."""

    def __init__(self, what: str) -> None:
        super().__init__(f"clash_{what}", f"That {what} already has a lesson in that period.")
        self.what = what


@dataclass(frozen=True)
class PeriodIn:
    weekday: int
    seq: int
    label: str
    starts_at: time
    ends_at: time
    kind: str = "lesson"


def _now() -> datetime:
    return datetime.now(UTC)


def current_year(today: date) -> str:
    """The academic year a day falls in; Qatar's school year starts in August."""
    y = today.year if today.month >= 8 else today.year - 1
    return f"{y}-{y + 1}"


def _weeks_overlap(a: str, b: str) -> bool:
    return a == b or "all" in (a, b)


def _hhmm(t: time) -> str:
    return t.strftime("%H:%M")


def subject_json(s: Subject) -> dict[str, Any]:
    return {"id": str(s.id), "code": s.code, "name": s.name, "name_ar": s.name_ar,
            "standards_subject": s.standards_subject,
            "archived": s.archived_at is not None}


def period_json(p: Period) -> dict[str, Any]:
    return {"id": str(p.id), "weekday": p.weekday, "seq": p.seq, "label": p.label,
            "starts_at": _hhmm(p.starts_at), "ends_at": _hhmm(p.ends_at), "kind": p.kind}


@dataclass
class TimetableService:
    db: Session
    schools: Schools

    # ---- access ---------------------------------------------------------------------------

    def _school(self, actor: Actor, org_id: UUID, *, manage: bool = False,
                lead: bool = False) -> UUID:
        if self.schools.organisation(org_id) is None:
            raise NotFound("school")
        ok = (actor.manages_school(org_id) if manage
              else actor.leads_school(org_id) if lead else actor.is_staff_of(org_id))
        if not ok:
            raise NotFound("school")
        return org_id

    def _staff_class(self, actor: Actor, class_id: UUID) -> SchoolClass:
        try:
            row = self.schools.class_for(actor, class_id)
        except schools_service.NotFound as e:
            raise NotFound("class") from e
        return SchoolClass(row.id, row.organisation_id, row.name, row.grade, row.academic_year)

    def _class_by_id(self, org_id: UUID, class_id: UUID) -> SchoolClass:
        for c in self.schools.classes(org_id):
            if c.id == class_id:
                return c
        raise NotFound("class")

    def _setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        return self.schools.store.resolve(key, chain).value

    def _school_days(self, org_id: UUID) -> tuple[int, ...]:
        v = self._setting("timetable.school_days", self.schools.school_chain(org_id))
        return SCHOOL_DAY_SETS[str(v)]

    def _two_week(self, org_id: UUID) -> bool:
        chain = self.schools.school_chain(org_id)
        return self._setting("timetable.week_cycle", chain) == "two_week"

    def _families_see_teacher(self, org_id: UUID) -> bool:
        chain = self.schools.school_chain(org_id)
        return self._setting("timetable.families_see_teacher", chain) is True

    # ---- subjects -------------------------------------------------------------------------

    def subjects(self, actor: Actor, org_id: UUID, *, include_archived: bool = False
                 ) -> list[Subject]:
        self._school(actor, org_id)
        stmt = scoped(select(Subject), Subject.organisation_id, {org_id})
        if not include_archived:
            stmt = stmt.where(Subject.archived_at.is_(None))
        return list(self.db.scalars(stmt.order_by(Subject.name)))

    def add_subject(self, actor: Actor, org_id: UUID, *, code: str, name: str,
                    name_ar: str | None = None, standards_subject: str | None = None
                    ) -> Subject:
        self._school(actor, org_id, lead=True)
        code = code.strip().lower()
        if not CODE_RE.match(code):
            raise Refused("bad_code", "A subject code is lower-case letters, digits and _.")
        if standards_subject is not None and standards_subject not in SUBJECTS:
            raise Refused("unknown_standards_subject", "That standards subject is not known.")
        name = " ".join(name.split())
        if not 1 <= len(name) <= 80 or (name_ar is not None and len(name_ar.strip()) > 80):
            raise Refused("bad_name", "A subject name is 1 to 80 characters.")
        one_at_a_time(self.db, f"subject:{org_id}")
        existing = self.db.scalar(scoped(select(Subject), Subject.organisation_id, {org_id})
                                  .where(Subject.code == code))
        if existing is not None:
            existing.archived_at = None  # adding again brings an archived subject back
            self.db.flush()
            return existing
        row = Subject(organisation_id=org_id, code=code, name=name,
                      name_ar=(name_ar or "").strip() or None,
                      standards_subject=standards_subject)
        self.db.add(row)
        self.db.flush()
        return row

    def add_standard_subjects(self, actor: Actor, org_id: UUID) -> list[Subject]:
        """Add Rasikh's standards subjects (Arabic, English, maths, ...) as the school's subjects,
        each linked to its standards. Safe to repeat."""
        for s in SUBJECTS.values():
            self.add_subject(actor, org_id, code=s.code, name=s.name_en, name_ar=s.name_ar,
                             standards_subject=s.code)
        return self.subjects(actor, org_id)

    def archive_subject(self, actor: Actor, subject_id: UUID) -> Subject:
        row = self.db.get(Subject, subject_id)
        if row is None:
            raise NotFound("subject")
        self._school(actor, row.organisation_id, lead=True)
        in_use = self.db.scalar(select(func.count()).select_from(Allocation).where(
            Allocation.subject_id == row.id, Allocation.ended_at.is_(None)))
        if in_use:
            raise Refused("subject_in_use", "End the teaching allocations of this subject first.")
        if row.archived_at is None:
            row.archived_at = _now()
            self.db.flush()
        return row

    def _subject(self, org_id: UUID, subject_id: UUID) -> Subject:
        row = self.db.scalar(scoped(select(Subject), Subject.organisation_id, {org_id})
                             .where(Subject.id == subject_id))
        if row is None or row.archived_at is not None:
            raise NotFound("subject")
        return row

    # ---- allocations ----------------------------------------------------------------------

    def _active_allocations(self, org_id: UUID, class_ids: Iterable[UUID] | None = None,
                            teacher_id: UUID | None = None) -> list[Allocation]:
        stmt = scoped(select(Allocation), Allocation.organisation_id, {org_id}).where(
            Allocation.ended_at.is_(None))
        if class_ids is not None:
            stmt = stmt.where(Allocation.class_id.in_(list(class_ids)))
        if teacher_id is not None:
            stmt = stmt.where(Allocation.teacher_id == teacher_id)
        return list(self.db.scalars(stmt.order_by(Allocation.created_at)))

    def allocate(self, actor: Actor, class_id: UUID, *, subject_id: UUID, teacher_email: str,
                 periods_per_week: int) -> Allocation:
        """A school admin says who teaches this subject to this class. The teacher is assigned
        to the class through WS3 (so they can open it); repeating the call changes only the
        periods per week."""
        klass = self._staff_class(actor, class_id)
        if not actor.manages_school(klass.organisation_id):
            raise NotFound("class")
        if not 0 <= periods_per_week <= 40:
            raise Refused("bad_periods", "Periods a week is 0 to 40.")
        subject = self._subject(klass.organisation_id, subject_id)
        try:
            membership = self.schools.assign_teacher(actor, class_id, teacher_email)
        except schools_service.Invalid as e:
            raise Refused("not_a_teacher", str(e)) from e
        teacher_id = membership.person_id
        existing = self.db.scalar(select(Allocation).where(
            Allocation.class_id == class_id, Allocation.subject_id == subject.id,
            Allocation.teacher_id == teacher_id, Allocation.ended_at.is_(None)))
        if existing is not None:
            existing.periods_per_week = periods_per_week
            self.db.flush()
            return existing
        row = Allocation(organisation_id=klass.organisation_id, class_id=class_id,
                         subject_id=subject.id, teacher_id=teacher_id,
                         periods_per_week=periods_per_week, created_by=actor.person_id)
        self.db.add(row)
        self.db.flush()
        return row

    def end_allocation(self, actor: Actor, allocation_id: UUID) -> None:
        """Ends the allocation and removes its lessons from the timetable. The teacher stays
        assigned to the class in WS3 (they may teach it another subject); a school admin
        unassigns them there."""
        row = self.db.get(Allocation, allocation_id)
        if row is None or not actor.manages_school(row.organisation_id):
            raise NotFound("allocation")
        if row.ended_at is None:
            row.ended_at = _now()
            for s in self.db.scalars(select(Slot).where(Slot.allocation_id == row.id)):
                self.db.delete(s)
            self.db.flush()

    def _allocation_json(self, a: Allocation, subjects: dict[UUID, Subject],
                         labels: dict[UUID, str] | None, scheduled: int) -> dict[str, Any]:
        out: dict[str, Any] = {
            "id": str(a.id), "class_id": str(a.class_id),
            "subject": subject_json(subjects[a.subject_id]),
            "periods_per_week": a.periods_per_week, "scheduled": scheduled}
        if labels is not None:
            out["teacher_id"] = str(a.teacher_id)
            out["teacher"] = labels.get(a.teacher_id)
        return out

    def allocations(self, actor: Actor, class_id: UUID) -> list[dict[str, Any]]:
        klass = self._staff_class(actor, class_id)
        rows = self._active_allocations(klass.organisation_id, [class_id])
        return self._allocations_out(klass.organisation_id, rows)

    def _allocations_out(self, org_id: UUID, rows: Sequence[Allocation]) -> list[dict[str, Any]]:
        subjects = self._subjects_by_id(org_id, {a.subject_id for a in rows})
        labels = self.schools.staff_labels(a.teacher_id for a in rows)
        counts = self._scheduled_counts([a.id for a in rows])
        return [self._allocation_json(a, subjects, labels, counts.get(a.id, 0)) for a in rows]

    def _subjects_by_id(self, org_id: UUID, ids: Iterable[UUID]) -> dict[UUID, Subject]:
        ids = list(set(ids))
        if not ids:
            return {}
        stmt = scoped(select(Subject), Subject.organisation_id, {org_id}).where(
            Subject.id.in_(ids))
        return {s.id: s for s in self.db.scalars(stmt)}

    def _scheduled_counts(self, allocation_ids: Sequence[UUID]) -> dict[UUID, int]:
        """Lessons a week: a slot on every week counts 1; on week A or B, a half (rounded up per
        allocation), so a two-week cycle compares fairly with periods per week."""
        if not allocation_ids:
            return {}
        halves: dict[UUID, int] = {}
        for aid, week in self.db.execute(select(Slot.allocation_id, Slot.week).where(
                Slot.allocation_id.in_(list(allocation_ids)))):
            halves[aid] = halves.get(aid, 0) + (2 if week == "all" else 1)
        return {k: (v + 1) // 2 for k, v in halves.items()}

    # ---- periods (the bell schedule) -------------------------------------------------------

    def _periods(self, org_id: UUID, year: str) -> list[Period]:
        stmt = scoped(select(Period), Period.organisation_id, {org_id}).where(
            Period.academic_year == year)
        return list(self.db.scalars(stmt.order_by(Period.weekday, Period.seq)))

    def periods(self, actor: Actor, org_id: UUID, year: str) -> list[Period]:
        self._school(actor, org_id)
        return self._periods(org_id, year)

    def set_periods(self, actor: Actor, org_id: UUID, year: str, periods: Sequence[PeriodIn]
                    ) -> list[Period]:
        """Replace the school's bell schedule for a year. Periods are matched by weekday and
        place in the day, so lessons in a period whose times change stay in it. A period that
        still has lessons cannot be removed."""
        self._school(actor, org_id, lead=True)
        if len(periods) > 7 * 20:
            raise Refused("too_many_periods", "At most 20 periods a day.")
        days = set(self._school_days(org_id))
        seen: set[tuple[int, int]] = set()
        by_day: dict[int, list[PeriodIn]] = {}
        for p in periods:
            if p.weekday not in days:
                raise Refused("not_a_school_day", "That day is not one of the school's days.")
            if not 1 <= p.seq <= 20 or (p.weekday, p.seq) in seen:
                raise Refused("bad_seq", "Each period has its own place (1 to 20) in the day.")
            if p.starts_at >= p.ends_at:
                raise Refused("bad_times", "A period must end after it starts.")
            if p.kind not in PERIOD_KINDS:
                raise Refused("bad_kind", "A period is a lesson or a break.")
            label = " ".join(p.label.split())
            if not 1 <= len(label) <= 40:
                raise Refused("bad_label", "A period label is 1 to 40 characters.")
            seen.add((p.weekday, p.seq))
            by_day.setdefault(p.weekday, []).append(p)
        for day in by_day.values():
            day.sort(key=lambda p: p.starts_at)
            for a, b in zip(day, day[1:], strict=False):
                if b.starts_at < a.ends_at:
                    raise Refused("overlap", "Two periods on one day overlap.")
        existing = {(p.weekday, p.seq): p for p in self._periods(org_id, year)}
        for key, row in existing.items():
            if key not in seen or next(p for p in periods if (p.weekday, p.seq) == key
                                       ).kind != "lesson":
                used = self.db.scalar(select(func.count()).select_from(Slot).where(
                    Slot.period_id == row.id))
                if used:
                    raise Refused("period_in_use",
                                  "Move or remove the lessons in that period first.")
        for key, row in existing.items():
            if key not in seen:
                self.db.delete(row)
        self.db.flush()
        for p in periods:
            target = existing.get((p.weekday, p.seq))
            if target is None:
                target = Period(organisation_id=org_id, academic_year=year, weekday=p.weekday,
                                seq=p.seq)
                self.db.add(target)
            target.label, target.starts_at, target.ends_at, target.kind = (
                " ".join(p.label.split()), p.starts_at, p.ends_at, p.kind)
        self.db.flush()
        return self._periods(org_id, year)

    # ---- lessons in the timetable ---------------------------------------------------------

    def add_slot(self, actor: Actor, org_id: UUID, *, allocation_id: UUID, period_id: UUID,
                 week: str = "all", room: str | None = None) -> Slot:
        self._school(actor, org_id, lead=True)
        alloc = self.db.scalar(scoped(select(Allocation), Allocation.organisation_id, {org_id})
                               .where(Allocation.id == allocation_id,
                                      Allocation.ended_at.is_(None)))
        if alloc is None:
            raise NotFound("allocation or period")
        period, room = self._place(org_id, alloc, period_id, week, room)
        same = self._clash(alloc, period.id, week, room, moving=None)
        if same is not None:
            return same  # the same lesson again: idempotent
        row = Slot(organisation_id=org_id, academic_year=period.academic_year,
                   period_id=period.id, allocation_id=alloc.id, class_id=alloc.class_id,
                   teacher_id=alloc.teacher_id, week=week, room=room,
                   created_by=actor.person_id)
        self.db.add(row)
        self.db.flush()
        return row

    def _place(self, org_id: UUID, alloc: Allocation, period_id: UUID, week: str,
               room: str | None) -> tuple[Period, str | None]:
        """The period a lesson of `alloc` may go in, and the tidied room, or a refusal."""
        period = self.db.scalar(scoped(select(Period), Period.organisation_id, {org_id})
                                .where(Period.id == period_id))
        if period is None:
            raise NotFound("allocation or period")
        klass = self._class_by_id(org_id, alloc.class_id)
        if period.academic_year != klass.academic_year:
            raise Refused("wrong_year", "That period belongs to another school year.")
        if period.kind != "lesson":
            raise Refused("not_a_lesson_period", "Lessons go in lesson periods, not breaks.")
        if week not in WEEKS or (week != "all" and not self._two_week(org_id)):
            raise Refused("bad_week", "Week A and B are only for a two-week timetable.")
        room = " ".join(room.split()) if room else None
        if room is not None and len(room) > 40:
            raise Refused("bad_room", "A room name is at most 40 characters.")
        return period, room

    def _clash(self, alloc: Allocation, period_id: UUID, week: str, room: str | None, *,
               moving: UUID | None) -> Slot | None:
        """Raises Clash if the class, teacher or room is taken in that period; returns the same
        lesson if it is already there. `moving` is a lesson being moved, which never clashes
        with itself."""
        for s in self.db.scalars(select(Slot).where(Slot.period_id == period_id)):
            if s.id == moving or not _weeks_overlap(s.week, week):
                continue
            if s.allocation_id == alloc.id:
                if moving is None:
                    return s
                raise Clash("class")
            if s.class_id == alloc.class_id:
                raise Clash("class")
            if s.teacher_id == alloc.teacher_id:
                raise Clash("teacher")
            if room is not None and s.room is not None and s.room.casefold() == room.casefold():
                raise Clash("room")
        return None

    def move_slot(self, actor: Actor, slot_id: UUID, *, period_id: UUID,
                  week: str | None = None) -> Slot:
        """Move a placed lesson to another period (drag and drop on the school's week). The
        lesson keeps its id, room and allocation, so moving it to where it already is changes
        nothing (idempotent). The same clash rules as placing a lesson apply."""
        row = self.db.get(Slot, slot_id)
        if row is None or not actor.leads_school(row.organisation_id):
            raise NotFound("slot")
        week = week or row.week
        if row.period_id == period_id and row.week == week:
            return row
        alloc = self.db.get(Allocation, row.allocation_id)
        if alloc is None or alloc.ended_at is not None:
            raise NotFound("allocation")
        period, room = self._place(row.organisation_id, alloc, period_id, week, row.room)
        self._clash(alloc, period.id, week, room, moving=row.id)
        row.period_id, row.week = period.id, week
        self.db.flush()
        return row

    def remove_slot(self, actor: Actor, slot_id: UUID) -> None:
        row = self.db.get(Slot, slot_id)
        if row is None or not actor.leads_school(row.organisation_id):
            raise NotFound("slot")
        self.db.delete(row)
        self.db.flush()

    def _slots_out(self, org_id: UUID, slots: Sequence[Slot], *, with_teacher: bool
                   ) -> list[dict[str, Any]]:
        if not slots:
            return []
        periods = {p.id: p for p in self.db.scalars(select(Period).where(
            Period.id.in_({s.period_id for s in slots})))}
        allocs = {a.id: a for a in self.db.scalars(select(Allocation).where(
            Allocation.id.in_({s.allocation_id for s in slots})))}
        subjects = self._subjects_by_id(org_id, {a.subject_id for a in allocs.values()})
        classes = {c.id: c for c in self.schools.classes(org_id)}
        labels = self.schools.staff_labels(s.teacher_id for s in slots) if with_teacher else {}
        out = []
        for s in slots:
            p, a = periods[s.period_id], allocs[s.allocation_id]
            c = classes.get(s.class_id)
            item: dict[str, Any] = {
                "id": str(s.id), "period_id": str(p.id), "weekday": p.weekday, "seq": p.seq,
                "label": p.label, "starts_at": _hhmm(p.starts_at), "ends_at": _hhmm(p.ends_at),
                "week": s.week, "room": s.room, "class_id": str(s.class_id),
                "class_name": c.name if c else None, "allocation_id": str(a.id),
                "subject": subject_json(subjects[a.subject_id])}
            if with_teacher:
                item["teacher_id"] = str(s.teacher_id)
                item["teacher"] = labels.get(s.teacher_id)
            out.append(item)
        out.sort(key=lambda i: (i["weekday"], i["seq"], i["week"], i["class_name"] or ""))
        return out

    def _slots(self, org_id: UUID, year: str, *, class_ids: Iterable[UUID] | None = None,
               teacher_id: UUID | None = None) -> list[Slot]:
        stmt = scoped(select(Slot), Slot.organisation_id, {org_id}).where(
            Slot.academic_year == year)
        if class_ids is not None:
            stmt = stmt.where(Slot.class_id.in_(list(class_ids)))
        if teacher_id is not None:
            stmt = stmt.where(Slot.teacher_id == teacher_id)
        return list(self.db.scalars(stmt))

    def _week_view(self, org_id: UUID, year: str, slots: Sequence[Slot], *, with_teacher: bool
                   ) -> dict[str, Any]:
        return {"academic_year": year, "school_days": list(self._school_days(org_id)),
                "two_week": self._two_week(org_id),
                "periods": [period_json(p) for p in self._periods(org_id, year)],
                "lessons": self._slots_out(org_id, slots, with_teacher=with_teacher)}

    def school_timetable(self, actor: Actor, org_id: UUID, year: str) -> dict[str, Any]:
        """The whole school's week, for staff (cover and planning). Allocations are listed so a
        leader can place lessons."""
        self._school(actor, org_id)
        view = self._week_view(org_id, year, self._slots(org_id, year), with_teacher=True)
        classes = [c for c in self.schools.classes(org_id) if c.academic_year == year]
        view["classes"] = [{"id": str(c.id), "name": c.name, "grade": c.grade} for c in classes]
        view["allocations"] = self._allocations_out(
            org_id, self._active_allocations(org_id, [c.id for c in classes]))
        view["can_edit"] = actor.leads_school(org_id)
        view["can_allocate"] = actor.manages_school(org_id)
        return view

    # ---- views for teachers, pupils and parents --------------------------------------------

    def class_timetable(self, user_id: UUID, actor: Actor, class_id: UUID) -> dict[str, Any]:
        """A class's week. Staff who see the class, its pupils and their parents may read it."""
        klass, family = self._class_viewer(user_id, actor, class_id)
        with_teacher = not family or self._families_see_teacher(klass.organisation_id)
        slots = self._slots(klass.organisation_id, klass.academic_year, class_ids=[klass.id])
        return {"class_id": str(klass.id), "class_name": klass.name,
                **self._week_view(klass.organisation_id, klass.academic_year, slots,
                                  with_teacher=with_teacher)}

    def _class_viewer(self, user_id: UUID, actor: Actor, class_id: UUID
                      ) -> tuple[SchoolClass, bool]:
        try:
            return self._staff_class(actor, class_id), False
        except NotFound:
            pass
        pupil = self.schools.pupil_of(user_id)
        candidates = [pupil.id] if pupil is not None else [
            c.id for c in self.schools.children_of(user_id)]
        for pid in candidates:
            for c in self.schools.classes_of_pupil(pid):
                if c.id == class_id:
                    return c, True
        raise NotFound("class")

    def my_week(self, user_id: UUID, actor: Actor, year: str) -> dict[str, Any]:
        """A teacher's own lessons, or a pupil's (all their classes). One school: the first
        school the person belongs to; a person in two schools reads each class's page."""
        pupil = self.schools.pupil_of(user_id)
        if pupil is not None:
            classes = [c for c in self.schools.classes_of_pupil(pupil.id)
                       if c.academic_year == year]
            org = pupil.organisation_id
            slots = self._slots(org, year, class_ids=[c.id for c in classes])
            return {"role": "pupil", **self._week_view(
                org, year, slots, with_teacher=self._families_see_teacher(org))}
        orgs = sorted({m.organisation_id for m in actor.memberships
                       if m.role is Role.TEACHER}, key=str)
        if not orgs:
            raise NotFound("timetable")
        org = orgs[0]
        slots = self._slots(org, year, teacher_id=user_id)
        return {"role": "teacher", **self._week_view(org, year, slots, with_teacher=True)}

    def child_week(self, parent_id: UUID, pupil_id: UUID, year: str) -> dict[str, Any]:
        child = next((c for c in self.schools.children_of(parent_id) if c.id == pupil_id), None)
        if child is None:
            raise NotFound("pupil")
        org = child.organisation_id
        classes = [c for c in self.schools.classes_of_pupil(child.id) if c.academic_year == year]
        slots = self._slots(org, year, class_ids=[c.id for c in classes])
        return {"pupil_id": str(child.id), "display_name": child.display_name,
                **self._week_view(org, year, slots,
                                  with_teacher=self._families_see_teacher(org))}

    # ---- the solver -------------------------------------------------------------------------

    def solve(self, actor: Actor, org_id: UUID, year: str, *, apply: bool) -> dict[str, Any]:
        """Places every allocation's remaining lessons clash-free (solver-v1). A preview
        (apply=False) changes nothing; applying adds the proposed lessons, each checked again
        like a hand-placed one. Solving again after applying adds nothing (idempotent)."""
        self._school(actor, org_id, lead=True)
        classes = {c.id: c for c in self.schools.classes(org_id) if c.academic_year == year}
        allocs = self._active_allocations(org_id, list(classes))
        done = self._scheduled_counts([a.id for a in allocs])
        needs = [solver.Need(a.id, a.class_id, a.teacher_id,
                             max(0, a.periods_per_week - done.get(a.id, 0))) for a in allocs]
        periods = [solver.P(p.id, p.weekday, p.seq) for p in self._periods(org_id, year)
                   if p.kind == "lesson"]
        busy: list[tuple[UUID, UUID]] = []
        for s in self._slots(org_id, year):
            busy += [(s.period_id, s.class_id), (s.period_id, s.teacher_id)]
        result = solver.solve(periods, needs, busy, self._school_days(org_id))
        if apply:
            for aid, pid in result.placed:
                self.add_slot(actor, org_id, allocation_id=aid, period_id=pid)
        by_alloc = {a.id: a for a in allocs}
        subjects = self._subjects_by_id(org_id, {a.subject_id for a in allocs})
        plabel = {p.id: p for p in self._periods(org_id, year)}
        return {
            "method": result.method, "applied": apply,
            "placed": [{"allocation_id": str(aid), "period_id": str(pid),
                        "weekday": plabel[pid].weekday, "seq": plabel[pid].seq,
                        "class_name": classes[by_alloc[aid].class_id].name,
                        "subject": subject_json(subjects[by_alloc[aid].subject_id])}
                       for aid, pid in result.placed],
            "unplaced": [{"allocation_id": str(aid), "lessons": n,
                          "class_name": classes[by_alloc[aid].class_id].name,
                          "subject": subject_json(subjects[by_alloc[aid].subject_id])}
                         for aid, n in sorted(result.unplaced.items(), key=lambda x: str(x[0]))],
        }

    # ---- weekly minutes against the ministry's rules (MOE-4) --------------------------------

    def _minutes_rows(self, org_id: UUID, classes: Sequence[SchoolClass], year: str
                      ) -> list[dict[str, Any]]:
        rule_set = str(self._setting("timetable.minutes_rules",
                                     self.schools.school_chain(org_id)))
        slots = self._slots(org_id, year, class_ids=[c.id for c in classes])
        periods = {p.id: p for p in self._periods(org_id, year)}
        allocs = {a.id: a for a in self.db.scalars(select(Allocation).where(
            Allocation.id.in_({s.allocation_id for s in slots})))} if slots else {}
        subjects = self._subjects_by_id(org_id, {a.subject_id for a in allocs.values()})
        out = []
        for c in classes:
            lessons = []
            for s in slots:
                if s.class_id != c.id:
                    continue
                p = periods[s.period_id]
                length = ((p.ends_at.hour * 60 + p.ends_at.minute)
                          - (p.starts_at.hour * 60 + p.starts_at.minute))
                subj = subjects[allocs[s.allocation_id].subject_id]
                lessons.append((subj.standards_subject, length, s.week))
            planned = minutes.weekly_minutes(lessons)
            out.append({"class_id": str(c.id), "class_name": c.name, "grade": c.grade,
                        "minutes": planned, "rule_set": rule_set,
                        "checks": minutes.check(rule_set, c.grade, year, planned)})
        return out

    def minutes_report(self, actor: Actor, org_id: UUID, year: str) -> dict[str, Any]:
        """The school's report: each class's planned weekly minutes per subject, checked
        against the ministry's rules. For leaders; a planning aid, not a judgement."""
        self._school(actor, org_id, lead=True)
        classes = [c for c in self.schools.classes(org_id) if c.academic_year == year]
        rows = self._minutes_rows(org_id, classes, year)
        short = sum(1 for r in rows for ch in r["checks"] if ch["status"] == "short")
        return {"academic_year": year, "method": minutes.METHOD, "classes": rows,
                "short": short}

    def class_overview(self, actor: Actor, class_id: UUID) -> dict[str, Any]:
        """The class page's overview tab, for staff who see the class: who teaches what, how
        many lessons are placed against the periods agreed, and the class's week."""
        klass = self._staff_class(actor, class_id)
        org = klass.organisation_id
        allocs = self._active_allocations(org, [klass.id])
        slots = self._slots(org, klass.academic_year, class_ids=[klass.id])
        return {"class": {"id": str(klass.id), "name": klass.name, "grade": klass.grade,
                          "academic_year": klass.academic_year,
                          "organisation_id": str(org)},
                "pupils": len(self.schools.pupils_in(klass.id)),
                "subjects": self._allocations_out(org, allocs),
                "can_allocate": actor.manages_school(org),
                "can_edit_timetable": actor.leads_school(org),
                "teaches": actor.teaches(klass.id),
                "minutes": self._minutes_rows(org, [klass], klass.academic_year)[0],
                "timetable": self._week_view(org, klass.academic_year, slots,
                                             with_teacher=True)}

    # ---- staff CSV import ------------------------------------------------------------------

    def import_staff(self, actor: Actor, org_id: UUID, csv_text: str, *, apply: bool
                     ) -> StaffImport:
        """Staff from a CSV with the header `email,role` and, optionally, `name` (as the school
        shows them) and `class,subject,periods_per_week` to allocate a teacher. A preview
        (apply=False) changes nothing; applying grants the roles and allocations of the rows
        without problems. Every run is recorded with row numbers and problem codes only."""
        self._school(actor, org_id, manage=True)
        rows, problems = self._parse(csv_text)
        classes = [c for c in self.schools.classes(org_id)]
        subjects = {s.code: s for s in self.subjects(actor, org_id)}
        names: dict[int, str] = {}
        planned: list[tuple[int, str, Role, SchoolClass | None, Subject | None, int]] = []
        seen: set[tuple[str, str, str, str]] = set()
        for n, r in rows:
            code = self._check_row(r, classes, subjects, seen)
            if code is not None:
                problems.append({"row": n, "code": code})
                continue
            klass = self._match_class(r.get("class", ""), classes)
            subj = subjects.get(r.get("subject", "").strip().lower())
            periods = int(r.get("periods_per_week") or 0)
            names[n] = r.get("name", "")
            planned.append((n, r["email"].strip(), IMPORT_ROLES[r["role"].strip().lower()],
                            klass, subj, periods))
        if apply:
            for n, email, role, klass, subj, periods in planned:
                try:
                    self.schools.grant_staff(actor, org_id, email, role, names[n])
                    if klass is not None and subj is not None:
                        self.allocate(actor, klass.id, subject_id=subj.id, teacher_email=email,
                                      periods_per_week=periods)
                except (schools_service.Invalid, Refused):
                    problems.append({"row": n, "code": "not_applied"})
        problems.sort(key=lambda p: (p["row"], p["code"]))
        failed_rows = {p["row"] for p in problems}
        record = StaffImport(organisation_id=org_id, created_by=actor.person_id, applied=apply,
                             rows_total=len(rows),
                             rows_ok=sum(1 for n, _ in rows if n not in failed_rows),
                             problems=problems)
        self.db.add(record)
        self.db.flush()
        return record

    def imports(self, actor: Actor, org_id: UUID) -> list[StaffImport]:
        self._school(actor, org_id, manage=True)
        stmt = scoped(select(StaffImport), StaffImport.organisation_id, {org_id})
        return list(self.db.scalars(stmt.order_by(StaffImport.created_at.desc()).limit(20)))

    @staticmethod
    def _parse(csv_text: str) -> tuple[list[tuple[int, dict[str, str]]], list[dict[str, Any]]]:
        text = csv_text.lstrip("﻿")
        reader = csv.DictReader(io.StringIO(text))
        header = [h.strip().lower() for h in (reader.fieldnames or [])]
        if "email" not in header or "role" not in header:
            return [], [{"row": 1, "code": "missing_header"}]
        reader.fieldnames = header
        rows: list[tuple[int, dict[str, str]]] = []
        for i, raw in enumerate(reader, start=2):  # row 1 is the header
            r = {k: (v or "").strip() for k, v in raw.items() if isinstance(k, str)}
            if not any(r.values()):
                continue
            if len(rows) >= MAX_IMPORT_ROWS:
                return rows, [{"row": i, "code": "too_many_rows"}]
            rows.append((i, r))
        return rows, []

    @staticmethod
    def _match_class(name: str, classes: Sequence[SchoolClass]) -> SchoolClass | None:
        key = " ".join(name.split()).casefold()
        if not key:
            return None
        found = [c for c in classes if " ".join(c.name.split()).casefold() == key]
        return found[0] if len(found) == 1 else None

    def _check_row(self, r: dict[str, str], classes: Sequence[SchoolClass],
                   subjects: dict[str, Subject], seen: set[tuple[str, str, str, str]]
                   ) -> str | None:
        try:
            email = normalise_email(r.get("email", ""))
        except ValueError:
            return "bad_email"
        role = r.get("role", "").strip().lower()
        if role not in IMPORT_ROLES:
            return "bad_role"
        user = self.db.scalar(select(User).where(func.lower(User.email) == email))
        if user is None or user.status in ("suspended", "closed"):
            return "no_account"
        if user.email.endswith("@" + schools_service.PUPIL_EMAIL_DOMAIN):
            return "pupil_account"
        cls_name, subj_code = r.get("class", ""), r.get("subject", "").strip().lower()
        periods = r.get("periods_per_week", "")
        if cls_name or subj_code:
            if role != "teacher":
                return "allocation_needs_teacher"
            if not cls_name or not subj_code:
                return "class_and_subject_together"
            key = " ".join(cls_name.split()).casefold()
            matches = [c for c in classes if " ".join(c.name.split()).casefold() == key]
            if not matches:
                return "class_unknown"
            if len(matches) > 1:
                return "class_ambiguous"
            if subj_code not in subjects:
                return "subject_unknown"
            if periods and (not periods.isdigit() or not 0 <= int(periods) <= 40):
                return "bad_periods"
        k = (email, role, " ".join(cls_name.split()).casefold(), subj_code)
        if k in seen:
            return "duplicate_row"
        seen.add(k)
        return None


def import_json(r: StaffImport) -> dict[str, Any]:
    return {"id": str(r.id), "applied": r.applied, "rows_total": r.rows_total,
            "rows_ok": r.rows_ok, "problems": r.problems,
            "created_at": r.created_at.isoformat() if r.created_at else None}
