"""Explained early-warning flags (Rasikh 2031, B9; L4 "with a human follow-up step").

- Staff of a class run the weekly check; each flag lists its reasons (rules.py) and waits for a
  member of staff to record what they did. Running twice in a week changes nothing.
- Only class staff see flags (invariant 7). Pupils, parents and authorities never do; there is
  no export (never-setting).
- Referring to the welfare team raises a safeguarding flag (contracts.safeguarding) with a
  pointer to this flag, by the member of staff, never automatically.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts import safeguarding as sg
from app.modules.contracts.privacy import log_access
from app.modules.early_warning import pulse as pl
from app.modules.early_warning import rules
from app.modules.early_warning import settings as es
from app.modules.early_warning.models import Flag, FollowUp
from app.modules.early_warning.ports import Directory, SignalSource
from app.modules.policy import loader
from app.modules.policy.resolve import resolve
from app.modules.policy.store import SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN, Role.WELFARE_TEAM)
ACTIONS = ("talked_with_pupil", "contacted_family", "adjusted_teaching", "referred_welfare",
           "no_action_needed")
DOHA = timezone(timedelta(hours=3))


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


def week_start(now: datetime) -> date:
    d = now.astimezone(DOHA).date()
    return d - timedelta(days=(d.weekday() + 1) % 7)  # Sunday: the Qatar school week


@dataclass
class EarlyWarningService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    signals: SignalSource
    answers: pl.AnswerFeed = field(default_factory=pl.NoAnswers)
    labels: pl.MisconceptionLabels = field(default_factory=pl.NoLabels)

    def _staff(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.scope_level is Level.CLASS and m.scope_id == class_id:
                return c
            if m.scope_level is Level.SCHOOL and m.role is not Role.TEACHER:
                return c  # leaders, admins and the welfare team; teachers only their classes
        raise NotFound("class")

    def enabled(self, class_id: UUID) -> bool:
        loader.load()
        chain = self.directory.scope_chain(class_id)
        return resolve(es.ENABLED.key, self.settings_store.records(es.ENABLED.key, chain)
                       ).value is True

    def run(self, actor_id: UUID, class_id: UUID, now: datetime) -> list[dict[str, Any]]:
        """This week's check for the class. Idempotent within a week."""
        c = self._staff(actor_id, class_id)
        if not self.enabled(class_id):
            raise Refused("early_warning_off")
        roster = set(self.directory.pupils_in(class_id))
        wk = week_start(now)
        existing = {f.pupil_id: f for f in self.db.scalars(select(Flag).where(
            Flag.class_id == class_id, Flag.week_start == wk))}
        for s in self.signals.signals(class_id, now):
            if s.pupil_id not in roster or s.pupil_id in existing:
                continue
            why = rules.reasons(s)
            if not why:
                continue
            f = Flag(organisation_id=c.organisation_id, class_id=class_id, pupil_id=s.pupil_id,
                     week_start=wk, rules_version=rules.RULES_VERSION, reasons=why,
                     status="open", raised_at=now)
            self.db.add(f)
            existing[s.pupil_id] = f
        self.db.flush()
        return self.flags(actor_id, class_id)

    def flags(self, actor_id: UUID, class_id: UUID, *, include_closed: bool = False
              ) -> list[dict[str, Any]]:
        """Open flags first, newest week first. Pupils are listed by id; the screen shows the
        names the class page already holds. No ordering by how many reasons (not a ranking)."""
        c = self._staff(actor_id, class_id)
        stmt = scoped(select(Flag).where(Flag.class_id == class_id), Flag.organisation_id,
                      [c.organisation_id])
        if not include_closed:
            stmt = stmt.where(Flag.status == "open")
        rows = list(self.db.scalars(stmt.order_by(Flag.week_start.desc(), Flag.raised_at)))
        log_access(self.db, viewer_id=actor_id, pupil_ids=sorted({r.pupil_id for r in rows}),
                   what="b9.early_warning", organisation_id=c.organisation_id)
        ups: dict[UUID, list[FollowUp]] = {r.id: [] for r in rows}
        if rows:
            for u in self.db.scalars(select(FollowUp).where(FollowUp.flag_id.in_(list(ups)))
                                     .order_by(FollowUp.at)):
                ups[u.flag_id].append(u)
        return [{"id": str(f.id), "pupil_id": str(f.pupil_id), "week_start": f.week_start,
                 "rules_version": f.rules_version, "reasons": f.reasons, "status": f.status,
                 "raised_at": f.raised_at,
                 "follow_ups": [{"action": u.action, "note": u.note, "by": str(u.actor_id),
                                 "at": u.at} for u in ups[f.id]]} for f in rows]

    def follow_up(self, actor_id: UUID, flag_id: UUID, action: str, *, client_key: str,
                  now: datetime, note: str | None = None) -> FollowUp:
        f = self.db.get(Flag, flag_id)
        if f is None:
            raise NotFound("flag")
        self._staff(actor_id, f.class_id)
        old = self.db.scalar(select(FollowUp).where(FollowUp.flag_id == flag_id,
                                                    FollowUp.client_key == client_key))
        if old is not None:
            return old
        if action not in ACTIONS:
            raise Refused(f"action must be one of {ACTIONS}")
        u = FollowUp(organisation_id=f.organisation_id, flag_id=f.id, pupil_id=f.pupil_id,
                     actor_id=actor_id, action=action,
                     note=(note or "").strip()[:300] or None, client_key=client_key, at=now)
        self.db.add(u)
        f.status = "followed_up"
        self.db.flush()
        if action == "referred_welfare":
            sg.raise_flag(self.db, sg.FlagSource.TEACHER, [f.pupil_id], sg.FlagReason.OTHER,
                          sg.ExcerptRef("b9.early_warning_flag", f.id),
                          organisation_id=f.organisation_id, raised_by=actor_id)
        return u

    def class_pulse(self, actor_id: UUID, class_id: UUID, source_ref: UUID, since: datetime,
                    language: str) -> dict[str, Any]:
        """Live misconceptions in this lesson or task's answers, for class staff. Not stored,
        and not gated by `early_warning.enabled`: it is about questions, not about pupils at
        risk."""
        c = self._staff(actor_id, class_id)
        roster = set(self.directory.pupils_in(class_id))
        rows = [a for a in self.answers.answers(class_id, source_ref, since)
                if a.pupil_id in roster]
        out = pl.pulse(rows, self.labels, language)
        named = {UUID(p) for q in out["questions"] if q["top_wrong"]
                 for p in q["top_wrong"]["pupil_ids"]}
        log_access(self.db, viewer_id=actor_id, pupil_ids=sorted(named),
                   what="b9.class_pulse", organisation_id=c.organisation_id,
                   object_id=source_ref)
        return out
