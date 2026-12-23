"""Safeguarding concern queue: the only way other modules (and the API) reach concerns.

Every call names the acting person and is authorised from memberships (invariant 7); anything a
person may not see is reported as not found, so case ids cannot be probed. State changes carry a
client key and are idempotent (invariant 6). Due times come from the server clock (invariant 5).

Who sees what:
- any member of staff (teacher, leader, admin, welfare team) can raise a concern about a pupil of
  their school, and can see the concerns they raised as "open" or "closed", nothing more;
- the school's welfare team sees the whole queue and every case, triages, assigns, escalates,
  closes, grants need-to-know access and reads the access log;
- school leaders see counts only, unless `safeguarding.leaders_see_cases` is on;
- a member of staff given need-to-know access can read that one case and add notes until the
  grant expires or is revoked;
- a member of staff an allegation is about never sees that case, its counts or its notices,
  whatever their role;
- where nobody on the welfare team can act on a case (the team is empty, or the case is about its
  only member), school leaders see and manage that case, so no concern waits unread;
- authorities, parents and pupils never see anything here.
"""

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, ClassVar
from uuid import UUID, uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.modules.contracts import notify
from app.modules.contracts.privacy import log_access
from app.modules.contracts.safeguarding import ExcerptRef, FlagReason, FlagReceipt, FlagSource
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import SettingStore
from app.modules.safeguarding import agencies, formats
from app.modules.safeguarding import models as m
from app.modules.safeguarding.models import AccessGrant, AccessLog, Action, Concern, Escalation
from app.modules.safeguarding.ports import Directory
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped

METHOD_VERSION = "concern-queue-v1"
PATTERN_KIND = "b6.pattern"  # excerpt kind of a pattern alert; its id is the triggering concern
STAFF = frozenset({Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN, Role.WELFARE_TEAM})
MAX_SUBJECTS = 10
SUMMARY_MIN, SUMMARY_MAX = 10, 4000
NOTE_MAX = 4000
YEAR = timedelta(days=365)
PLAN_READERS = frozenset({Role.WELFARE_TEAM, Role.SCHOOL_LEADER})
LEADS = PLAN_READERS | {Role.SCHOOL_ADMIN}
PUPIL_WORRIES = ("abuse", "bullying", "distress", "inappropriate_content", "other")
AGREED = ("ready", "submitted", "approved")  # plans a class teacher may see the teaching part of
URGENCY_ORDER = {"immediate": 0, "urgent": 1, "routine": 2}
NOTIFY_URGENCY = {"immediate": notify.Urgency.URGENT, "urgent": notify.Urgency.URGENT,
                  "routine": notify.Urgency.TIMELY}
FLAG_URGENCY = {FlagReason.SELF_HARM: "immediate", FlagReason.ABUSE: "urgent",
                FlagReason.INAPPROPRIATE_CONTACT: "urgent"}  # others: urgent by default


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    """A request the rules do not allow, with a reason a person can read and a code the screens
    translate."""

    def __init__(self, message: str, code: str = "refused") -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Access:
    """How the actor may use one case."""

    why: str  # welfare_team | leader | grant
    manage: bool  # triage, assign, escalate, close, reopen, grant, read the access log


@dataclass
class SafeguardingService:
    db: Session
    directory: Directory
    settings_store: SettingStore

    def _send(self, person: UUID, template: str, c: Concern, urgency: notify.Urgency) -> None:
        """Ids only: no pupil name, category or case text leaves this module (invariant 8)."""
        notify.notifier(self.db).send(
            person, template, {"concern_id": str(c.id)}, urgency,
            dedupe_key=f"{template}:{c.id}:{person}:{c.status}",
            organisation_id=c.organisation_id)

    # ---- settings --------------------------------------------------------------------------

    def _setting(self, key: str, organisation_id: UUID) -> Value:
        loader.load()
        d = REGISTRY.get(key)
        chain = self.directory.school_chain(organisation_id)
        others = ({d.requires: self.settings_store.records(d.requires, chain)}
                  if d.requires else None)
        return resolve(key, self.settings_store.records(key, chain), others=others).value

    def _int(self, key: str, organisation_id: UUID) -> int:
        v = self._setting(key, organisation_id)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def _bool(self, key: str, organisation_id: UUID) -> bool:
        return self._setting(key, organisation_id) is True

    # ---- authorisation ---------------------------------------------------------------------

    def _roles(self, actor_id: UUID, organisation_id: UUID) -> set[Role]:
        return {ms.role for ms in self.directory.memberships_for(actor_id)
                if ms.organisation_id == organisation_id}

    def _require_staff(self, actor_id: UUID, organisation_id: UUID) -> set[Role]:
        roles = self._roles(actor_id, organisation_id) & STAFF
        if not roles:
            raise Forbidden("not staff of this school")
        return roles

    def _require_welfare(self, actor_id: UUID, organisation_id: UUID) -> None:
        if Role.WELFARE_TEAM not in self._roles(actor_id, organisation_id):
            raise Forbidden("welfare team only")

    def _active_grant(self, actor_id: UUID, concern_id: UUID, now: datetime
                      ) -> AccessGrant | None:
        return self.db.scalars(select(AccessGrant).where(
            AccessGrant.concern_id == concern_id, AccessGrant.person_id == actor_id,
            AccessGrant.revoked_at.is_(None), AccessGrant.expires_at > now)).first()

    def _access(self, actor_id: UUID, c: Concern, now: datetime) -> Access | None:
        if actor_id == c.about_person:
            return None
        roles = self._roles(actor_id, c.organisation_id)
        if Role.WELFARE_TEAM in roles:
            return Access("welfare_team", manage=True)
        if Role.SCHOOL_LEADER in roles and not self._team(c):
            return Access("leader", manage=True)
        if (Role.SCHOOL_LEADER in roles
                and self._bool("safeguarding.leaders_see_cases", c.organisation_id)):
            return Access("leader", manage=False)
        if roles & STAFF and self._active_grant(actor_id, c.id, now) is not None:
            return Access("grant", manage=False)
        return None

    def _case(self, actor_id: UUID, concern_id: UUID, now: datetime, *,
              manage: bool = False) -> tuple[Concern, Access]:
        c = self.db.get(Concern, concern_id)
        if c is None:
            raise NotFound("concern")
        a = self._access(actor_id, c, now)
        if a is None or (manage and not a.manage):
            raise NotFound("concern")  # not found = not visible
        return c, a

    # ---- helpers ---------------------------------------------------------------------------

    def _due(self, organisation_id: UUID, urgency: str, now: datetime) -> datetime:
        if urgency == "immediate":
            return now
        key = ("safeguarding.triage_hours_urgent" if urgency == "urgent"
               else "safeguarding.triage_hours_routine")
        return now + timedelta(hours=self._int(key, organisation_id))

    def _seen_key(self, c: Concern, client_key: str | None) -> bool:
        if client_key is None:
            return False
        return self.db.scalar(select(func.count()).select_from(Action).where(
            Action.concern_id == c.id, Action.client_key == client_key)) != 0

    def _log(self, c: Concern, kind: str, actor_id: UUID | None, now: datetime, *,
             note: str | None = None, data: dict[str, Any] | None = None,
             client_key: str | None = None) -> None:
        self.db.add(Action(concern_id=c.id, organisation_id=c.organisation_id, kind=kind,
                           actor_id=actor_id, at=now, note=note, data=data or {},
                           client_key=client_key))

    def _team(self, c: Concern) -> list[UUID]:
        """The welfare team members who may handle this case."""
        return [p for p in self.directory.welfare_team(c.organisation_id)
                if p != c.about_person]

    def _readers(self, c: Concern) -> list[UUID]:
        """Who can read this case today: the team, or the leaders where the team cannot."""
        return self._team(c) or [
            i for i, _, roles in self.directory.school_staff(c.organisation_id)
            if Role.SCHOOL_LEADER.value in roles and i != c.about_person]

    def _notify_team(self, c: Concern, template: str) -> None:
        for person in self._readers(c):
            self._send(person, template, c, NOTIFY_URGENCY[c.urgency])

    @staticmethod
    def _text(raw: str | None, field: str, *, minimum: int = 1, maximum: int = NOTE_MAX) -> str:
        t = (raw or "").strip()
        if len(t) < minimum:
            raise Refused(f"{field} is too short")
        if len(t) > maximum:
            raise Refused(f"{field} is too long")
        return t

    def _new(self, organisation_id: UUID, pupil_ids: Sequence[UUID], *, source: str,
             category: str, urgency: str, summary: str, excerpt_ref: ExcerptRef | None,
             raised_by: UUID | None, now: datetime, client_key: str,
             about_person: UUID | None = None) -> Concern:
        c = Concern(organisation_id=organisation_id, client_key=client_key, source=source,
                    category=category, urgency=urgency, status="new", summary=summary,
                    excerpt_kind=excerpt_ref.kind if excerpt_ref else None,
                    excerpt_id=excerpt_ref.id if excerpt_ref else None,
                    raised_by=raised_by, raised_at=now, about_person=about_person,
                    triage_due_at=self._due(organisation_id, urgency, now),
                    method_version=METHOD_VERSION)
        self.db.add(c)
        self.db.flush()
        names = self.directory.pupil_names(organisation_id, pupil_ids)
        for p in sorted(set(pupil_ids), key=str):
            self.db.add(m.Subject(concern_id=c.id, organisation_id=organisation_id, pupil_id=p,
                                  name_at_raise=names.get(p, "")[:60]))
        self._log(c, "raised", raised_by, now,
                  data={"source": source, "category": category, "urgency": urgency})
        self.db.flush()
        self._notify_team(c, "b6.newConcern")
        if c.excerpt_kind != PATTERN_KIND:
            for p in sorted(set(pupil_ids), key=str):
                self._pattern_check(organisation_id, p, c, now)
        return c

    # ---- pattern alerts (signature feature) ------------------------------------------------

    def _pattern_check(self, organisation_id: UUID, pupil_id: UUID, trigger: Concern,
                       now: datetime) -> None:
        """Join small signals about one pupil from different people into one alert for the
        welfare lead. Counts and links only, with the rule shown; a person decides what it
        means. One open alert per pupil: later signals are added to it."""
        days = self._int("safeguarding.pattern_window_days", organisation_id)
        need = self._int("safeguarding.pattern_min_signals", organisation_id)
        since = now - timedelta(days=days)
        stmt = (scoped(select(Concern), Concern.organisation_id, {organisation_id})
                .join(m.Subject, m.Subject.concern_id == Concern.id)
                .where(m.Subject.pupil_id == pupil_id, Concern.raised_at >= since,
                       Concern.excerpt_kind.is_distinct_from(PATTERN_KIND),
                       Concern.outcome.is_distinct_from("flag_not_a_concern")))
        signals = list(self.db.scalars(stmt).unique())
        # An alert that links a case about a member of staff is hidden from that person too.
        about = next((x.about_person for x in (trigger, *signals) if x.about_person), None)
        origins = {str(x.raised_by) if x.raised_by else x.source for x in signals}
        if len(signals) < need or len(origins) < 2:
            return
        linked = sorted(str(x.id) for x in signals)
        rule = {"signals": len(signals), "people_or_sources": len(origins), "days": days,
                "linked": linked, "rule": f"{need}+ concerns from 2+ people in {days} days"}
        open_alert = self.db.scalars(
            scoped(select(Concern), Concern.organisation_id, {organisation_id})
            .join(m.Subject, m.Subject.concern_id == Concern.id)
            .where(m.Subject.pupil_id == pupil_id, Concern.excerpt_kind == PATTERN_KIND,
                   Concern.status != "closed")).first()
        if open_alert is not None:
            open_alert.about_person = open_alert.about_person or about
            self._log(open_alert, "note", None, now,
                      note="Another concern about this pupil was raised.",
                      data={**rule, "added": str(trigger.id)})
            self._notify_team(open_alert, "b6.patternGrew")
            return
        alert = self._new(
            organisation_id, [pupil_id], source=FlagSource.SYSTEM.value,
            category=FlagReason.OTHER.value, urgency="urgent",
            summary=(f"{len(signals)} concerns about this pupil from {len(origins)} different "
                     f"people or sources in {days} days. Read them together; this is a "
                     "count, not a judgement."),
            excerpt_ref=ExcerptRef(PATTERN_KIND, trigger.id), raised_by=None, now=now,
            about_person=about,
            client_key="pattern:" + hashlib.sha256(
                f"{trigger.id}:{pupil_id}".encode()).hexdigest()[:40])
        self._log(alert, "note", None, now, note="Pattern rule met.", data=rule)

    # ---- raising ---------------------------------------------------------------------------

    def raise_concern(self, actor_id: UUID, organisation_id: UUID, *, pupil_ids: Sequence[UUID],
                      category: str, urgency: str, summary: str, now: datetime,
                      client_key: str, about_person: UUID | None = None) -> dict[str, Any]:
        """A member of staff records what they saw or heard. Returns only what the raiser may
        see afterwards."""
        self._require_staff(actor_id, organisation_id)
        existing = self.db.scalars(select(Concern).where(
            Concern.organisation_id == organisation_id,
            Concern.client_key == client_key)).first()
        if existing is not None:
            if existing.raised_by != actor_id:
                raise Refused("that key was already used")
            return self._receipt(existing)
        if category not in m.CATEGORIES:
            raise Refused("unknown category")
        if urgency not in m.URGENCIES:
            raise Refused("unknown urgency")
        ids = list(dict.fromkeys(pupil_ids))
        if not 1 <= len(ids) <= MAX_SUBJECTS:
            raise Refused(f"name between 1 and {MAX_SUBJECTS} pupils")
        if any(self.directory.pupil_school(p) != organisation_id for p in ids):
            raise Refused("every pupil must be a current pupil of this school")
        if about_person is not None:
            if category != "staff_allegation":
                raise Refused("only an allegation about an adult at school names one")
            if not self._roles(about_person, organisation_id) & STAFF:
                raise Refused("that person is not staff of this school", "not_staff")
        if category == "staff_allegation" and urgency == "routine":
            urgency = "urgent"  # the investigation starts at once (Art. 3-12)
        text = self._text(summary, "what you saw or heard", minimum=SUMMARY_MIN,
                          maximum=SUMMARY_MAX)
        c = self._new(organisation_id, ids, source=FlagSource.TEACHER.value, category=category,
                      urgency=urgency,
                      summary=text, excerpt_ref=None, raised_by=actor_id, now=now,
                      client_key=client_key, about_person=about_person)
        return self._receipt(c)

    def staff_of_school(self, actor_id: UUID, organisation_id: UUID) -> list[dict[str, str]]:
        """Colleagues, so an allegation can name the person it is about."""
        self._require_staff(actor_id, organisation_id)
        return [{"person_id": str(i), "name": n}
                for i, n, _ in self.directory.school_staff(organisation_id)]

    def pupil_asks(self, actor_id: UUID, *, category: str, danger_now: bool, words: str,
                   now: datetime, client_key: str) -> dict[str, Any]:
        """A pupil tells the welfare team about a worry, in their own words (Art. 3-4(4)). It is
        always about the pupil who writes; the screen says who will read it and that it cannot
        be promised secret. Families are not told by Rasikh."""
        pupil_id = self.directory.pupil_of(actor_id)
        school = self.directory.pupil_school(pupil_id) if pupil_id else None
        if pupil_id is None or school is None:
            raise Forbidden("pupils only")
        if not self._bool("safeguarding.pupils_can_ask", school):
            raise NotFound("not offered here")
        if category not in PUPIL_WORRIES:
            raise Refused("unknown category")
        key = "pupil:" + hashlib.sha256(f"{actor_id}:{client_key}".encode()).hexdigest()[:40]
        c = self.db.scalars(select(Concern).where(Concern.organisation_id == school,
                                                  Concern.client_key == key)).first()
        if c is None:
            c = self._new(school, [pupil_id], source=FlagSource.PUPIL.value, category=category,
                      urgency="immediate" if danger_now else "urgent",
                      summary=self._text(words, "what you want to say", maximum=SUMMARY_MAX),
                      excerpt_ref=None, raised_by=None, now=now, client_key=key)
        return {"received": True, "told": bool(self._readers(c))}

    def raise_flag(self, source: FlagSource, subject_ids: Sequence[UUID], reason: FlagReason,
                   excerpt_ref: ExcerptRef | None, *, organisation_id: UUID,
                   raised_by: UUID | None = None, note: str | None = None,
                   now: datetime) -> FlagReceipt:
        """`contracts.safeguarding.raise_flag`: another part of Rasikh (or a teacher's screen)
        hands a worry to a person. The same source item flagged twice is one concern. Never
        changes anything about the pupil and never labels them (NDS-10)."""
        source, reason = FlagSource(source), FlagReason(reason)
        if excerpt_ref is not None:
            existing = self.db.scalars(select(Concern).where(
                Concern.organisation_id == organisation_id, Concern.source == source.value,
                Concern.excerpt_kind == excerpt_ref.kind,
                Concern.excerpt_id == excerpt_ref.id)).first()
            if existing is not None:
                return FlagReceipt(existing.id, duplicate=True)
        if raised_by is not None:
            self._require_staff(raised_by, organisation_id)
        # A worry about something a pupil wrote or received is never lost because they have left.
        ids = list(dict.fromkeys(subject_ids))[:MAX_SUBJECTS]
        if not ids or not all(self.directory.pupil_ever_at(p, organisation_id) if excerpt_ref
                              else self.directory.pupil_school(p) == organisation_id
                              for p in ids):
            raise Refused("every pupil must be a current pupil of this school")
        summary = (self._text(note, "note", maximum=SUMMARY_MAX) if note
                   else f"Flag from {source.value.replace('_', ' ')}: {reason.value}. "
                        "Open the source item to read it.")
        ref = (f"{source.value}:{excerpt_ref.kind}:{excerpt_ref.id}" if excerpt_ref
               else f"{source.value}:{uuid4()}")
        key = "flag:" + hashlib.sha256(ref.encode()).hexdigest()[:40]
        c = self._new(organisation_id, ids, source=source.value, category=reason.value,
                      urgency=FLAG_URGENCY.get(reason, "urgent"), summary=summary,
                      excerpt_ref=excerpt_ref, raised_by=raised_by, now=now,
                      client_key=key)
        return FlagReceipt(c.id)

    def _receipt(self, c: Concern) -> dict[str, Any]:
        """`told` is false when nobody at the school can read it, so the screen says who to
        call instead."""
        return {**self._raiser_view(c), "told": bool(self._readers(c))}

    def _raiser_view(self, c: Concern) -> dict[str, Any]:
        show = self._bool("safeguarding.raiser_sees_status", c.organisation_id)
        return {"concern_id": str(c.id), "raised_at": c.raised_at.isoformat(),
                "received": True,
                "state": ("closed" if c.status == "closed" else "open") if show else None}

    def my_concerns(self, actor_id: UUID, organisation_id: UUID) -> list[dict[str, Any]]:
        self._require_staff(actor_id, organisation_id)
        stmt = scoped(select(Concern), Concern.organisation_id, {organisation_id}).where(
            Concern.raised_by == actor_id).order_by(Concern.raised_at.desc())
        return [self._raiser_view(c) for c in self.db.scalars(stmt)]

    # ---- the queue -------------------------------------------------------------------------

    def queue(self, actor_id: UUID, organisation_id: UUID, now: datetime, *,
              include_closed: bool = False) -> dict[str, Any]:
        """The welfare team's list: immediate danger first, then overdue, then by due time."""
        roles = self._roles(actor_id, organisation_id)
        leader_sees = (Role.SCHOOL_LEADER in roles
                       and self._bool("safeguarding.leaders_see_cases", organisation_id))
        sees_all = Role.WELFARE_TEAM in roles or leader_sees
        if not sees_all and Role.SCHOOL_LEADER not in roles:
            raise Forbidden("welfare team only")
        stmt = scoped(select(Concern), Concern.organisation_id, {organisation_id}).where(
            Concern.about_person.is_distinct_from(actor_id))
        if not include_closed:
            stmt = stmt.where(Concern.status != "closed")
        concerns = list(self.db.scalars(stmt))
        if not sees_all:  # a leader: only the cases nobody on the welfare team can handle
            concerns = [c for c in concerns if not self._team(c)]
            if not concerns:
                raise Forbidden("welfare team only")
        subjects: dict[UUID, list[UUID]] = {}
        for s in self.db.scalars(select(m.Subject).where(
                m.Subject.concern_id.in_([c.id for c in concerns]))):
            if s.pupil_id is not None:
                subjects.setdefault(s.concern_id, []).append(s.pupil_id)
        names = self.directory.pupil_names(organisation_id,
                                           [p for ps in subjects.values() for p in ps])
        staff = self.directory.staff_labels([c.assigned_to for c in concerns if c.assigned_to])

        def overdue(c: Concern) -> bool:
            return c.status == "new" and now >= c.triage_due_at

        concerns.sort(key=lambda c: (c.status == "closed", URGENCY_ORDER[c.urgency] != 0,
                                     not overdue(c), c.triage_due_at, str(c.id)))
        rows = [{"concern_id": str(c.id), "source": c.source, "category": c.category,
                 "urgency": c.urgency, "status": c.status, "raised_at": c.raised_at.isoformat(),
                 "triage_due_at": c.triage_due_at.isoformat(), "overdue": overdue(c),
                 "pupils": [{"pupil_id": str(p), "name": names.get(p, "")}
                            for p in sorted(subjects.get(c.id, []), key=str)],
                 "assigned_to": staff.get(c.assigned_to) if c.assigned_to else None}
                for c in concerns]
        return {"concerns": rows, "counts": self._counts(organisation_id, now, actor_id),
                "method_version": METHOD_VERSION}

    def _counts(self, organisation_id: UUID, now: datetime, viewer: UUID) -> dict[str, int]:
        base = scoped(select(func.count()).select_from(Concern), Concern.organisation_id,
                      {organisation_id}).where(Concern.status != "closed",
                                               Concern.about_person.is_distinct_from(viewer))
        return {
            "open": self.db.scalar(base) or 0,
            "new": self.db.scalar(base.where(Concern.status == "new")) or 0,
            "overdue": self.db.scalar(base.where(Concern.status == "new",
                                                 Concern.triage_due_at <= now)) or 0,
            "immediate": self.db.scalar(base.where(Concern.urgency == "immediate")) or 0,
        }

    def summary(self, actor_id: UUID, organisation_id: UUID, now: datetime) -> dict[str, Any]:
        """Counts only, no names: for school leaders who do not see cases, and the welfare
        team's badge."""
        roles = self._roles(actor_id, organisation_id)
        if not roles & PLAN_READERS:
            raise Forbidden("welfare team or school leader")
        return {"counts": self._counts(organisation_id, now, actor_id),
                "welfare_team_size": len(self.directory.welfare_team(organisation_id))}

    # ---- one case --------------------------------------------------------------------------

    def case(self, actor_id: UUID, concern_id: UUID, now: datetime) -> dict[str, Any]:
        """The full case. Every opening is written to this module's own access log, which only
        the welfare team reads. Case views are deliberately not sent to B0's family-facing
        "who saw my child's data" log: a parent seeing "welfare team opened a safeguarding
        case" could warn the person a child needs protecting from."""
        c, a = self._case(actor_id, concern_id, now)
        self.db.add(AccessLog(concern_id=c.id, organisation_id=c.organisation_id,
                              person_id=actor_id, at=now, why=a.why))
        self.db.flush()
        subject_rows = list(self.db.scalars(select(m.Subject).where(
            m.Subject.concern_id == c.id).order_by(m.Subject.name_at_raise)))
        pupils = [r.pupil_id for r in subject_rows if r.pupil_id is not None]
        actions = list(self.db.scalars(select(Action).where(Action.concern_id == c.id)
                                       .order_by(Action.seq)))
        escalations = list(self.db.scalars(select(Escalation).where(
            Escalation.concern_id == c.id).order_by(Escalation.escalated_at)))
        people = {x for x in [c.raised_by, c.assigned_to, *(x.actor_id for x in actions),
                              *(e.escalated_by for e in escalations),
                              *(e.to_person for e in escalations)] if x is not None}
        staff = self.directory.staff_labels(people)
        names = self.directory.pupil_names(c.organisation_id, pupils)
        out: dict[str, Any] = {
            "concern_id": str(c.id), "source": c.source, "category": c.category,
            "urgency": c.urgency, "status": c.status, "summary": c.summary,
            "excerpt_ref": ({"kind": c.excerpt_kind, "id": str(c.excerpt_id)}
                            if c.excerpt_id else None),
            "raised_by": staff.get(c.raised_by) if c.raised_by else None,
            "raised_at": c.raised_at.isoformat(), "triage_due_at": c.triage_due_at.isoformat(),
            "overdue": c.status == "new" and now >= c.triage_due_at,
            "assigned_to": staff.get(c.assigned_to) if c.assigned_to else None,
            "outcome": c.outcome, "closed_at": c.closed_at.isoformat() if c.closed_at else None,
            "pupils": [{"pupil_id": str(r.pupil_id) if r.pupil_id else None,
                        "name": names.get(r.pupil_id, r.name_at_raise) if r.pupil_id
                        else r.name_at_raise} for r in subject_rows],
            "chronology": [{"kind": x.kind, "at": x.at.isoformat(),
                            "by": staff.get(x.actor_id) if x.actor_id else None,
                            "note": x.note, "data": x.data} for x in actions],
            "escalations": [{"to": e.escalated_to, "agency": e.agency,
                             "reference": e.reference,
                             "person": staff.get(e.to_person) if e.to_person else None,
                             "agency_key": e.agency_key,
                             "at": e.escalated_at.isoformat()} for e in escalations],
            # Art. 3-3(4): a child in danger is reported to S-CAP or the police at once.
            "report_now": (c.status != "closed" and c.urgency == "immediate" and not any(
                e.agency_key in agencies.AT_ONCE for e in escalations)),
            "investigation": [x.data.get("stage") for x in actions
                              if x.kind == "investigation"],
            "contacts": self.contacts(c.organisation_id, staff=True),
            "access": a.why, "can_manage": a.manage, "method_version": c.method_version,
        }
        if a.why != "grant":
            # Patterns matter: earlier concerns about the same pupils, for the welfare team.
            earlier = self.db.scalars(
                scoped(select(Concern), Concern.organisation_id, {c.organisation_id})
                .join(m.Subject, m.Subject.concern_id == Concern.id)
                .where(m.Subject.pupil_id.in_(pupils), Concern.id != c.id,
                       Concern.about_person.is_distinct_from(actor_id))
                .order_by(Concern.raised_at.desc())).unique()
            out["other_concerns"] = [{"concern_id": str(o.id), "category": o.category,
                                      "status": o.status, "raised_at": o.raised_at.isoformat()}
                                     for o in earlier]
        if a.manage:
            grants = self.db.scalars(select(AccessGrant).where(
                AccessGrant.concern_id == c.id).order_by(AccessGrant.granted_at))
            gl = list(grants)
            labels = self.directory.staff_labels([g.person_id for g in gl])
            out["grants"] = [{"grant_id": str(g.id), "person": labels.get(g.person_id),
                              "reason": g.reason, "expires_at": g.expires_at.isoformat(),
                              "active": g.revoked_at is None and g.expires_at > now}
                             for g in gl]
            # Who the case can be assigned, escalated or opened to.
            out["staff"] = [{"person_id": str(i), "name": n, "roles": sorted(r)}
                            for i, n, r in self.directory.school_staff(c.organisation_id)
                            if i != c.about_person]
            about = c.about_person
            out["about_person"] = (self.directory.staff_labels([about]).get(about)
                                   if about else None)
        return out

    def triage(self, actor_id: UUID, concern_id: UUID, now: datetime, *, category: str,
               urgency: str, assign_to: UUID | None, note: str | None,
               client_key: str) -> dict[str, Any]:
        c, _ = self._case(actor_id, concern_id, now, manage=True)
        if self._seen_key(c, client_key):
            return self.case(actor_id, concern_id, now)
        if c.status == "closed":
            raise Refused("reopen the case first", "case_closed")
        if category not in m.CATEGORIES or urgency not in m.URGENCIES:
            raise Refused("unknown category or urgency")
        if assign_to is not None:
            self._not_named(c, assign_to)
            self._require_welfare(assign_to, c.organisation_id)
        before = {"category": c.category, "urgency": c.urgency}
        c.category, c.urgency = category, urgency
        if c.status == "new":
            c.status = "triaged"
            c.triaged_at = now
        if assign_to is not None and assign_to != c.assigned_to:
            c.assigned_to = assign_to
            if assign_to != actor_id:
                self._send(assign_to, "b6.assigned", c, NOTIFY_URGENCY[c.urgency])
        self._log(c, "triage", actor_id, now,
                  note=self._text(note, "note") if note else None,
                  data={"before": before, "category": category, "urgency": urgency,
                        "assigned": assign_to is not None},
                  client_key=client_key)
        self.db.flush()
        return self.case(actor_id, concern_id, now)

    @staticmethod
    def _not_named(c: Concern, person_id: UUID) -> None:
        if person_id == c.about_person:
            raise Refused("the case is about that person", "named_in_case")

    def investigation(self, actor_id: UUID, concern_id: UUID, now: datetime, *, stage: str,
                      note: str, client_key: str) -> dict[str, Any]:
        """Record a step of the internal investigation into an adult at school (Art. 3-12): the
        complaints committee starts it at once, the ministry is told, and its approval comes
        before a criminal case goes to the authorities. A child in danger is still reported to
        S-CAP or the police first."""
        c, _ = self._case(actor_id, concern_id, now, manage=True)
        if self._seen_key(c, client_key):
            return self.case(actor_id, concern_id, now)
        if c.status == "closed":
            raise Refused("reopen the case first", "case_closed")
        if c.category != "staff_allegation":
            raise Refused("only an allegation about an adult at school is investigated here")
        if stage not in m.INVESTIGATION_STAGES:
            raise Refused("unknown step")
        if stage != "started" and not self._investigated(c):
            raise Refused("start the internal investigation first", "investigation_needed")
        if c.triaged_at is None:
            c.triaged_at = now
        if c.status in ("new", "triaged"):
            c.status = "in_progress"
        self._log(c, "investigation", actor_id, now, note=self._text(note, "note"),
                  data={"stage": stage}, client_key=client_key)
        self.db.flush()
        return self.case(actor_id, concern_id, now)

    def _investigated(self, c: Concern) -> bool:
        return self.db.scalars(select(Action.id).where(
            Action.concern_id == c.id, Action.kind == "investigation")).first() is not None

    def add_note(self, actor_id: UUID, concern_id: UUID, now: datetime, note: str,
                 client_key: str) -> dict[str, Any]:
        """A dated entry in the chronology. Notes are never edited; a correction is a new
        note."""
        c, _ = self._case(actor_id, concern_id, now)
        if self._seen_key(c, client_key):
            return self.case(actor_id, concern_id, now)
        if c.status == "closed":
            raise Refused("reopen the case first", "case_closed")
        text = self._text(note, "note")
        if c.status == "triaged":
            c.status = "in_progress"
        self._log(c, "note", actor_id, now, note=text, client_key=client_key)
        self.db.flush()
        return self.case(actor_id, concern_id, now)

    def escalate(self, actor_id: UUID, concern_id: UUID, now: datetime, *, to: str,
                 to_person: UUID | None = None, agency: str | None = None,
                 agency_key: str | None = None,
                 reference: str | None = None, note: str, client_key: str) -> dict[str, Any]:
        """Record that the case went to the welfare lead, a school leader or an outside agency.
        Rasikh records the referral; the welfare team makes it by the agency's own route."""
        c, _ = self._case(actor_id, concern_id, now, manage=True)
        if self._seen_key(c, client_key):
            return self.case(actor_id, concern_id, now)
        if c.status == "closed":
            raise Refused("reopen the case first", "case_closed")
        if to not in m.ESCALATION_TO:
            raise Refused("unknown escalation")
        if to == "external_agency":
            agency_key = agency_key or "other"
            if agency_key not in m.AGENCY_KEYS:
                raise Refused("unknown agency")
            agency = agencies.NAMES.get(agency_key) or self._text(
                agency, "agency", minimum=2, maximum=120)
            to_person = None
        else:
            agency = agency_key = None
            if to_person is None:
                raise Refused("name the person")
            self._not_named(c, to_person)
            roles = self._roles(to_person, c.organisation_id)
            needed = Role.WELFARE_TEAM if to == "welfare_lead" else Role.SCHOOL_LEADER
            if needed not in roles:
                raise Refused("that person does not hold the role", "wrong_role")
            self._grant(c, to_person, actor_id, now, "escalated to them")
        ref = self._text(reference, "reference", maximum=80) if reference else None
        self.db.add(Escalation(concern_id=c.id, organisation_id=c.organisation_id,
                               escalated_to=to, to_person=to_person, agency=agency,
                               agency_key=agency_key, reference=ref,
                               escalated_by=actor_id, escalated_at=now))
        if c.triaged_at is None:
            c.triaged_at = now
        c.status = "escalated"
        self._log(c, "escalate", actor_id, now, note=self._text(note, "note"),
                  data={"to": to, "agency": agency_key}, client_key=client_key)
        self.db.flush()
        return self.case(actor_id, concern_id, now)

    def close(self, actor_id: UUID, concern_id: UUID, now: datetime, *, outcome: str,
              note: str, client_key: str) -> dict[str, Any]:
        c, _ = self._case(actor_id, concern_id, now, manage=True)
        if self._seen_key(c, client_key):
            return self.case(actor_id, concern_id, now)
        if c.status == "closed":
            raise Refused("already closed", "case_closed")
        if outcome not in m.OUTCOMES:
            raise Refused("unknown outcome")
        if outcome == "flag_not_a_concern" and c.source == FlagSource.TEACHER.value:
            raise Refused("a concern raised by staff is closed with a real outcome")
        if c.category == "staff_allegation" and not self._investigated(c):
            raise Refused("start the internal investigation first", "investigation_needed")
        years = self._int("safeguarding.retention_years", c.organisation_id)
        c.status, c.outcome, c.closed_at = "closed", outcome, now
        c.retain_until = now + years * YEAR
        if c.triaged_at is None:
            c.triaged_at = now
        self._log(c, "close", actor_id, now, note=self._text(note, "reason for closing"),
                  data={"outcome": outcome}, client_key=client_key)
        for g in self.db.scalars(select(AccessGrant).where(
                AccessGrant.concern_id == c.id, AccessGrant.revoked_at.is_(None))):
            g.revoked_at = now
        self.db.flush()
        return self.case(actor_id, concern_id, now)

    def reopen(self, actor_id: UUID, concern_id: UUID, now: datetime, *, reason: str,
               client_key: str) -> dict[str, Any]:
        c, _ = self._case(actor_id, concern_id, now, manage=True)
        if self._seen_key(c, client_key):
            return self.case(actor_id, concern_id, now)
        if c.status != "closed":
            raise Refused("the case is open")
        c.status, c.outcome, c.closed_at, c.retain_until = "in_progress", None, None, None
        self._log(c, "reopen", actor_id, now, note=self._text(reason, "reason"),
                  client_key=client_key)
        self.db.flush()
        return self.case(actor_id, concern_id, now)

    # ---- need-to-know access ---------------------------------------------------------------

    def _grant(self, c: Concern, person_id: UUID, actor_id: UUID, now: datetime,
               reason: str) -> AccessGrant:
        self._not_named(c, person_id)
        if not self._roles(person_id, c.organisation_id) & STAFF:
            raise Refused("only staff of this school can be given access",
                          "not_staff")
        existing = self._active_grant(person_id, c.id, now)
        if existing is not None:
            return existing
        days = self._int("safeguarding.access_grant_days", c.organisation_id)
        g = AccessGrant(concern_id=c.id, organisation_id=c.organisation_id, person_id=person_id,
                        reason=reason, granted_by=actor_id, granted_at=now,
                        expires_at=now + timedelta(days=days))
        self.db.add(g)
        self.db.flush()
        self._log(c, "access_grant", actor_id, now, note=reason,
                  data={"grant_id": str(g.id), "days": days})
        self._send(person_id, "b6.accessGranted", c, notify.Urgency.TIMELY)
        return g

    def grant_access(self, actor_id: UUID, concern_id: UUID, now: datetime, *,
                     person_id: UUID, reason: str) -> dict[str, Any]:
        c, _ = self._case(actor_id, concern_id, now, manage=True)
        if c.status == "closed":
            raise Refused("reopen the case first", "case_closed")
        g = self._grant(c, person_id, actor_id, now,
                        self._text(reason, "why they need to know", minimum=5, maximum=300))
        self.db.flush()
        return {"grant_id": str(g.id), "expires_at": g.expires_at.isoformat()}

    def revoke_access(self, actor_id: UUID, grant_id: UUID, now: datetime) -> None:
        g = self.db.get(AccessGrant, grant_id)
        if g is None:
            raise NotFound("grant")
        c, _ = self._case(actor_id, g.concern_id, now, manage=True)
        if g.revoked_at is None:
            g.revoked_at = now
            self._log(c, "access_revoke", actor_id, now, data={"grant_id": str(g.id)})
            self.db.flush()

    def access_log(self, actor_id: UUID, concern_id: UUID, now: datetime
                   ) -> list[dict[str, Any]]:
        c, _ = self._case(actor_id, concern_id, now, manage=True)
        rows = list(self.db.scalars(select(AccessLog).where(AccessLog.concern_id == c.id)
                                    .order_by(AccessLog.at, AccessLog.id)))
        labels = self.directory.staff_labels([r.person_id for r in rows])
        return [{"person": labels.get(r.person_id), "at": r.at.isoformat(), "why": r.why}
                for r in rows]

    # ---- who to call -----------------------------------------------------------------------

    def contacts(self, organisation_id: UUID, *, staff: bool) -> list[dict[str, str]]:
        return agencies.contacts(str(self._setting("safeguarding.contacts", organisation_id)),
                                 staff=staff)

    # ---- retention and privacy -------------------------------------------------------------

    def purge_expired(self, now: datetime) -> int:
        return purge_expired(self.db, now)

    # ---- individual educational plans (LIC-7) ----------------------------------------------

    def _plan(self, actor_id: UUID, plan_id: UUID, *, manage: bool = False
              ) -> tuple[m.IndividualPlan, str]:
        """Returns the plan and how the actor sees it: 'full' (welfare team, school leader) or
        'teaching' (a class teacher of the pupil: goals and accommodations of an agreed
        plan)."""
        p = self.db.get(m.IndividualPlan, plan_id)
        if p is None:
            raise NotFound("plan")
        roles = self._roles(actor_id, p.organisation_id)
        if Role.WELFARE_TEAM in roles:
            return p, "full"
        if not manage:
            if Role.SCHOOL_LEADER in roles:
                return p, "full"
            if (p.status in AGREED
                    and actor_id in self.directory.teachers_of_pupil(p.pupil_id)):
                return p, "teaching"
        raise NotFound("plan")

    def _plan_event(self, p: m.IndividualPlan, kind: str, actor_id: UUID, now: datetime, *,
                    note: str | None = None, client_key: str | None = None) -> None:
        self.db.add(m.PlanEvent(plan_id=p.id, organisation_id=p.organisation_id, kind=kind,
                                status=p.status, version=p.version, sections=dict(p.sections),
                                note=note, actor_id=actor_id, at=now, client_key=client_key))

    def _plan_seen(self, p: m.IndividualPlan, client_key: str) -> bool:
        return self.db.scalar(select(func.count()).select_from(m.PlanEvent).where(
            m.PlanEvent.plan_id == p.id, m.PlanEvent.client_key == client_key)) != 0

    def _plan_view(self, p: m.IndividualPlan, how: str) -> dict[str, Any]:
        sections = dict(p.sections)
        if how == "teaching":
            sections = {k: v for k, v in sections.items() if k in ("goals", "accommodations")}
        out: dict[str, Any] = {
            "plan_id": str(p.id), "pupil_id": str(p.pupil_id), "status": p.status,
            "version": p.version, "format_key": p.format_key,
            "format": formats.shape(p.format_key),
            "placeholder_format": p.format_key in formats.PLACEHOLDER_FORMATS,
            "sections": sections, "review_on": p.review_on.isoformat() if p.review_on else None,
            "view": how}
        if how == "full":
            out.update({"voucher": p.voucher, "need_area": p.need_area,
                        "support_plan_id": str(p.support_plan_id) if p.support_plan_id else None,
                        "decision_reference": p.decision_reference,
                        "missing": formats.missing(p.format_key, p.sections)})
        return out

    def create_plan(self, actor_id: UUID, organisation_id: UUID, pupil_id: UUID, *,
                    voucher: bool, need_area: str, sections: dict[str, Any],
                    review_on: date | None, now: datetime, client_key: str,
                    support_plan_id: UUID | None = None,
                    format_key: str = formats.PLACEHOLDER) -> dict[str, Any]:
        self._require_welfare(actor_id, organisation_id)
        existing = self.db.scalars(select(m.IndividualPlan).where(
            m.IndividualPlan.organisation_id == organisation_id,
            m.IndividualPlan.client_key == client_key)).first()
        if existing is not None:
            return self._plan_view(existing, "full")
        if self.directory.pupil_school(pupil_id) != organisation_id:
            raise NotFound("pupil")
        if not self.directory.special_data_allowed(pupil_id):
            raise Refused("this pupil's parental consent is not recorded yet",
                          "no_parent_consent")
        if need_area not in m.NEED_AREAS:
            raise Refused("unknown need area")
        try:
            clean = formats.clean(format_key, sections)
        except formats.FormatError as e:
            raise Refused(str(e)) from e
        p = m.IndividualPlan(organisation_id=organisation_id, pupil_id=pupil_id,
                             client_key=client_key, support_plan_id=support_plan_id,
                             format_key=format_key, voucher=voucher, need_area=need_area,
                             sections=clean, status="draft", version=1, review_on=review_on,
                             created_by=actor_id, updated_at=now)
        self.db.add(p)
        self.db.flush()
        self._plan_event(p, "created", actor_id, now, client_key=client_key)
        self.db.flush()
        return self._plan_view(p, "full")

    def edit_plan(self, actor_id: UUID, plan_id: UUID, *, sections: dict[str, Any],
                  review_on: date | None, now: datetime, client_key: str) -> dict[str, Any]:
        p, _ = self._plan(actor_id, plan_id, manage=True)
        if self._plan_seen(p, client_key):
            return self._plan_view(p, "full")
        if p.status not in ("draft", "returned"):
            raise Refused("only a draft or a returned plan can be edited")
        try:
            p.sections = formats.clean(p.format_key, sections)
        except formats.FormatError as e:
            raise Refused(str(e)) from e
        if p.status == "returned":
            p.status, p.version = "draft", p.version + 1
        p.review_on, p.updated_at = review_on, now
        self._plan_event(p, "edited", actor_id, now, client_key=client_key)
        self.db.flush()
        return self._plan_view(p, "full")

    # (from, to) -> needs: voucher | school | note | reference
    PLAN_STEPS: ClassVar[dict[tuple[str, str], str]] = {
        ("draft", "ready"): "", ("ready", "draft"): "",
        ("ready", "submitted"): "voucher", ("ready", "approved"): "school",
        ("submitted", "approved"): "reference", ("submitted", "returned"): "note",
        ("draft", "ended"): "note", ("ready", "ended"): "note", ("submitted", "ended"): "note",
        ("approved", "ended"): "note", ("returned", "ended"): "note",
    }

    def set_plan_status(self, actor_id: UUID, plan_id: UUID, to: str, *, now: datetime,
                        client_key: str, note: str | None = None,
                        reference: str | None = None) -> dict[str, Any]:
        """Draft -> ready (all required sections filled) -> submitted to the ministry (voucher
        pupils; the school submits by the ministry's route and records it here) -> approved
        (with the ministry's reference) or returned (with its reasons). Non-voucher plans are
        approved by the school. Any plan can be ended with a reason."""
        p, _ = self._plan(actor_id, plan_id, manage=True)
        if self._plan_seen(p, client_key):
            return self._plan_view(p, "full")
        need = self.PLAN_STEPS.get((p.status, to))
        if need is None:
            raise Refused(f"a {p.status} plan cannot become {to}")
        if need == "voucher" and not p.voucher:
            raise Refused("only voucher pupils' plans go to the ministry",
                          "not_voucher")
        if need == "school" and p.voucher:
            raise Refused("a voucher pupil's plan is approved by the ministry",
                          "ministry_approves")
        if to == "ready" and formats.missing(p.format_key, p.sections):
            raise Refused("fill the required sections first", "sections_missing")
        if need == "reference":
            p.decision_reference = self._text(reference, "ministry reference", maximum=80)
        text = self._text(note, "reason") if need == "note" else (
            self._text(note, "note") if note else None)
        p.status, p.updated_at = to, now
        self._plan_event(p, "status", actor_id, now, note=text, client_key=client_key)
        self.db.flush()
        return self._plan_view(p, "full")

    def plan(self, actor_id: UUID, plan_id: UUID) -> dict[str, Any]:
        p, how = self._plan(actor_id, plan_id)
        log_access(self.db, viewer_id=actor_id, pupil_ids=[p.pupil_id],
                   what="b6.individualPlan", organisation_id=p.organisation_id, object_id=p.id)
        out = self._plan_view(p, how)
        out["pupil"] = self.directory.pupil_names(p.organisation_id, [p.pupil_id]).get(
            p.pupil_id, "")
        out["organisation_id"] = str(p.organisation_id)
        out["can_manage"] = Role.WELFARE_TEAM in self._roles(actor_id, p.organisation_id)
        if how == "full":
            events = self.db.scalars(select(m.PlanEvent).where(m.PlanEvent.plan_id == p.id)
                                     .order_by(m.PlanEvent.seq))
            out["history"] = [{"kind": e.kind, "status": e.status, "version": e.version,
                               "note": e.note, "at": e.at.isoformat()} for e in events]
        return out

    def plans_for_pupil(self, actor_id: UUID, pupil_id: UUID) -> list[dict[str, Any]]:
        org = self.directory.pupil_school(pupil_id)
        if org is None:
            raise NotFound("pupil")
        out = []
        stmt = scoped(select(m.IndividualPlan), m.IndividualPlan.organisation_id, {org}).where(
            m.IndividualPlan.pupil_id == pupil_id).order_by(m.IndividualPlan.created_at)
        for p in self.db.scalars(stmt):
            try:
                _, how = self._plan(actor_id, p.id)
            except NotFound:
                continue
            out.append(self._plan_view(p, how))
        if out:
            log_access(self.db, viewer_id=actor_id, pupil_ids=[pupil_id],
                       what="b6.individualPlans", organisation_id=org)
        return out

    def pupils_of_school(self, actor_id: UUID, organisation_id: UUID) -> list[dict[str, str]]:
        """Every pupil's name and class, so the welfare team and leaders can choose one for a
        plan, an exemption or a concern without teaching the class themselves."""
        if not self._roles(actor_id, organisation_id) & LEADS:
            raise NotFound("school")
        return [{"pupil_id": str(i), "name": n, "class": c}
                for i, n, c in self.directory.school_pupils(organisation_id)]

    def plans_for_school(self, actor_id: UUID, organisation_id: UUID) -> list[dict[str, Any]]:
        """Every plan of the school, for its welfare team and leaders, newest change first.
        The list carries no section text: opening a plan is what shows (and logs) it."""
        if not self._roles(actor_id, organisation_id) & PLAN_READERS:
            raise NotFound("school")
        rows = list(self.db.scalars(
            scoped(select(m.IndividualPlan), m.IndividualPlan.organisation_id, {organisation_id})
            .order_by(m.IndividualPlan.updated_at.desc(), m.IndividualPlan.id)))
        names = self.directory.pupil_names(organisation_id, {p.pupil_id for p in rows})
        log_access(self.db, viewer_id=actor_id, pupil_ids=list({p.pupil_id for p in rows}),
                   what="b6.individualPlans", organisation_id=organisation_id)
        return [{"plan_id": str(p.id), "pupil_id": str(p.pupil_id),
                 "pupil": names.get(p.pupil_id, ""), "status": p.status, "version": p.version,
                 "voucher": p.voucher, "need_area": p.need_area,
                 "review_on": p.review_on.isoformat() if p.review_on else None,
                 "updated_at": p.updated_at.isoformat()} for p in rows]

    def plans_for_class(self, actor_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        """What a class's teachers need in the lesson: the goals and accommodations of their
        pupils' agreed plans, and nothing else from the plan."""
        if actor_id not in self.directory.class_teachers(class_id):
            raise NotFound("class")
        pupils = self.directory.pupils_in(class_id)
        if not pupils:
            return []
        rows = list(self.db.scalars(select(m.IndividualPlan).where(
            m.IndividualPlan.pupil_id.in_(pupils), m.IndividualPlan.status.in_(AGREED))
            .order_by(m.IndividualPlan.updated_at.desc())))
        rows = [p for p in rows if self.directory.pupil_school(p.pupil_id) == p.organisation_id]
        if not rows:
            return []
        org = rows[0].organisation_id
        names = self.directory.pupil_names(org, {p.pupil_id for p in rows})
        log_access(self.db, viewer_id=actor_id, pupil_ids=list({p.pupil_id for p in rows}),
                   what="b6.individualPlans", organisation_id=org, object_id=class_id)
        return [{**self._plan_view(p, "teaching"), "pupil": names.get(p.pupil_id, "")}
                for p in rows]

    def plan_export(self, actor_id: UUID, plan_id: UUID) -> dict[str, Any]:
        """The plan in its format's section order with Arabic and English labels, for the
        school to print or send to the ministry itself."""
        p, how = self._plan(actor_id, plan_id)
        if how != "full":
            raise NotFound("plan")
        log_access(self.db, viewer_id=actor_id, pupil_ids=[p.pupil_id],
                   what="b6.individualPlanExport", organisation_id=p.organisation_id,
                   object_id=p.id)
        names = self.directory.pupil_names(p.organisation_id, [p.pupil_id])
        return {"format_key": p.format_key,
                "placeholder_format": p.format_key in formats.PLACEHOLDER_FORMATS,
                "pupil": names.get(p.pupil_id, ""), "status": p.status, "version": p.version,
                "voucher": p.voucher, "need_area": p.need_area,
                "decision_reference": p.decision_reference,
                "review_on": p.review_on.isoformat() if p.review_on else None,
                "sections": formats.export(p.format_key, p.sections)}


def purge_expired(db: Session, now: datetime) -> int:
    """Delete closed cases whose retention date has passed, with their logs. Run nightly by
    app/privacy/job.py."""
    ids = list(db.scalars(select(Concern.id).where(
        Concern.status == "closed", Concern.retain_until <= now)))
    if ids:
        db.execute(delete(Concern).where(Concern.id.in_(ids)))
        db.flush()
    return len(ids)
