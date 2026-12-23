"""Continuity service (B8): closure mode. The only way other modules and the API use it.

Rules this service keeps (each has a test):
- Only a school leader or admin declares or ends a closure; teachers run their classes' remote
  timetable; pupils and parents see only their own classes (invariant 7; otherwise "not found").
- One switch: declaring turns each class's timetable for the closure days into short live lessons
  (capped per day by stage, `continuity.*`) and self-paced sessions, tells every linked family at
  once (urgent, through quiet hours), and, if the school set a default provider, creates the live
  links.
- The reachability check is a tap ("here today", with an optional practical need), a staff phone
  call, or joining a live lesson. After the cut-off hour, pupils not heard from are listed for a
  phone call; after several school days in a row, the welfare team gets one concern (B6) to
  follow up. No feelings asked, no free text, no automated label.
- Packs (pack-v1) are per class, carry the lessons' standard tags, and contain no pupil data.
- Server time only (invariant 5); creating calls are idempotent by client key (invariant 6).
"""

import hashlib
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.admin_audit import service as audit
from app.modules.continuity import packs
from app.modules.continuity.models import (
    NEEDS,
    REACH_RETENTION_DAYS,
    REASONS,
    RECAP_MAX,
    WORK_KEY_MAX,
    Closure,
    LessonPack,
    PackWork,
    ReachCheck,
    RemoteSession,
    WelfareFlag,
)
from app.modules.continuity.ports import LESSONS, TIMETABLE
from app.modules.contracts import notify, safeguarding
from app.modules.contracts.files import LESSON_PACK_TYPE, FileScope, file_store
from app.modules.contracts.privacy import log_access
from app.modules.contracts.standards_tags import StandardTag, tag_object
from app.modules.learning_loop.wellbeing import SCHOOL_TZ
from app.modules.meetings import service as meetings_service
from app.modules.meetings.ports import Directory, PolicySettings
from app.modules.meetings.service import Forbidden, MeetingsService, NotFound, Refused
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped

__all__ = ["ContinuityService", "Forbidden", "NotFound", "Refused"]

MAX_CLOSURE_DAYS = 60
MAX_PACK_DAYS = 21
WORK_BATCH = 100
WORK_MAX_BYTES = 5 * 1024 * 1024  # one page: strokes, text or a phone photo
WEEKEND = (4, 5)  # Friday and Saturday in Qatar
LEADERS = (Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)


def local_day(now: datetime) -> date:
    return now.astimezone(SCHOOL_TZ).date()


def school_days(start: date, end: date) -> list[date]:
    out, d = [], start
    while d <= end:
        if d.weekday() not in WEEKEND:
            out.append(d)
        d += timedelta(days=1)
    return out


def _day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time(0), SCHOOL_TZ)
    return start.astimezone(UTC), (start + timedelta(days=1)).astimezone(UTC)


def _tag_strings(tags: Sequence[StandardTag]) -> list[str]:
    return sorted({f"{t.framework_id}:{t.standard_code}" for t in tags})


def _tags(strings: Sequence[str]) -> list[StandardTag]:
    out = []
    for s in strings:
        fw, _, code = s.partition(":")
        out.append(StandardTag(uuid.UUID(fw), code))
    return out


def _https(url: str | None) -> str | None:
    if url is None or not url.strip():
        return None
    url = url.strip()
    if not url.startswith("https://") or len(url) > 500 or " " in url:
        raise Refused("a recorded explanation must be an https link")
    return url


@dataclass
class ContinuityService:
    db: Session
    directory: Directory
    store: SettingStore
    meetings: MeetingsService

    def __post_init__(self) -> None:
        self.settings = PolicySettings(self.store)

    # ---- authorisation ---------------------------------------------------------------------

    def _leader(self, actor_id: UUID, org_id: UUID) -> None:
        self.meetings.school_role(actor_id, org_id, *LEADERS)

    def _closure(self, closure_id: UUID) -> Closure:
        c = self.db.get(Closure, closure_id)
        if c is None:
            raise NotFound("closure")
        return c

    def _session(self, session_id: UUID) -> RemoteSession:
        s = self.db.get(RemoteSession, session_id)
        if s is None:
            raise NotFound("session")
        return s

    def view_class(self, actor_id: UUID, class_id: UUID, *, pupil_id: UUID | None = None,
                   parent: bool = False) -> SchoolClass:
        """Staff of the class, the pupil in it, or (with `parent`) a parent of that pupil."""
        if pupil_id is None:
            return self.meetings.staff_class(actor_id, class_id)
        if parent:
            self.meetings.parent_child(actor_id, pupil_id)
        return self.meetings.pupil_class(pupil_id, class_id)

    # ---- closures --------------------------------------------------------------------------

    def classes_of(self, closure: Closure) -> list[UUID]:
        if closure.class_ids:
            return [UUID(c) for c in closure.class_ids]
        return list(self.directory.classes_of_school(closure.organisation_id))

    def _covers(self, closure: Closure, class_id: UUID, day: date) -> bool:
        return (closure.status == "active" and closure.starts_on <= day <= closure.ends_on
                and (not closure.class_ids or str(class_id) in closure.class_ids))

    def active_for(self, class_id: UUID, day: date) -> Closure | None:
        c = self.directory.school_class(class_id)
        if c is None:
            return None
        rows = self.db.scalars(scoped(select(Closure), Closure.organisation_id,
                                      {c.organisation_id})
                               .where(Closure.status == "active", Closure.starts_on <= day,
                                      Closure.ends_on >= day))
        return next((r for r in rows if self._covers(r, class_id, day)), None)

    def last_for(self, class_id: UUID, day: date, within: int = 30) -> Closure | None:
        """The class's latest closure that is over, if it ended in the last `within` days: the
        time to plan the return to school."""
        c = self.directory.school_class(class_id)
        if c is None:
            return None
        rows = self.db.scalars(scoped(select(Closure), Closure.organisation_id,
                                      {c.organisation_id})
                               .where(Closure.starts_on <= day,
                                      Closure.ends_on >= day - timedelta(days=within))
                               .order_by(Closure.starts_on.desc()))
        return next((r for r in rows if class_id in self.classes_of(r)
                     and (r.status != "active" or r.ends_on < day)), None)

    def declare(self, actor_id: UUID, org_id: UUID, *, starts_on: date, ends_on: date,
                reason: str, class_ids: Sequence[UUID], client_key: str,
                now: datetime) -> Closure:
        self._leader(actor_id, org_id)
        existing = self.db.scalar(scoped(select(Closure), Closure.organisation_id, {org_id})
                                  .where(Closure.client_key == client_key))
        if existing is not None:
            return existing
        if reason not in REASONS:
            raise Refused("unknown reason")
        if starts_on < local_day(now) or ends_on < starts_on:
            raise Refused("a closure runs from today or a later day")
        if (ends_on - starts_on).days >= MAX_CLOSURE_DAYS:
            raise Refused(f"declare at most {MAX_CLOSURE_DAYS} days at a time")
        for cid in class_ids:
            c = self.directory.school_class(cid)
            if c is None or c.organisation_id != org_id:
                raise NotFound("class")
        wanted = set(class_ids) or set(self.directory.classes_of_school(org_id))
        for other in self.db.scalars(scoped(select(Closure), Closure.organisation_id, {org_id})
                                     .where(Closure.status == "active",
                                            Closure.starts_on <= ends_on,
                                            Closure.ends_on >= starts_on)):
            if wanted & set(self.classes_of(other)):
                raise Refused("these classes already have a closure on those days")
        closure = Closure(organisation_id=org_id, starts_on=starts_on, ends_on=ends_on,
                          reason=reason, class_ids=sorted(str(c) for c in class_ids),
                          client_key=client_key, declared_by=actor_id)
        self.db.add(closure)
        self.db.flush()
        for cid in sorted(wanted, key=str):
            self._build_timetable(closure, cid, now)
        closure.families_notified = self._notify(closure, "b8.closure_declared",
                                                 notify.Urgency.URGENT)
        self.db.flush()
        audit.record(self.db, actor_id, "closure_declared", "continuity_closure", str(closure.id),
                     {"starts_on": starts_on.isoformat(), "ends_on": ends_on.isoformat(),
                      "reason": reason, "classes": len(wanted)})
        return closure

    def _live_cap(self, grade: int, chain: ScopeChain) -> int:
        key = ("continuity.live_minutes_per_day_kg_3" if grade <= 3 else
               "continuity.live_minutes_per_day_4_6" if grade <= 6 else
               "continuity.live_minutes_per_day_7_12")
        return self.settings.int(key, chain)

    def _build_timetable(self, closure: Closure, class_id: UUID, now: datetime) -> None:
        c = self.directory.school_class(class_id)
        if c is None:
            return
        chain = self.directory.scope_chain(class_id)
        cap = self._live_cap(c.grade, chain)
        session_max = self.settings.int("continuity.live_session_max_minutes", chain)
        provider = str(self.settings.get("continuity.default_provider", chain))
        source = TIMETABLE.get()
        for day in school_days(closure.starts_on, closure.ends_on):
            used = 0
            for slot in sorted(source.slots_for(self.db, class_id, day),
                               key=lambda s: s.starts_at):
                length = int((slot.ends_at - slot.starts_at).total_seconds() // 60)
                live_len = min(length, session_max)
                live = length > 0 and used + live_len <= cap
                if live:
                    used += live_len
                s = RemoteSession(
                    organisation_id=closure.organisation_id, closure_id=closure.id,
                    class_id=class_id, day=day, slot_ref=slot.slot_ref[:64],
                    subject=slot.subject[:40], title=f"{c.name} · {slot.subject}"[:120],
                    starts_at=slot.starts_at,
                    ends_at=(slot.starts_at + timedelta(minutes=live_len)) if live
                    else slot.ends_at,
                    mode="live" if live else "self_paced", teacher_id=slot.teacher_id,
                    standard_tags=_tag_strings(slot.tags), status="planned")
                self.db.add(s)
                self.db.flush()
                if slot.tags:
                    tag_object(self.db, "b8.remote_session", s.id, list(slot.tags),
                               organisation_id=closure.organisation_id)
                if live and provider != "none" and slot.teacher_id and s.starts_at > now:
                    self._auto_link(s, provider, now)

    def _auto_link(self, s: RemoteSession, provider: str, now: datetime) -> None:
        """Best effort: a provider that fails leaves the session for the teacher to link."""
        if s.teacher_id is None:
            return
        try:
            with self.db.begin_nested():
                m = self.meetings.schedule(s.teacher_id, s.class_id, provider=provider,
                                           starts_at=s.starts_at, ends_at=s.ends_at,
                                           client_key=f"b8:{s.id}", now=now, title=s.title)
                s.meeting_id = m.id
        except (Forbidden, NotFound, Refused, meetings_service.ProviderUnavailable):
            pass

    def _parents(self, closure: Closure) -> list[UUID]:
        pupils: set[UUID] = set()
        for cid in self.classes_of(closure):
            pupils.update(self.directory.pupils_in(cid))
        links = self.directory.parents_of(closure.organisation_id, pupils)
        return sorted({p for ps in links.values() for p in ps}, key=str)

    def _notify(self, closure: Closure, template: str, urgency: notify.Urgency) -> int:
        n = notify.notifier(self.db)
        data: dict[str, notify.DataValue] = {
            "starts_on": closure.starts_on.isoformat(), "ends_on": closure.ends_on.isoformat(),
            "reason": closure.reason, "closure_id": str(closure.id)}
        sent = 0
        for parent in self._parents(closure):
            r = n.send(parent, template, data, urgency, dedupe_key=f"{template}:{closure.id}",
                       organisation_id=closure.organisation_id)
            sent += 0 if r.duplicate else 1
        staff: set[UUID] = set()
        for cid in self.classes_of(closure):
            staff.update(self.directory.teachers_of(cid))
        for person in sorted(staff, key=str):
            n.send(person, f"{template}_staff", data, notify.Urgency.TIMELY,
                   dedupe_key=f"{template}_staff:{closure.id}",
                   organisation_id=closure.organisation_id)
        return sent

    def end(self, actor_id: UUID, closure_id: UUID, now: datetime) -> Closure:
        """Reopen: future sessions and their live links are cancelled; families are told."""
        closure = self._closure(closure_id)
        self._leader(actor_id, closure.organisation_id)
        if closure.status == "ended":
            return closure
        closure.status, closure.ended_at, closure.ended_by = "ended", now, actor_id
        for s in self.db.scalars(scoped(select(RemoteSession), RemoteSession.organisation_id,
                                        {closure.organisation_id})
                                 .where(RemoteSession.closure_id == closure.id,
                                        RemoteSession.starts_at > now,
                                        RemoteSession.status == "planned")):
            s.status = "cancelled"
            if s.meeting_id is not None:
                self.meetings.cancel_internal(s.meeting_id, now)
        self._notify(closure, "b8.closure_ended", notify.Urgency.TIMELY)
        self.db.flush()
        audit.record(self.db, actor_id, "closure_ended", "continuity_closure", str(closure.id),
                     None)
        return closure

    def closures(self, actor_id: UUID, org_id: UUID) -> list[Closure]:
        if not self.meetings.is_school_staff(actor_id, org_id):
            raise Forbidden("not staff of this school")
        return list(self.db.scalars(scoped(select(Closure), Closure.organisation_id, {org_id})
                                    .order_by(Closure.starts_on.desc())))

    # ---- the remote timetable --------------------------------------------------------------

    def sessions(self, class_id: UUID, start: date, end: date) -> list[RemoteSession]:
        """Internal read; callers authorise with `view_class` first."""
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return list(self.db.scalars(scoped(select(RemoteSession), RemoteSession.organisation_id,
                                           {c.organisation_id})
                                    .where(RemoteSession.class_id == class_id,
                                           RemoteSession.day >= start, RemoteSession.day <= end)
                                    .order_by(RemoteSession.starts_at)))

    def _staff_session(self, actor_id: UUID, session_id: UUID) -> RemoteSession:
        s = self._session(session_id)
        self.meetings.staff_class(actor_id, s.class_id)
        if s.status != "planned":
            raise Refused("this session was cancelled")
        return s

    def add_session(self, actor_id: UUID, class_id: UUID, *, day: date, starts_at: datetime,
                    ends_at: datetime, subject: str, title: str, mode: str,
                    now: datetime) -> RemoteSession:
        """A teacher adds a session (when the school has no timetable in Rasikh yet)."""
        c = self.meetings.staff_class(actor_id, class_id)
        closure = self.active_for(class_id, day)
        if closure is None:
            raise Refused("there is no closure for this class on that day")
        if mode not in ("live", "self_paced") or not subject.strip() or not title.strip():
            raise Refused("give a subject, a title and a mode")
        if ends_at <= starts_at or local_day(starts_at) != day:
            raise Refused("the times must fall on that day")
        if mode == "live":
            cap = self.settings.int("continuity.live_session_max_minutes",
                                    self.directory.scope_chain(class_id))
            if ends_at - starts_at > timedelta(minutes=cap):
                raise Refused(f"a live session lasts at most {cap} minutes")
        s = RemoteSession(organisation_id=c.organisation_id, closure_id=closure.id,
                          class_id=class_id, day=day, slot_ref=f"added:{uuid.uuid4()}",
                          subject=subject.strip()[:40], title=title.strip()[:120],
                          starts_at=starts_at, ends_at=ends_at, mode=mode, teacher_id=actor_id,
                          standard_tags=[], status="planned")
        self.db.add(s)
        self.db.flush()
        return s

    def set_live_link(self, actor_id: UUID, session_id: UUID, *, provider: str,
                      link: str | None, now: datetime) -> RemoteSession:
        s = self._staff_session(actor_id, session_id)
        if s.mode != "live":
            raise Refused("only live sessions have a link")
        old = s.meeting_id
        m = self.meetings.schedule(actor_id, s.class_id, provider=provider,
                                   starts_at=s.starts_at, ends_at=s.ends_at,
                                   client_key=f"b8:{s.id}:{provider}:{link or ''}"[:64],
                                   now=now, title=s.title, link=link)
        s.meeting_id = m.id
        if old is not None and old != m.id:
            self.meetings.cancel_internal(old, now)
        self.db.flush()
        return s

    def set_explanation(self, actor_id: UUID, session_id: UUID, url: str | None
                        ) -> RemoteSession:
        s = self._staff_session(actor_id, session_id)
        s.explanation_url = _https(url)
        self.db.flush()
        return s

    def set_recap(self, actor_id: UUID, session_id: UUID, text: str | None) -> RemoteSession:
        """The teacher saves (and so approves) a short recap; None clears it."""
        s = self._session(session_id)
        self.meetings.staff_class(actor_id, s.class_id)
        clean = " ".join((text or "").split()) or None
        if clean is not None and len(clean) > RECAP_MAX:
            raise Refused(f"a recap is at most {RECAP_MAX} characters")
        s.recap, s.recap_by = clean, actor_id if clean else None
        self.db.flush()
        return s

    def set_mode(self, actor_id: UUID, session_id: UUID, mode: str,
                 now: datetime) -> RemoteSession:
        s = self._staff_session(actor_id, session_id)
        if mode not in ("live", "self_paced"):
            raise Refused("unknown mode")
        if mode == s.mode:
            return s
        if mode == "self_paced" and s.meeting_id is not None:
            self.meetings.cancel_internal(s.meeting_id, now)
            s.meeting_id = None
        s.mode = mode
        self.db.flush()
        return s

    # ---- reachability ----------------------------------------------------------------------

    def _closure_for_pupil(self, pupil_id: UUID, day: date) -> tuple[Closure, UUID]:
        for cid in self.directory.pupil_class_ids(pupil_id):
            closure = self.active_for(cid, day)
            if closure is not None:
                return closure, cid
        raise Refused("there is no closure today")

    def _upsert(self, closure: Closure, pupil_id: UUID, day: date, source: str, outcome: str,
                need: str | None, by: UUID | None, now: datetime) -> ReachCheck:
        if need is not None and need not in NEEDS:
            raise Refused("unknown need")
        row = self.db.scalar(scoped(select(ReachCheck), ReachCheck.organisation_id,
                                    {closure.organisation_id})
                             .where(ReachCheck.closure_id == closure.id,
                                    ReachCheck.pupil_id == pupil_id, ReachCheck.day == day,
                                    ReachCheck.source == source))
        if row is None:
            row = ReachCheck(organisation_id=closure.organisation_id, closure_id=closure.id,
                             pupil_id=pupil_id, day=day, source=source)
            self.db.add(row)
        row.outcome, row.need, row.recorded_by, row.at = outcome, need, by, now
        self.db.flush()
        return row

    def check_in(self, pupil_id: UUID, now: datetime, *, need: str | None = None,
                 parent_id: UUID | None = None) -> ReachCheck:
        """The pupil, or a parent for them, taps "here today" (optionally with one need)."""
        if parent_id is not None:
            self.meetings.parent_child(parent_id, pupil_id)
        day = local_day(now)
        if day.weekday() in WEEKEND:
            raise Refused("there is no school today")
        closure, _ = self._closure_for_pupil(pupil_id, day)
        return self._upsert(closure, pupil_id, day, "parent" if parent_id else "pupil",
                            "reached", need, parent_id, now)

    def record_contact(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, *, outcome: str,
                       need: str | None, now: datetime) -> ReachCheck:
        """A member of staff phoned or messaged the family: reached, or no answer."""
        self.meetings.staff_class(actor_id, class_id)
        self.meetings.pupil_class(pupil_id, class_id)
        if outcome not in ("reached", "no_answer"):
            raise Refused("unknown outcome")
        day = local_day(now)
        closure = self.active_for(class_id, day)
        if closure is None:
            raise Refused("there is no closure today")
        return self._upsert(closure, pupil_id, day, "staff", outcome, need, actor_id, now)

    def _reached(self, closure: Closure, class_id: UUID, pupils: Sequence[UUID],
                 day: date) -> tuple[set[UUID], dict[UUID, list[ReachCheck]]]:
        checks: dict[UUID, list[ReachCheck]] = {}
        for r in self.db.scalars(scoped(select(ReachCheck), ReachCheck.organisation_id,
                                        {closure.organisation_id})
                                 .where(ReachCheck.closure_id == closure.id,
                                        ReachCheck.day == day,
                                        ReachCheck.pupil_id.in_(list(pupils)))):
            checks.setdefault(r.pupil_id, []).append(r)
        reached = {p for p, rs in checks.items() if any(r.outcome == "reached" for r in rs)}
        start, end = _day_bounds(day)
        reached |= self.meetings.presence_on(pupils, class_id, start, end)
        return reached, checks

    def _streak(self, closure: Closure, class_id: UUID, pupil_id: UUID, before: date) -> int:
        n = 0
        for day in reversed(school_days(closure.starts_on, min(closure.ends_on,
                                                               before - timedelta(days=1)))):
            reached, _ = self._reached(closure, class_id, [pupil_id], day)
            if pupil_id in reached:
                break
            n += 1
        return n

    def reach_list(self, actor_id: UUID, class_id: UUID, now: datetime) -> dict[str, Any]:
        c = self.meetings.staff_class(actor_id, class_id)
        day = local_day(now)
        closure = self.active_for(class_id, day)
        if closure is None:
            return {"closure": None, "day": day.isoformat(), "pupils": []}
        pupils = list(self.directory.pupils_in(class_id))
        names = self.directory.pupil_names(c.organisation_id, pupils)
        reached, checks = self._reached(closure, class_id, pupils, day)
        cutoff = self.settings.int("continuity.reach_cutoff_hour",
                                   self.directory.scope_chain(class_id))
        late = now.astimezone(SCHOOL_TZ).hour >= cutoff
        rows = []
        for p in sorted(pupils, key=lambda x: names.get(x, "")):
            rs = checks.get(p, [])
            status = ("reached" if p in reached else
                      "no_answer" if any(r.source == "staff" for r in rs) else "not_yet")
            rows.append({"pupil_id": str(p), "name": names.get(p, ""), "status": status,
                         "sources": sorted({r.source for r in rs if r.outcome == "reached"}),
                         "needs": sorted({r.need for r in rs if r.need}),
                         "follow_up": late and status != "reached",
                         "days_unreached_before_today": self._streak(closure, class_id, p, day)})
        log_access(self.db, viewer_id=actor_id, pupil_ids=pupils, what="b8.reach_list",
                   organisation_id=c.organisation_id, object_id=closure.id)
        return {"closure": str(closure.id), "day": day.isoformat(), "late": late,
                "pupils": rows}

    def raise_due_flags(self, closure_id: UUID, now: datetime) -> int:
        """Tell the welfare team (B6) about each pupil not reached for the set number of school
        days in a row. Once per pupil per closure. Run nightly and on a leader's request."""
        closure = self._closure(closure_id)
        if closure.status != "active":
            return 0
        today = local_day(now)
        raised = 0
        flagged = set(self.db.scalars(scoped(select(WelfareFlag.pupil_id),
                                             WelfareFlag.organisation_id,
                                             {closure.organisation_id})
                                      .where(WelfareFlag.closure_id == closure.id)))
        for cid in self.classes_of(closure):
            limit = self.settings.int("continuity.unreached_days_before_flag",
                                      self.directory.scope_chain(cid))
            for p in self.directory.pupils_in(cid):
                if p in flagged:
                    continue
                streak = self._streak(closure, cid, p, today)
                if streak < limit:
                    continue
                wid = uuid.uuid4()
                receipt = safeguarding.raise_flag(
                    self.db, safeguarding.FlagSource.SYSTEM, [p],
                    safeguarding.FlagReason.ATTENDANCE,
                    safeguarding.ExcerptRef("b8.unreached", wid),
                    organisation_id=closure.organisation_id)
                self.db.add(WelfareFlag(id=wid, organisation_id=closure.organisation_id,
                                        closure_id=closure.id, pupil_id=p,
                                        flag_id=receipt.flag_id, unreached_days=streak,
                                        raised_at=now))
                flagged.add(p)
                raised += 1
        self.db.flush()
        return raised

    def raise_flags_now(self, actor_id: UUID, closure_id: UUID, now: datetime) -> int:
        self._leader(actor_id, self._closure(closure_id).organisation_id)
        return self.raise_due_flags(closure_id, now)

    def flag_detail(self, actor_id: UUID, flag_ref: UUID) -> dict[str, Any]:
        """What B6's welfare team opens behind a "b8.unreached" concern: dates and counts only.
        Welfare team and leaders of the school only."""
        w = self.db.get(WelfareFlag, flag_ref)
        if w is None:
            raise NotFound("flag")
        self.meetings.school_role(actor_id, w.organisation_id, Role.WELFARE_TEAM,
                                  Role.SCHOOL_LEADER)
        closure = self._closure(w.closure_id)
        log_access(self.db, viewer_id=actor_id, pupil_ids=[w.pupil_id], what="b8.welfare_flag",
                   organisation_id=w.organisation_id, object_id=w.id)
        return {"closure_id": str(closure.id), "starts_on": closure.starts_on.isoformat(),
                "reason": closure.reason, "pupil_id": str(w.pupil_id),
                "unreached_school_days": w.unreached_days, "raised_at": w.raised_at.isoformat()}

    # ---- return to school ------------------------------------------------------------------

    def return_summary(self, actor_id: UUID, closure_id: UUID, class_id: UUID
                       ) -> dict[str, Any]:
        """For the teacher on return: which standards were taught remotely (to plan re-checks
        in the learning loop), who was rarely reached and what families needed."""
        c = self.meetings.staff_class(actor_id, class_id)
        closure = self._closure(closure_id)
        if closure.organisation_id != c.organisation_id or class_id not in self.classes_of(
                closure):
            raise NotFound("closure")
        end = min(closure.ends_on, closure.ended_at.astimezone(SCHOOL_TZ).date()
                  if closure.ended_at else closure.ends_on)
        days = [d for d in school_days(closure.starts_on, end)]
        tags: set[str] = set()
        for s in self.sessions(class_id, closure.starts_on, end):
            if s.status == "planned":
                tags.update(s.standard_tags)
        for pk in self.db.scalars(scoped(select(LessonPack), LessonPack.organisation_id,
                                         {c.organisation_id})
                                  .where(LessonPack.closure_id == closure.id,
                                         LessonPack.class_id == class_id)):
            for lesson in LESSONS.get().lessons_for(self.db, class_id, pk.from_day, pk.to_day):
                tags.update(_tag_strings(lesson.tags))
        pupils = list(self.directory.pupils_in(class_id))
        names = self.directory.pupil_names(c.organisation_id, pupils)
        reached_days: dict[UUID, int] = {p: 0 for p in pupils}
        needs: dict[UUID, set[str]] = {p: set() for p in pupils}
        for day in days:
            reached, checks = self._reached(closure, class_id, pupils, day)
            for p in reached:
                reached_days[p] += 1
            for p, rs in checks.items():
                needs[p].update(r.need for r in rs if r.need)
        rows = [{"pupil_id": str(p), "name": names.get(p, ""), "reached_days": reached_days[p],
                 "needs": sorted(needs[p]),
                 "catch_up": bool(days) and reached_days[p] * 2 < len(days)}
                for p in sorted(pupils, key=lambda x: names.get(x, ""))]
        log_access(self.db, viewer_id=actor_id, pupil_ids=pupils, what="b8.return_summary",
                   organisation_id=c.organisation_id, object_id=closure.id)
        return {"closure_id": str(closure.id), "school_days": len(days),
                "standards": [{"framework_id": t.split(":", 1)[0],
                               "standard_code": t.split(":", 1)[1]} for t in sorted(tags)],
                "pupils": rows}

    # ---- lesson packs ----------------------------------------------------------------------

    def build_pack(self, actor_id: UUID, class_id: UUID, *, start: date, end: date,
                   language: str, client_key: str, now: datetime) -> LessonPack:
        c = self.meetings.staff_class(actor_id, class_id)
        existing = self.db.scalar(scoped(select(LessonPack), LessonPack.organisation_id,
                                         {c.organisation_id})
                                  .where(LessonPack.class_id == class_id,
                                         LessonPack.client_key == client_key))
        if existing is not None:
            return existing
        if language not in ("ar", "en", "both"):
            raise Refused("unknown language")
        if end < start or (end - start).days >= MAX_PACK_DAYS:
            raise Refused(f"a pack covers 1 to {MAX_PACK_DAYS} days")
        lessons = list(LESSONS.get().lessons_for(self.db, class_id, start, end))
        if not lessons:
            raise Refused("no lessons are published for those days")
        pack = packs.render(c.name, start, end, language, lessons)
        f = file_store(self.db).put(
            organisation_id=c.organisation_id, owner_id=actor_id,
            filename=f"rasikh-lessons-{start.isoformat()}-{end.isoformat()}.html",
            content_type=LESSON_PACK_TYPE, data=pack.html, scope=FileScope.CLASS,
            purpose="b8.lesson_pack")
        closure = self.active_for(class_id, start)
        row = LessonPack(organisation_id=c.organisation_id, class_id=class_id,
                         closure_id=closure.id if closure else None, from_day=start,
                         to_day=end, language=language, file_id=f.id, sha256=f.sha256,
                         size_bytes=f.size, lesson_count=pack.lesson_count,
                         method_version=packs.VERSION, client_key=client_key,
                         created_by=actor_id)
        self.db.add(row)
        self.db.flush()
        tag_object(self.db, "b8.lesson_pack", row.id, _tags(pack.tags),
                   organisation_id=c.organisation_id)
        return row

    def packs_for(self, class_id: UUID) -> list[LessonPack]:
        """Internal read; callers authorise with `view_class` first."""
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return list(self.db.scalars(scoped(select(LessonPack), LessonPack.organisation_id,
                                           {c.organisation_id})
                                    .where(LessonPack.class_id == class_id)
                                    .order_by(LessonPack.from_day.desc())))

    def pack_link(self, actor_id: UUID, pack_id: UUID, *, pupil_id: UUID | None = None,
                  parent: bool = False) -> str:
        p = self.db.get(LessonPack, pack_id)
        if p is None:
            raise NotFound("pack")
        self.view_class(actor_id, p.class_id, pupil_id=pupil_id, parent=parent)
        return file_store(self.db).get_signed_url(
            p.file_id, organisation_id=p.organisation_id,
            download_name=f"rasikh-lessons-{p.from_day.isoformat()}.html")


@dataclass(frozen=True)
class WorkItem:
    item_key: str
    base_version: int  # 0 for a page never synced before
    data: bytes
    work_format: str
    client_saved_at: datetime
    content_type: str = "application/json"


@dataclass(frozen=True)
class WorkResult:
    item_key: str
    status: str  # "saved", "unchanged" or "conflict"
    version: int  # the server's version after this call


def sync_work(svc: ContinuityService, pupil_id: UUID, pack_id: UUID, items: Sequence[WorkItem],
             now: datetime, *, parent_id: UUID | None = None) -> list[WorkResult]:
    """Store work saved offline on a pack's pages (ink, typed text or a photo of paper). Each
    item says which version it was written on; if the server already has a newer one (written
    on another device), the item is refused as a conflict and the pupil chooses: keep theirs
    (sync again on the current version) or keep both (a new item key). Nothing is overwritten
    silently; sending identical work again is a no-op (invariant 6)."""
    p = svc.db.get(LessonPack, pack_id)
    if p is None:
        raise NotFound("pack")
    if parent_id is not None:
        svc.meetings.parent_child(parent_id, pupil_id)
    svc.meetings.pupil_class(pupil_id, p.class_id)
    if not 1 <= len(items) <= WORK_BATCH:
        raise Refused(f"sync 1 to {WORK_BATCH} pages at a time")
    store = file_store(svc.db)
    out = []
    for it in items:
        key = it.item_key.strip()
        if not key or len(key) > WORK_KEY_MAX or not it.work_format.strip():
            raise Refused("each page needs a key and a format")
        if not it.data or len(it.data) > WORK_MAX_BYTES:
            raise Refused("a page's work is empty or too large")
        row = svc.db.scalar(scoped(select(PackWork), PackWork.organisation_id,
                                   {p.organisation_id})
                            .where(PackWork.pack_id == p.id, PackWork.pupil_id == pupil_id,
                                   PackWork.item_key == key))
        digest = hashlib.sha256(it.data).hexdigest()
        if row is not None and row.sha256 == digest:
            out.append(WorkResult(key, "unchanged", row.version))
            continue
        current = row.version if row else 0
        if it.base_version != current:
            out.append(WorkResult(key, "conflict", current))
            continue
        f = store.put(organisation_id=p.organisation_id, owner_id=parent_id,
                      filename=f"work-{p.id}-{current + 1}",
                      content_type=it.content_type, data=it.data, scope=FileScope.PRIVATE,
                      purpose="b8.pack_work", pupil_id=pupil_id,
                      replaces=row.file_id if row else None)
        if row is None:
            row = PackWork(organisation_id=p.organisation_id, pack_id=p.id, pupil_id=pupil_id,
                          item_key=key)
            svc.db.add(row)
        row.version, row.file_id, row.sha256 = current + 1, f.id, f.sha256
        row.work_format = it.work_format.strip()[:24]
        row.client_saved_at, row.synced_at = min(it.client_saved_at, now), now
        svc.db.flush()
        out.append(WorkResult(key, "saved", row.version))
    return out


def work_for(svc: ContinuityService, actor_id: UUID, pack_id: UUID, pupil_id: UUID, *,
            as_pupil: bool = False, parent: bool = False) -> list[dict[str, Any]]:
    """A pupil's pack work with short-lived links: for the pupil, their parent, or the
    class's staff (so teachers see the working)."""
    p = svc.db.get(LessonPack, pack_id)
    if p is None:
        raise NotFound("pack")
    if as_pupil or parent:
        if parent:
            svc.meetings.parent_child(actor_id, pupil_id)
        svc.meetings.pupil_class(pupil_id, p.class_id)
    else:
        svc.meetings.staff_class(actor_id, p.class_id)
        svc.meetings.pupil_class(pupil_id, p.class_id)
        log_access(svc.db, viewer_id=actor_id, pupil_ids=[pupil_id], what="b8.pack_work",
                   organisation_id=p.organisation_id, object_id=p.id)
    store = file_store(svc.db)
    rows = svc.db.scalars(scoped(select(PackWork), PackWork.organisation_id, {p.organisation_id})
                          .where(PackWork.pack_id == p.id, PackWork.pupil_id == pupil_id)
                          .order_by(PackWork.item_key))
    return [{"item_key": r.item_key, "version": r.version, "work_format": r.work_format,
             "client_saved_at": r.client_saved_at.isoformat(),
             "synced_at": r.synced_at.isoformat(),
             "url": store.get_signed_url(r.file_id, organisation_id=r.organisation_id)}
            for r in rows]


def purge_expired(db: Session, now: datetime) -> int:
    """Nightly: reach checks of closures that ended more than the retention period ago."""
    cutoff = now - timedelta(days=REACH_RETENTION_DAYS)
    old = select(Closure.id).where(Closure.status == "ended", Closure.ended_at < cutoff)
    result = db.execute(delete(ReachCheck).where(ReachCheck.closure_id.in_(old)))
    return int(getattr(result, "rowcount", 0) or 0)


def raise_all_due_flags(db: Session, service: ContinuityService, now: datetime) -> int:
    """Nightly: every active closure."""
    return sum(service.raise_due_flags(cid, now)
               for cid in db.scalars(select(Closure.id).where(Closure.status == "active")))
