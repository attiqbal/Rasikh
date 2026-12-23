"""The learner pathway service: each pupil's route through their class's standards, worked out
live from the continuous assessment record on every read.

Who sees what (invariant 7): staff of the class see every pupil in it; a pupil sees their own;
a parent sees their own child only, behind `pathways.parents_see`. Staff views are written to
the access log (who saw a pupil's data). Pupils never see other pupils, and nothing here ranks.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.assignments.access import (
    Forbidden,
    NotFound,
    Refused,
    require_parent,
    require_pupil,
    require_staff,
)
from app.modules.contracts.evidence import (
    EvidenceEvent,
    EvidenceSource,
    is_reported_evidence,
    record_evidence,
)
from app.modules.contracts.privacy import log_access
from app.modules.learning_loop.service import LearningLoopService
from app.modules.learning_loop.wellbeing import SCHOOL_TZ
from app.modules.pathways import method as pm
from app.modules.pathways.models import REASON_MAX, Adjustment
from app.modules.pathways.ports import (
    Directory,
    EvidenceRecord,
    LiveLessons,
    Materials,
    NoLiveLessons,
    RouteStandards,
)
from app.modules.policy.store import ScopeChain
from app.modules.schools.service import SchoolClass
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import Framework, Standard

__all__ = ["Forbidden", "NotFound", "Refused", "PathwayService"]

CONFIRM_ORIGIN = "pathways.confirm"
CONFIRM_METHOD = "pathways.teacher-confirm-v1"
PRACTICE_ACTIVITIES = (pm.Activity.LEARN, pm.Activity.RELEARN, pm.Activity.PRACTISE,
                       pm.Activity.REFRESH)
PRACTICE_DAYS = 7

# What each activity asks, in the pupil's words (Arabic first; screens choose the language).
ACTIVITY_TEXT: dict[pm.Activity, tuple[str, str]] = {
    pm.Activity.LEARN: ("ابدأ بالدرس ثم تدرّب", "Start with the lesson, then practise"),
    pm.Activity.RELEARN: ("ارجع إلى الدرس والمثال المحلول، ثم تدرّب على أسئلة أسهل",
                          "Go back to the lesson and worked example, then practise easier "
                          "questions"),
    pm.Activity.PRACTISE: ("تدرّب: الأسئلة تتكيّف مع مستواك",
                           "Practise: the questions adapt to you"),
    pm.Activity.SHOW: ("أنت جاهز لتُري معلّمك ما تعلّمته", "You're ready to show your teacher"),
    pm.Activity.REFRESH: ("راجع سريعًا لتثبيت ما تعلّمته", "A quick refresh to keep it secure"),
    pm.Activity.STRETCH: ("أتقنته: جرّب تحديًا أو ساعد زميلًا",
                          "Secure: try a challenge or help a classmate"),
    pm.Activity.LATER: ("بعد إتقان الخطوات السابقة", "After the steps before it"),
}


def _today(now: datetime) -> date:
    return now.astimezone(SCHOOL_TZ).date()


@dataclass
class Route:
    framework: Framework
    order: list[UUID]
    standards: dict[UUID, Standard]  # route standards and their outside prerequisites
    prerequisites: dict[UUID, list[UUID]]


@dataclass
class PathwayService:
    db: Session
    directory: Directory
    loop: LearningLoopService
    standards: RouteStandards
    evidence: EvidenceRecord
    materials: Materials
    live: LiveLessons = field(default_factory=NoLiveLessons)

    # ---- settings --------------------------------------------------------------------------

    def _chain(self, class_id: UUID) -> ScopeChain:
        return self.directory.scope_chain(class_id)

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self.loop.setting(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def _rules(self, chain: ScopeChain) -> pm.Rules:
        return pm.Rules(secure_share=self._int("pathways.secure_percent", chain) / 100,
                        min_reported=self._int("pathways.min_reported_results", chain),
                        next_steps=self._int("pathways.next_steps", chain))

    def _require_on(self, class_id: UUID) -> None:
        if self.loop.setting("pathways.enabled", self._chain(class_id)) is not True:
            raise Refused("learner pathways are switched off at this school")

    # ---- the route -------------------------------------------------------------------------

    def _framework(self, subject: str) -> Framework:
        fws = list(self.standards.frameworks_for(subject))
        if not fws:
            raise Refused(f"no standards are loaded for {subject}")
        # Official standards first; a placeholder framework only when there is nothing else.
        return sorted(fws, key=lambda f: (f.provenance is not Provenance.OFFICIAL, f.code))[0]

    def route(self, c: SchoolClass, subject: str) -> Route:
        fw = self._framework(subject)
        on_route = list(self.standards.standards_for(fw.id, c.grade))
        if not on_route:
            raise Refused(f"no {subject} standards for grade {c.grade}")
        stds = {s.id: s for s in on_route}
        prereq: dict[UUID, list[UUID]] = {}
        for s in on_route:
            ps = list(self.standards.prerequisites(s.id))
            prereq[s.id] = [p.id for p in ps]
            for p in ps:
                stds.setdefault(p.id, p)
        order = pm.route([s.id for s in on_route], prereq)
        return Route(fw, order, stds, prereq)

    # ---- mastery from the continuous assessment record -------------------------------------

    def _events_by_pupil(self, organisation_id: UUID, pupils: Sequence[UUID]
                         ) -> dict[UUID, list[EvidenceEvent]]:
        out: dict[UUID, list[EvidenceEvent]] = defaultdict(list)
        for e in self.evidence.events(self.db, organisation_id, pupils):
            out[e.pupil_id].append(e)
        return out

    @staticmethod
    def _match(events: Sequence[EvidenceEvent], s: Standard) -> list[EvidenceEvent]:
        return [e for e in events if e.standard_code == s.code
                and (e.framework_id is None or e.framework_id == s.framework_id)]

    def _adjustments(self, class_id: UUID, pupils: Sequence[UUID]
                     ) -> dict[UUID, dict[UUID, Adjustment]]:
        """The adjustment in force per pupil and standard (the latest row; `clear` clears)."""
        out: dict[UUID, dict[UUID, Adjustment]] = defaultdict(dict)
        if not pupils:
            return out
        for a in self.db.scalars(select(Adjustment).where(
                Adjustment.class_id == class_id, Adjustment.pupil_id.in_(list(pupils)))
                .order_by(Adjustment.seq)):
            if a.action == "clear":
                out[a.pupil_id].pop(a.standard_id, None)
            else:
                out[a.pupil_id][a.standard_id] = a
        return out

    def _pathway(self, r: Route, events: Sequence[EvidenceEvent],
                 adj: dict[UUID, Adjustment], rules: pm.Rules) -> pm.Pathway:
        masteries = {sid: pm.mastery(self._match(events, s), rules,
                                     confirmed=getattr(adj.get(sid), "action", "") == "confirm")
                     for sid, s in r.standards.items()}
        return pm.pathway(r.order, r.prerequisites, masteries, rules,
                          pinned={s for s, a in adj.items() if a.action == "pin"},
                          skipped={s for s, a in adj.items() if a.action == "skip"})

    # ---- views -----------------------------------------------------------------------------

    @staticmethod
    def _mastery_json(m: pm.Mastery) -> dict[str, Any]:
        return {"state": m.state.value, "reported_results": m.reported_n,
                "reported_recent": m.reported_recent, "practice_results": m.practice_n,
                "practice_recent": m.practice_recent,
                "last_evidence_at": m.last_at.isoformat() if m.last_at else None,
                "teacher_confirmed": m.confirmed, "method_version": m.method}

    def _step_json(self, st: pm.Step, materials: dict[UUID, list[dict[str, Any]]],
                   *, full: bool) -> dict[str, Any]:
        ar, en = ACTIVITY_TEXT[st.activity]
        out: dict[str, Any] = {
            "standard_id": str(st.standard_id), "status": st.status.value,
            "activity": st.activity.value, "activity_ar": ar, "activity_en": en,
            "waiting_on": [str(x) for x in st.waiting_on], "pinned": st.pinned,
            "catch_up_for": str(st.catch_up_for) if st.catch_up_for else None,
            "mastery": self._mastery_json(st.mastery)}
        if full:
            # Hybrid: the same step can be learned in class (a released lesson), anywhere
            # (lesson pages and adaptive practice) or offline (B8 lesson packs on closure days).
            out["materials"] = materials.get(st.standard_id, []) + [
                {"kind": "practice", "mode": "anywhere", "adaptive": True}]
        return out

    def _view(self, r: Route, p: pm.Pathway, materials: dict[UUID, list[dict[str, Any]]],
              *, full: bool = True) -> dict[str, Any]:
        ids = [st.standard_id for st in p.steps]
        return {"method_version": p.method,
                "framework": {"code": r.framework.code,
                              "provenance": r.framework.provenance.value},
                "rules": {"secure_percent": round(p.rules.secure_share * 100),
                          "min_reported_results": p.rules.min_reported},
                "progress": {"secure": p.secure, "on_route": p.total},
                "next_steps": [str(s) for s in p.next_steps],
                "steps": [self._step_json(st, materials, full=full) for st in p.steps],
                "labels": self.standards.labels(ids),
                "note": "Live: worked out from every check, mark and practice session as it "
                        "happens. Only teacher-checked work makes a step secure; practice "
                        "guides what to do next."}

    def _one(self, c: SchoolClass, pupil_id: UUID, subject: str, now: datetime
             ) -> dict[str, Any]:
        self._require_on(c.id)
        r = self.route(c, subject)
        rules = self._rules(self._chain(c.id))
        events = self._events_by_pupil(c.organisation_id, [pupil_id]).get(pupil_id, [])
        adj = self._adjustments(c.id, [pupil_id]).get(pupil_id, {})
        p = self._pathway(r, events, adj, rules)
        mats = self._with_live(c.id, self.materials.for_pupil(pupil_id, c.id, _today(now)), now)
        return {"class_id": str(c.id), "pupil_id": str(pupil_id), "subject": subject,
                "as_of": now.isoformat(), **self._view(r, p, mats)}

    def _with_live(self, class_id: UUID, mats: dict[UUID, list[dict[str, Any]]],
                   now: datetime) -> dict[UUID, list[dict[str, Any]]]:
        """Item 20: show a scheduled live lesson against the step whose lesson is planned for
        the same school day, from today on. Callers have authorised the class already."""
        days = {date.fromisoformat(m["planned_for"]) for items in mats.values() for m in items
                if m.get("kind") == "lesson" and m.get("planned_for")}
        days = {d for d in days if d >= _today(now)}
        if not days:
            return mats
        start = datetime.combine(min(days), time.min, SCHOOL_TZ)
        end = datetime.combine(max(days) + timedelta(days=1), time.min, SCHOOL_TZ)
        by_day: dict[date, list[dict[str, Any]]] = defaultdict(list)
        for m in self.live.scheduled(class_id, start, end):
            by_day[datetime.fromisoformat(m["starts_at"]).astimezone(SCHOOL_TZ).date()].append(m)
        return {sid: [{**m, "live": by_day.get(date.fromisoformat(m["planned_for"]), [])}
                      if m.get("kind") == "lesson" and m.get("planned_for") else m
                      for m in items] for sid, items in mats.items()}

    def my_pathway(self, pupil_id: UUID, class_id: UUID, subject: str,
                   now: datetime) -> dict[str, Any]:
        c = require_pupil(self.directory, pupil_id, class_id)
        return self._one(c, pupil_id, subject, now)

    def child_pathway(self, parent_id: UUID, pupil_id: UUID, class_id: UUID, subject: str,
                      now: datetime) -> dict[str, Any]:
        c = require_parent(self.directory, parent_id, pupil_id, class_id)
        if self.loop.setting("pathways.parents_see", self._chain(class_id)) is not True:
            raise Forbidden("pathways are not shown to parents at this school")
        return self._one(c, pupil_id, subject, now)

    def pupil_pathway(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, subject: str,
                      now: datetime) -> dict[str, Any]:
        c = require_staff(self.directory, actor_id, class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("pupil")
        log_access(self.db, viewer_id=actor_id, pupil_ids=[pupil_id], what="pathways.pupil",
                   organisation_id=c.organisation_id)
        return self._one(c, pupil_id, subject, now)

    def class_view(self, actor_id: UUID, class_id: UUID, subject: str,
                   now: datetime) -> dict[str, Any]:
        """The teacher's live progress board: every pupil's place on the route, who is ready to
        show a step, and how many pupils are at each status per standard. Pupils in roster
        order; never sorted by progress."""
        c = require_staff(self.directory, actor_id, class_id)
        self._require_on(class_id)
        r = self.route(c, subject)
        rules = self._rules(self._chain(class_id))
        pupils = list(self.directory.pupils_in(class_id))
        events = self._events_by_pupil(c.organisation_id, pupils)
        adj = self._adjustments(class_id, pupils)
        rows = []
        by_std: dict[UUID, dict[str, int]] = {s: defaultdict(int) for s in r.order}
        ready_to_show: list[dict[str, str]] = []
        for pid in pupils:
            p = self._pathway(r, events.get(pid, []), adj.get(pid, {}), rules)
            for st in p.steps:
                if st.catch_up_for is None:
                    by_std[st.standard_id][st.status.value] += 1
                if st.activity is pm.Activity.SHOW:
                    ready_to_show.append({"pupil_id": str(pid),
                                          "standard_id": str(st.standard_id)})
            rows.append({"pupil_id": str(pid),
                         "progress": {"secure": p.secure, "on_route": p.total},
                         "next_steps": [str(s) for s in p.next_steps],
                         "catch_up": [str(st.standard_id) for st in p.steps
                                      if st.catch_up_for is not None],
                         "steps": {str(st.standard_id): st.status.value for st in p.steps
                                   if st.catch_up_for is None}})
        log_access(self.db, viewer_id=actor_id, pupil_ids=pupils, what="pathways.class",
                   organisation_id=c.organisation_id)
        ids = set(r.order) | {UUID(x) for row in rows for x in row["catch_up"]}
        return {"class_id": str(class_id), "subject": subject, "as_of": now.isoformat(),
                "method_version": pm.PATHWAY_METHOD, "route": [str(s) for s in r.order],
                "framework": {"code": r.framework.code,
                              "provenance": r.framework.provenance.value},
                "pupils": rows,
                "standards": {str(s): dict(v) for s, v in by_std.items()},
                "ready_to_show": ready_to_show, "labels": self.standards.labels(ids)}

    # ---- teacher adjustments ---------------------------------------------------------------

    def adjust(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, standard_id: UUID, *,
               action: str, reason: str | None, client_key: str, now: datetime) -> Adjustment:
        c = require_staff(self.directory, actor_id, class_id)
        found = self.db.scalar(select(Adjustment).where(Adjustment.class_id == class_id,
                                                        Adjustment.client_key == client_key))
        if found is not None:
            return found  # idempotent (invariant 6)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("pupil")
        if action not in ("pin", "skip", "confirm", "clear"):
            raise Refused("action is pin, skip, confirm or clear")
        reason = (reason or "").strip() or None
        if reason and len(reason) > REASON_MAX:
            raise Refused(f"a reason is at most {REASON_MAX} characters")
        if action in ("skip", "confirm") and not reason:
            raise Refused("say why, so the pupil's record explains the change")
        std = next(iter(self.standards.by_ids([standard_id])), None)
        if std is None:
            raise NotFound("standard")
        before = self._adjustments(class_id, [pupil_id]).get(pupil_id, {}).get(standard_id)
        a = Adjustment(organisation_id=c.organisation_id, class_id=class_id, pupil_id=pupil_id,
                       standard_id=standard_id, action=action, reason=reason,
                       actor_id=actor_id, at=now, client_key=client_key)
        self.db.add(a)
        try:
            self.db.flush()
        except IntegrityError as exc:
            raise Refused("that change was already made") from exc
        if before is not None and before.action == "confirm" and action != "confirm":
            self.evidence.retract(self.db, CONFIRM_ORIGIN, [before.id])
        if action == "confirm":
            # A teacher's judgement is reported evidence (contracts.evidence TEACHER).
            record_evidence(self.db, [EvidenceEvent(
                pupil_id=pupil_id, standard_code=std.code, framework_id=std.framework_id,
                source=EvidenceSource.TEACHER, score=1.0, at=now,
                organisation_id=c.organisation_id, origin_kind=CONFIRM_ORIGIN, origin_id=a.id,
                method=CONFIRM_METHOD)])
        return a

    def history(self, actor_id: UUID, class_id: UUID, pupil_id: UUID) -> list[dict[str, Any]]:
        require_staff(self.directory, actor_id, class_id)
        rows = self.db.scalars(select(Adjustment).where(
            Adjustment.class_id == class_id, Adjustment.pupil_id == pupil_id)
            .order_by(Adjustment.seq))
        return [adjustment_json(a) for a in rows]

    # ---- individualised exercises ----------------------------------------------------------

    def send_practice(self, actor_id: UUID, class_id: UUID, subject: str, *, client_key: str,
                      now: datetime) -> dict[str, Any]:
        """One click: every pupil gets practice on their own next steps that need practice.
        Pupils with the same steps share one assignment; each pupil sees only their own. Items
        inside each session are ordered for that pupil (adaptive-pick-v1)."""
        c = require_staff(self.directory, actor_id, class_id)
        self._require_on(class_id)
        r = self.route(c, subject)
        rules = self._rules(self._chain(class_id))
        pupils = list(self.directory.pupils_in(class_id))
        events = self._events_by_pupil(c.organisation_id, pupils)
        adj = self._adjustments(class_id, pupils)
        groups: dict[tuple[UUID, ...], list[UUID]] = defaultdict(list)
        with_items: dict[UUID, bool] = {}
        scopes = list(self._chain(class_id).ids().values())
        for pid in pupils:
            p = self._pathway(r, events.get(pid, []), adj.get(pid, {}), rules)
            acts = {st.standard_id: st.activity for st in p.steps}
            steps = []
            for sid in p.next_steps:
                if acts.get(sid) not in PRACTICE_ACTIVITIES:
                    continue
                if sid not in with_items:
                    with_items[sid] = bool(self.standards.items_for_standard(sid, scopes))
                if with_items[sid]:
                    steps.append(sid)
            if steps:
                groups[tuple(sorted(steps, key=str))].append(pid)
        made: list[dict[str, Any]] = []
        given = 0
        for n, (steps_key, members) in enumerate(sorted(groups.items(),
                                                        key=lambda kv: [str(x) for x in kv[0]])):
            a = self.loop.assign_practice(
                actor_id, class_id, list(steps_key), opens_at=now,
                closes_at=now + timedelta(days=PRACTICE_DAYS),
                client_key=f"{client_key[:56]}:{n}", now=now, pupil_ids=members)
            made.append({"assignment_id": str(a.id), "standards": [str(s) for s in steps_key],
                         "pupils": len(members)})
            given += len(members)
        return {"assignments": made, "pupils_with_practice": given,
                "pupils_without": len(pupils) - given}

    # ---- the skills record -----------------------------------------------------------------

    def _skills(self, pupil_id: UUID, organisation_id: UUID, chain: ScopeChain
                ) -> dict[str, Any]:
        rules = self._rules(chain)
        events = self._events_by_pupil(organisation_id, [pupil_id]).get(pupil_id, [])
        by_key: dict[tuple[UUID | None, str], list[EvidenceEvent]] = defaultdict(list)
        for e in events:
            by_key[(e.framework_id, e.standard_code)].append(e)
        secured: list[dict[str, Any]] = []
        for (fw, code), evs in sorted(by_key.items(), key=lambda kv: kv[0][1]):
            if fw is None:
                continue
            m = pm.mastery(evs, rules)
            if m.state is not pm.State.SECURE:
                continue
            s = self.standards.standard(fw, code)
            if s is None:
                continue
            rep = [e for e in evs if is_reported_evidence(e.source)]
            secured.append({
                "standard_id": str(s.id), "code": s.code, "grade": s.grade,
                "competencies": list(self.standards.competencies(s.id)),
                "evidence": sorted({e.source.value for e in rep}),
                "first_secured_on": rep[0].at.date().isoformat() if rep else None,
                "last_shown_on": rep[-1].at.date().isoformat() if rep else None})
        subjects = self.standards.subjects_of(UUID(x["standard_id"]) for x in secured)
        by_subject: dict[str, list[dict[str, Any]]] = defaultdict(list)
        comps: dict[str, int] = defaultdict(int)
        for x in secured:
            by_subject[subjects.get(UUID(x["standard_id"]), "other")].append(x)
            for k in x["competencies"]:
                comps[k] += 1
        return {"pupil_id": str(pupil_id), "method_version": pm.MASTERY_METHOD,
                "subjects": dict(by_subject), "competencies": dict(comps),
                "labels": self.standards.labels(UUID(x["standard_id"]) for x in secured),
                "note": "A record of skills this pupil has shown in work a teacher checked. "
                        "Practice never counts. It is not a qualification or certificate; "
                        "each skill can be issued as a verifiable Open Badge by the school."}

    def my_skills(self, pupil_id: UUID, class_id: UUID) -> dict[str, Any]:
        c = require_pupil(self.directory, pupil_id, class_id)
        self._require_on(class_id)
        return self._skills(pupil_id, c.organisation_id, self._chain(class_id))

    def child_skills(self, parent_id: UUID, pupil_id: UUID, class_id: UUID) -> dict[str, Any]:
        c = require_parent(self.directory, parent_id, pupil_id, class_id)
        if self.loop.setting("pathways.parents_see", self._chain(class_id)) is not True:
            raise Forbidden("pathways are not shown to parents at this school")
        return self._skills(pupil_id, c.organisation_id, self._chain(class_id))

    def pupil_skills(self, actor_id: UUID, class_id: UUID, pupil_id: UUID) -> dict[str, Any]:
        c = require_staff(self.directory, actor_id, class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("pupil")
        log_access(self.db, viewer_id=actor_id, pupil_ids=[pupil_id], what="pathways.skills",
                   organisation_id=c.organisation_id)
        return self._skills(pupil_id, c.organisation_id, self._chain(class_id))


def adjustment_json(a: Adjustment) -> dict[str, Any]:
    return {"id": str(a.id), "pupil_id": str(a.pupil_id), "standard_id": str(a.standard_id),
            "action": a.action, "reason": a.reason, "at": a.at.isoformat()}
