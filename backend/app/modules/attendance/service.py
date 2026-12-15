"""Attendance service (Rasikh 2031 B1): the register and the legal absence-notice workflow.

Law 25 of 2001 on compulsory education makes the school tell the guardian when a child is absent
without excuse, and the ministry if it continues (LIC-6). Rasikh does this only where a school
switches `attendance.enabled` on; otherwise every call is refused, so no half register exists.

Rules this service keeps (each has a test):
- Teachers who see a class (WS3) take its register; leaders see the school's notices and record
  that a ministry notice was sent; a parent sees only their own child's days. Anything else is
  NotFound (invariant 7).
- A register day is never in the future (server clock, school time zone; invariant 5).
- A pupil's day is present if any class marked them present or late, excused if a class excused
  them and none marked them present, and absent otherwise. A run is the latest days in a row the
  pupil was absent, counting only days a register was taken for them.
- A run of `attendance.guardian_notice_after_days` sends one guardian notice in the app to every
  linked parent (the notifier keeps quiet hours); a run longer by
  `attendance.ministry_notice_after_days` logs one ministry notice as due. Saving the same register
  twice sends nothing new (invariant 6). Excusing the days cancels a ministry notice still due.
- Reasons are short codes, never health detail. Nothing here is reported evidence or a rating.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.attendance.models import REASONS, STATUSES, Mark, Notice
from app.modules.contracts.notify import Urgency, notifier
from app.modules.contracts.privacy import log_access
from app.modules.policy import loader
from app.modules.policy.registry import Value
from app.modules.schools import service as schools_service
from app.modules.schools.access import Actor
from app.modules.schools.service import Schools
from app.modules.tenancy.query import scoped

SCHOOL_TZ = ZoneInfo("Asia/Qatar")
METHOD = "absence-run-v1"


class NotFound(LookupError):
    pass


class Refused(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class MarkIn:
    pupil_id: UUID
    status: str
    reason: str | None = None


def school_today(now: datetime) -> date:
    return now.astimezone(SCHOOL_TZ).date()


def notice_json(n: Notice, names: dict[UUID, str] | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": str(n.id), "pupil_id": str(n.pupil_id), "kind": n.kind,
        "absence_from": n.absence_from.isoformat(), "days": n.days, "status": n.status,
        "channel": n.channel, "reference": n.reference,
        "sent_at": n.sent_at.isoformat() if n.sent_at else None}
    if names is not None:
        out["display_name"] = names.get(n.pupil_id)
    return out


@dataclass
class AttendanceService:
    db: Session
    schools: Schools

    # ---- settings and access --------------------------------------------------------------

    def _setting(self, key: str, org_id: UUID) -> Value:
        loader.load()
        return self.schools.store.resolve(key, self.schools.school_chain(org_id)).value

    def enabled(self, org_id: UUID) -> bool:
        return self._setting("attendance.enabled", org_id) is True

    def _require_on(self, org_id: UUID) -> None:
        if not self.enabled(org_id):
            raise Refused("attendance_off", "This school does not take the register in Rasikh.")

    def _int(self, key: str, org_id: UUID) -> int:
        v = self._setting(key, org_id)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def _class(self, actor: Actor, class_id: UUID) -> tuple[UUID, UUID]:
        try:
            row = self.schools.class_for(actor, class_id)
        except schools_service.NotFound as e:
            raise NotFound("class") from e
        return row.id, row.organisation_id

    # ---- the register ---------------------------------------------------------------------

    def register(self, actor: Actor, class_id: UUID, day: date) -> dict[str, Any]:
        cid, org = self._class(actor, class_id)
        self._require_on(org)
        pupils = self.schools.roster(actor, cid)
        marks = {m.pupil_id: m for m in self.db.scalars(
            scoped(select(Mark), Mark.organisation_id, {org})
            .where(Mark.class_id == cid, Mark.day == day))}
        shown = [p for p in pupils if p.left_at is None]
        log_access(self.db, viewer_id=actor.person_id, pupil_ids=[p.id for p in shown],
                   what="b1.register", organisation_id=org, object_id=cid)
        return {"class_id": str(cid), "day": day.isoformat(), "taken": bool(marks),
                "statuses": list(STATUSES), "reasons": list(REASONS),
                "pupils": [{"pupil_id": str(p.id), "display_name": p.display_name,
                            "status": marks[p.id].status if p.id in marks else None,
                            "reason": marks[p.id].reason if p.id in marks else None}
                           for p in shown]}

    def take_register(self, actor: Actor, class_id: UUID, day: date, marks: Sequence[MarkIn],
                      now: datetime) -> dict[str, Any]:
        cid, org = self._class(actor, class_id)
        self._require_on(org)
        if day > school_today(now):
            raise Refused("future_day", "The register cannot be taken for a day to come.")
        on_roll = {p.id for p in self.schools.roster(actor, cid) if p.left_at is None}
        for m in marks:
            if m.pupil_id not in on_roll:
                raise NotFound("pupil")
            if m.status not in STATUSES:
                raise Refused("bad_status", "Unknown attendance status.")
            if m.reason is not None and (m.reason not in REASONS or m.status == "present"):
                raise Refused("bad_reason", "A reason goes with an absence or lateness.")
        existing = {r.pupil_id: r for r in self.db.scalars(
            select(Mark).where(Mark.class_id == cid, Mark.day == day))}
        for m in marks:
            row = existing.get(m.pupil_id)
            if row is None:
                self.db.add(Mark(organisation_id=org, class_id=cid, pupil_id=m.pupil_id,
                                 day=day, status=m.status, reason=m.reason,
                                 recorded_by=actor.person_id))
            elif (row.status, row.reason) != (m.status, m.reason):
                row.status, row.reason, row.recorded_by = m.status, m.reason, actor.person_id
                row.recorded_at = now
        self.db.flush()
        notices = self.review(org, [m.pupil_id for m in marks], now)
        return {**self.register(actor, cid, day),
                "notices": [notice_json(n) for n in notices]}

    # ---- absence runs and notices ---------------------------------------------------------

    def _days(self, pupil_id: UUID) -> list[tuple[date, str]]:
        """(day, present | excused | absent) for each register day, latest first."""
        by_day: dict[date, set[str]] = defaultdict(set)
        for d, s in self.db.execute(select(Mark.day, Mark.status).where(
                Mark.pupil_id == pupil_id)):
            by_day[d].add(s)
        out = []
        for d in sorted(by_day, reverse=True):
            st = by_day[d]
            out.append((d, "present" if st & {"present", "late"}
                        else "excused" if "excused" in st else "absent"))
        return out

    def run_of(self, pupil_id: UUID) -> tuple[int, date | None]:
        n, first = 0, None
        for d, s in self._days(pupil_id):
            if s != "absent":
                break
            n, first = n + 1, d
        return n, first

    def review(self, org_id: UUID, pupil_ids: Sequence[UUID], now: datetime) -> list[Notice]:
        """Sends or logs the notices each pupil's current run calls for; returns new notices."""
        if not self.enabled(org_id):
            return []
        g = self._int("attendance.guardian_notice_after_days", org_id)
        m = self._int("attendance.ministry_notice_after_days", org_id)
        created: list[Notice] = []
        for pid in sorted(set(pupil_ids), key=str):
            n, first = self.run_of(pid)
            for due in self.db.scalars(select(Notice).where(
                    Notice.pupil_id == pid, Notice.kind == "ministry", Notice.status == "due")):
                if first != due.absence_from or n < g + m:
                    due.status = "cancelled"  # the days were excused or the run ended early
            if first is None or n < g:
                continue
            guardian = self._notice(org_id, pid, "guardian", first, n)
            if guardian is not None:
                self._tell_guardians(org_id, guardian, now)
                created.append(guardian)
            if n >= g + m:
                ministry = self._notice(org_id, pid, "ministry", first, n)
                if ministry is not None:
                    created.append(ministry)
        self.db.flush()
        return created

    def _notice(self, org_id: UUID, pupil_id: UUID, kind: str, first: date, n: int
                ) -> Notice | None:
        row = self.db.scalar(select(Notice).where(
            Notice.pupil_id == pupil_id, Notice.kind == kind, Notice.absence_from == first))
        if row is not None:
            if row.status != "cancelled":
                row.days = max(row.days, n)
                return None
            row.status, row.days = "due", n  # the run is back: the notice is due again
            return row
        row = Notice(organisation_id=org_id, pupil_id=pupil_id, kind=kind, absence_from=first,
                     days=n, status="due")
        self.db.add(row)
        self.db.flush()
        return row

    def _tell_guardians(self, org_id: UUID, notice: Notice, now: datetime) -> None:
        parents = self.schools.parents_of(notice.pupil_id)
        send = notifier(self.db)
        for parent in parents:
            send.send(parent, "b1.absence_guardian",
                      {"pupil_id": str(notice.pupil_id), "from": notice.absence_from.isoformat(),
                       "days": notice.days},
                      Urgency.TIMELY,
                      dedupe_key=f"b1.absence:{notice.pupil_id}:{notice.absence_from}",
                      organisation_id=org_id)
        if parents:
            notice.status, notice.channel, notice.sent_at = "sent", "app", now
        # With no linked parent the notice stays due, for the school to send by letter.

    def notices(self, actor: Actor, org_id: UUID, *, open_only: bool = True
                ) -> list[dict[str, Any]]:
        if not actor.leads_school(org_id):
            raise NotFound("school")
        self._require_on(org_id)
        stmt = scoped(select(Notice), Notice.organisation_id, {org_id})
        if open_only:
            stmt = stmt.where(Notice.status == "due")
        rows = list(self.db.scalars(stmt.order_by(Notice.created_at.desc()).limit(200)))
        names = self.schools.pupil_names(org_id, (r.pupil_id for r in rows))
        log_access(self.db, viewer_id=actor.person_id,
                   pupil_ids=sorted({r.pupil_id for r in rows}, key=str),
                   what="b1.absence_notices", organisation_id=org_id)
        return [notice_json(r, names) for r in rows]

    def record_sent(self, actor: Actor, notice_id: UUID, *, channel: str, reference: str | None,
                    now: datetime) -> Notice:
        """A leader records that the school sent a notice itself (a ministry notice, or a
        guardian letter where no parent is linked). Recording it again changes nothing."""
        row = self.db.get(Notice, notice_id)
        if row is None or not actor.leads_school(row.organisation_id):
            raise NotFound("notice")
        if channel not in ("letter", "sms", "ministry_system", "app"):
            raise Refused("bad_channel", "Unknown channel.")
        if row.status == "cancelled":
            raise Refused("cancelled", "This notice was cancelled when the days were excused.")
        if row.status == "due":
            row.status, row.channel, row.reference = "sent", channel, (reference or None)
            row.sent_at, row.sent_by = now, actor.person_id
            self.db.flush()
        return row

    def child_days(self, parent_id: UUID, pupil_id: UUID) -> dict[str, Any]:
        child = next((c for c in self.schools.children_of(parent_id) if c.id == pupil_id), None)
        if child is None:
            raise NotFound("pupil")
        self._require_on(child.organisation_id)
        days = self._days(child.id)[:60]
        return {"pupil_id": str(child.id), "method": METHOD,
                "days": [{"day": d.isoformat(), "status": s} for d, s in days]}


def utcnow() -> datetime:
    return datetime.now(UTC)
