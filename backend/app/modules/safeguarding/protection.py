"""The school's duties under the ministry's Student Protection and Care Policy (MoEHE circular 15
of 2025): the named protection officer and deputies (Art. 3-1-10), the school's own dates for the
year, and the yearly report on how far it complies.

The report is counts and dates only: no names of pupils, no case text. It is made for the school,
which decides whether to send it; Rasikh sends it nowhere. A member of staff who is named in an
allegation does not see that case in the figures either, so the report cannot tip them off.
"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from statistics import median
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.modules.safeguarding import agencies
from app.modules.safeguarding import models as m
from app.modules.safeguarding.models import Action, Concern, Escalation, Officer, ProtectionYear
from app.modules.safeguarding.service import (
    LEADS,
    PLAN_READERS,
    PUPIL_WORRIES,
    Forbidden,
    NotFound,
    Refused,
    SafeguardingService,
)
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped

REPORT_VERSION = "protection-year-v1"
SCHOOL_TZ = ZoneInfo("Asia/Qatar")
REVIEW_YEARS = 3  # Art. 4: the policy is reviewed every three years
YEAR_DATES = ("shared_with_staff_on", "shared_with_families_on", "pupils_taught_on",
              "staff_trained_on", "backgrounds_checked_on", "policy_reviewed_on")
OFFICER_FIELDS = ("name", "phone", "covers", "accreditation", "trained_on", "ministry_told_on")


def school_year_of(d: date) -> str:
    """Qatar's school year starts in late August: from 1 August a date is in year Y-(Y+1)."""
    start = d.year if d.month >= 8 else d.year - 1
    return f"{start}-{start + 1}"


def _bounds(school_year: str) -> tuple[date, date]:
    a, _, b = school_year.partition("-")
    if not (len(a) == len(b) == 4 and a.isdigit() and b.isdigit() and int(b) == int(a) + 1):
        raise Refused("a school year is written like 2026-2027")
    return date(int(a), 8, 1), date(int(b), 7, 31)


@dataclass
class ProtectionService:
    sg: SafeguardingService

    # ---- the officer -----------------------------------------------------------------------

    def _current(self, organisation_id: UUID) -> list[Officer]:
        """Officers still in post and still on the welfare team: only the team sees cases."""
        team = set(self.sg.directory.welfare_team(organisation_id))
        rows = self.sg.db.scalars(scoped(select(Officer), Officer.organisation_id,
                                         {organisation_id}).where(Officer.ended_on.is_(None)))
        return sorted((o for o in rows if o.person_id in team),
                      key=lambda o: (o.kind != "officer", o.started_on, o.name))

    @staticmethod
    def _card(o: Officer) -> dict[str, Any]:
        return {"name": o.name, "kind": o.kind, "phone": o.phone, "covers": o.covers}

    def for_staff(self, actor_id: UUID, organisation_id: UUID) -> dict[str, Any]:
        """Who to go to with a worry, for every member of staff. Leaders and admins also get
        what they need to manage the post."""
        roles = self.sg._require_staff(actor_id, organisation_id)
        current = self._current(organisation_id)
        out: dict[str, Any] = {
            "officers": [self._card(o) for o in current],
            "contacts": self.sg.contacts(organisation_id, staff=True),
            "can_manage": bool(roles & LEADS - {Role.WELFARE_TEAM}),
        }
        if out["can_manage"]:
            inpost = {o.id for o in current}
            rows = self.sg.db.scalars(scoped(select(Officer), Officer.organisation_id,
                                             {organisation_id}).order_by(Officer.started_on))
            out["all"] = [{
                "officer_id": str(o.id), "person_id": str(o.person_id), **self._card(o),
                "accreditation": o.accreditation,
                "trained_on": o.trained_on.isoformat() if o.trained_on else None,
                "ministry_told_on": (o.ministry_told_on.isoformat() if o.ministry_told_on
                                     else None),
                "started_on": o.started_on.isoformat(),
                "ended_on": o.ended_on.isoformat() if o.ended_on else None,
                "left_team": o.ended_on is None and o.id not in inpost} for o in rows]
            out["team"] = [{"person_id": str(i), "name": n}
                           for i, n, r in self.sg.directory.school_staff(organisation_id)
                           if Role.WELFARE_TEAM.value in r]
        return out

    def for_family(self, actor_id: UUID, pupil_id: UUID) -> dict[str, Any]:
        """The officer's name and phone and the public numbers, for a pupil or their parent."""
        school = self.sg.directory.pupil_school(pupil_id)
        own = self.sg.directory.pupil_of(actor_id) == pupil_id
        if school is None or not (own or actor_id in self.sg.directory.parents_of(pupil_id)):
            raise NotFound("pupil")
        shown = self.sg._bool("safeguarding.officer_shown_to_families", school)
        return {"officers": [self._card(o) for o in self._current(school)] if shown else [],
                "contacts": self.sg.contacts(school, staff=False),
                "can_ask": own and self.sg._bool("safeguarding.pupils_can_ask", school),
                "worries": list(PUPIL_WORRIES)}

    def for_me(self, actor_id: UUID) -> dict[str, Any]:
        pupil = self.sg.directory.pupil_of(actor_id)
        if pupil is None:
            raise NotFound("pupil")
        return self.for_family(actor_id, pupil)

    def _manager(self, actor_id: UUID, organisation_id: UUID) -> None:
        if not self.sg._roles(actor_id, organisation_id) & {Role.SCHOOL_LEADER,
                                                            Role.SCHOOL_ADMIN}:
            raise Forbidden("school leaders and admins")

    def _set(self, o: Officer, values: dict[str, Any], today: date) -> None:
        for k in OFFICER_FIELDS:
            if k not in values:
                continue
            v = values[k]
            if isinstance(v, str):
                v = v.strip() or None
            if isinstance(v, date) and v > today:
                raise Refused("that date is in the future", "future_date")
            setattr(o, k, v)
        if not o.name:
            raise Refused("write the officer's name", "name_needed")

    def appoint(self, actor_id: UUID, organisation_id: UUID, *, person_id: UUID, kind: str,
                values: dict[str, Any], now: datetime, client_key: str) -> dict[str, Any]:
        self._manager(actor_id, organisation_id)
        db, today = self.sg.db, now.astimezone(SCHOOL_TZ).date()
        mine = scoped(select(Officer), Officer.organisation_id, {organisation_id})
        if db.scalars(mine.where(Officer.client_key == client_key)).first() is None:
            if kind not in m.OFFICER_KINDS:
                raise Refused("unknown kind")
            if Role.WELFARE_TEAM not in self.sg._roles(person_id, organisation_id):
                raise Refused("give them the welfare team role first", "not_welfare")
            if db.scalars(mine.where(Officer.person_id == person_id,
                                     Officer.ended_on.is_(None))).first() is not None:
                raise Refused("that person already holds the post", "already_officer")
            o = Officer(organisation_id=organisation_id, person_id=person_id, kind=kind,
                        client_key=client_key, name="", started_on=today,
                        appointed_by=actor_id)
            self._set(o, values, today)
            db.add(o)
            db.flush()
        return self.for_staff(actor_id, organisation_id)

    def _officer(self, actor_id: UUID, officer_id: UUID) -> Officer:
        o = self.sg.db.get(Officer, officer_id)
        if o is None:
            raise NotFound("officer")
        self._manager(actor_id, o.organisation_id)
        return o

    def change(self, actor_id: UUID, officer_id: UUID, values: dict[str, Any],
               now: datetime) -> dict[str, Any]:
        o = self._officer(actor_id, officer_id)
        if o.ended_on is not None:
            raise Refused("that appointment has ended", "ended")
        self._set(o, values, now.astimezone(SCHOOL_TZ).date())
        self.sg.db.flush()
        return self.for_staff(actor_id, o.organisation_id)

    def end(self, actor_id: UUID, officer_id: UUID, now: datetime) -> dict[str, Any]:
        o = self._officer(actor_id, officer_id)
        if o.ended_on is None:
            o.ended_on, o.ended_by = now.astimezone(SCHOOL_TZ).date(), actor_id
            self.sg.db.flush()
        return self.for_staff(actor_id, o.organisation_id)

    # ---- the school's own dates --------------------------------------------------------------

    def _year(self, organisation_id: UUID, school_year: str) -> ProtectionYear | None:
        return self.sg.db.scalars(scoped(select(ProtectionYear), ProtectionYear.organisation_id,
                                         {organisation_id})
                                  .where(ProtectionYear.school_year == school_year)).first()

    def record_year(self, actor_id: UUID, organisation_id: UUID, school_year: str,
                    values: dict[str, Any], now: datetime) -> dict[str, Any]:
        """The whole form each time, so sending it twice changes nothing (invariant 6)."""
        self._reader(actor_id, organisation_id)
        _bounds(school_year)
        today = now.astimezone(SCHOOL_TZ).date()
        if any(values.get(k) is not None and values[k] > today for k in YEAR_DATES):
            raise Refused("that date is in the future", "future_date")
        row = self._year(organisation_id, school_year)
        if row is None:
            row = ProtectionYear(organisation_id=organisation_id, school_year=school_year,
                                 updated_by=actor_id, updated_at=now)
            self.sg.db.add(row)
        for k in (*YEAR_DATES, "staff_trained"):
            setattr(row, k, values.get(k))
        row.updated_by, row.updated_at = actor_id, now
        self.sg.db.flush()
        return self.report(actor_id, organisation_id, school_year, now)

    # ---- the yearly report -------------------------------------------------------------------

    def _reader(self, actor_id: UUID, organisation_id: UUID) -> None:
        if not self.sg._roles(actor_id, organisation_id) & PLAN_READERS:
            raise Forbidden("welfare team or school leader")

    def report(self, actor_id: UUID, organisation_id: UUID, school_year: str | None,
               now: datetime) -> dict[str, Any]:
        self._reader(actor_id, organisation_id)
        year = school_year or school_year_of(now.astimezone(SCHOOL_TZ).date())
        first, last = _bounds(year)
        since = datetime.combine(first, time.min, SCHOOL_TZ)
        until = datetime.combine(last + timedelta(days=1), time.min, SCHOOL_TZ)
        db = self.sg.db
        # Pattern alerts join concerns already counted, so they are not concerns of their own.
        cases = [c for c in db.scalars(
            scoped(select(Concern), Concern.organisation_id, {organisation_id}).where(
                Concern.raised_at >= since, Concern.raised_at < until,
                Concern.about_person.is_distinct_from(actor_id)))
            if c.source != "system"]
        ids = [c.id for c in cases]
        referred: dict[UUID, set[str]] = {}
        for e in db.scalars(select(Escalation).where(Escalation.concern_id.in_(ids),
                                                     Escalation.agency.is_not(None))):
            referred.setdefault(e.concern_id, set()).add(e.agency_key or "other")
        investigated = set(db.scalars(select(Action.concern_id).where(
            Action.concern_id.in_(ids), Action.kind == "investigation")))
        triaged = [c for c in cases if c.triaged_at is not None]
        waits = [(c.triaged_at - c.raised_at).total_seconds() / 3600 for c in triaged
                 if c.triaged_at is not None]
        # On time: read before its due time, or not yet due. Immediate danger is due at once, so
        # those cases have their own line below.
        timed = [c for c in cases if c.urgency != "immediate"]
        late = sum(1 for c in timed if (c.triaged_at or now) > c.triage_due_at)
        immediate = [c for c in cases if c.urgency == "immediate"]
        allegations = [c for c in cases if c.category == "staff_allegation"]
        officers = list(db.scalars(scoped(select(Officer), Officer.organisation_id,
                                          {organisation_id})
                                   .where(Officer.started_on <= last)
                                   .order_by(Officer.started_on)))
        officers = [o for o in officers if o.ended_on is None or o.ended_on >= first]
        row = self._year(organisation_id, year)
        dates = {k: getattr(row, k) if row else None for k in YEAR_DATES}
        current = self._current(organisation_id)
        in_post = (current if first <= now.astimezone(SCHOOL_TZ).date() <= last else officers)
        reviewed = self._last_review(organisation_id, year)

        def dated(k: str) -> tuple[str, str | None]:
            d = dates[k]
            return ("done" if d else "missing", d.isoformat() if d else None)

        def every(need: Iterable[Concern], ok: set[UUID]) -> tuple[str, str | None]:
            need = list(need)
            if not need:
                return "none", None
            return ("done" if all(c.id in ok for c in need) else "missing"), None

        at_once = {c for c, keys in referred.items() if keys & agencies.AT_ONCE}
        due = last.replace(year=last.year - REVIEW_YEARS)
        told = [o.ministry_told_on for o in in_post]
        duties = {
            "officer_named": ("done" if in_post else "missing", None),
            "ministry_told": ("done" if told and all(told) else "missing", None),
            "shared_with_staff": dated("shared_with_staff_on"),
            "shared_with_families": dated("shared_with_families_on"),
            "pupils_taught": dated("pupils_taught_on"),
            "staff_trained": dated("staff_trained_on"),
            "backgrounds_checked": dated("backgrounds_checked_on"),
            "policy_reviewed": ("done" if reviewed and reviewed > due else "missing",
                                reviewed.isoformat() if reviewed else None),
            "danger_reported": every(immediate, at_once),
            "allegations_investigated": every(allegations, investigated),
        }
        return {
            "school_year": year, "from": first.isoformat(), "to": last.isoformat(),
            "made_at": now.isoformat(), "version": REPORT_VERSION,
            "officers": [{**self._card(o), "started_on": o.started_on.isoformat(),
                          "ended_on": o.ended_on.isoformat() if o.ended_on else None}
                         for o in officers],
            "duties": [{"key": k, "state": s, "on": d} for k, (s, d) in duties.items()],
            "dates": {**{k: d.isoformat() if d else None for k, d in dates.items()},
                      "staff_trained": row.staff_trained if row else None},
            "concerns": {
                "total": len(cases),
                "open": sum(1 for c in cases if c.status != "closed"),
                "asked_by_pupils": sum(1 for c in cases if c.source == "pupil"),
                "by_category": dict(Counter(c.category for c in cases)),
                "by_urgency": dict(Counter(c.urgency for c in cases)),
                "by_outcome": dict(Counter(c.outcome for c in cases if c.outcome)),
                "by_agency": dict(Counter(k for keys in referred.values() for k in keys)),
                "read_late": late,
                "median_hours_to_read": round(median(waits), 1) if waits else None,
                "immediate": len(immediate),
                "immediate_reported": sum(1 for c in immediate if c.id in at_once),
                "allegations": len(allegations),
                "allegations_investigated": sum(1 for c in allegations if c.id in investigated),
            },
        }

    def _last_review(self, organisation_id: UUID, school_year: str) -> date | None:
        return self.sg.db.scalars(
            scoped(select(ProtectionYear.policy_reviewed_on), ProtectionYear.organisation_id,
                   {organisation_id})
            .where(ProtectionYear.school_year <= school_year,
                   ProtectionYear.policy_reviewed_on.is_not(None))
            .order_by(ProtectionYear.policy_reviewed_on.desc())).first()
