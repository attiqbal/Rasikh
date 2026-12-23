"""Learner profile service (WS9): the only way other modules and the API use the learner profile.

Each week it builds every pupil's study profile from their own answers (rasikh-mastery-v1 and
learning signals), draws their focus standards (weekly-focus-v1), compares growth within the
school (similar-start-v1), and suggests where the teacher's attention goes (groups-v1).

Rules this service keeps (each has a test):
- Practice answers plan practice only; comparisons use check results only; nothing here is
  reported evidence (red-team C1).
- No pupil sees another pupil's data; pupils and parents see aggregates only, and only when the
  group is at least the minimum size; percentiles only when a setting turns them on.
- No ranks, leaderboards, ability labels or learning styles. Pupils are listed by id.
- The teacher decides: a teacher-set focus is never replaced; with `profile.teacher_approves_focus`
  nothing reaches pupils before the teacher approves; groups are suggestions.
- Wellbeing: new focus is announced outside quiet hours; practice runs in WS4's capped sessions.
- Deterministic, versioned code with server time (`now`) and idempotent weekly runs.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import one_at_a_time
from app.modules.learner_intelligence import focus as focus_rule
from app.modules.learner_intelligence import groups, growth, mastery, signals
from app.modules.learner_intelligence.models import FocusDraw, MasterySnapshot, Suggestion
from app.modules.learner_intelligence.ports import Directory, StandardsInfo, TeacherEvidence
from app.modules.learning_loop import bands, wellbeing
from app.modules.learning_loop.service import (
    CheckResult,
    EvidenceRow,
    Forbidden,
    LearningLoopService,
    NotFound,
    Refused,
)
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY
from app.modules.policy.resolve import resolve
from app.modules.policy.stamp import effective
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.standards import subjects
from app.modules.standards.provenance import Provenance
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import AUTHORITY_LEVELS, Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
# The learner profile is per subject: every row (snapshot, focus draw, suggestion) carries its
# subject and every read from the loop names it, so maths work never shapes an Arabic profile.
# Callers that name no subject get Arabic, the first loaded subject.
DEFAULT_SUBJECT = "arabic"
LOOKBACK_DAYS = 120  # answers older than this do not shape this week's profile
FORTNIGHT_EPOCH = date(2023, 1, 1)  # a Sunday; fortnights count from here
STUDY_AID_NOTE = ("A study aid from the pupil's own recent work, including practice. It plans "
                  "practice and is never used as reported evidence.")


@dataclass
class LearnerProfileService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    loop: LearningLoopService
    standards: StandardsInfo
    # B7: reported evidence from supervised and oral checks and other streams (optional).
    teacher_evidence: TeacherEvidence | None = None

    # ---- authorisation (invariant 7) -------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _require_staff(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.scope_level is Level.SCHOOL or (m.scope_level is Level.CLASS
                                                 and m.scope_id == class_id):
                return c
        raise Forbidden("not staff for this class")

    def _require_pupil(self, pupil_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise Forbidden("not a pupil in this class")
        return c

    # ---- settings --------------------------------------------------------------------------

    def _bool(self, key: str, chain: ScopeChain) -> bool:
        return self.loop.setting(key, chain) is True

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self.loop.setting(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def min_group(self, chain: ScopeChain) -> int:
        """The minimum comparison group. A school may raise its authority's value, never lower
        it: the result is the larger of the authority's value and the effective value."""
        key = "profile.min_comparison_group"
        loader.load()
        records = self.settings_store.records(key, chain)
        authority = resolve(key, [r for r in records if r.level in AUTHORITY_LEVELS]).value
        full = resolve(key, records).value
        if not isinstance(authority, int) or not isinstance(full, int):
            raise TypeError(f"{key} is not a whole number")
        return max(authority, full)

    def _fingerprint(self, chain: ScopeChain) -> tuple[str, tuple[str, ...]]:
        loader.load()
        keys = [d.key for d in REGISTRY if d.key.startswith(("profile.", "wellbeing."))
                or d.key in ("loop.focus_standards_per_pupil", "loop.band_profile")]
        eff = effective(resolve(k, self.settings_store.records(k, chain)) for k in keys)
        return eff.fingerprint, eff.locally_configured

    def _profile(self, chain: ScopeChain) -> bands.BandProfile:
        return bands.profile(str(self.loop.setting("loop.band_profile", chain)))

    def week_start(self, now: datetime, chain: ScopeChain) -> date:
        """The Sunday that starts the school week (Qatar), or the fortnight when focus refreshes
        fortnightly."""
        local = now.astimezone(wellbeing.SCHOOL_TZ).date()
        start = local - timedelta(days=(local.weekday() + 1) % 7)
        if self.loop.setting("profile.focus_refresh", chain) == "fortnightly":
            if ((start - FORTNIGHT_EPOCH).days // 7) % 2:
                start -= timedelta(days=7)
        return start

    @staticmethod
    def _subject(subject: str) -> str:
        try:
            return subjects.require_loop(subject).code
        except (subjects.UnknownSubject, subjects.NotInLoop) as e:
            raise Refused(str(e)) from None

    # ---- the weekly run --------------------------------------------------------------------

    def refresh_class(self, actor_id: UUID | None, class_id: UUID, now: datetime,
                      subject: str = DEFAULT_SUBJECT) -> dict[str, Any]:
        """Build this week's profiles, focus draws and suggestions for a class. `actor_id` is a
        member of staff, or None for the scheduled job. Idempotent: a pupil already drawn this
        week is left as is. Each subject has its own draws."""
        subject = self._subject(subject)
        c = self._class(class_id) if actor_id is None else self._require_staff(actor_id, class_id)
        chain = self.directory.scope_chain(class_id)
        org = c.organisation_id
        week = self.week_start(now, chain)
        profile = self._profile(chain)
        count = self._int("loop.focus_standards_per_pupil", chain)
        approve_first = self._bool("profile.teacher_approves_focus", chain)
        fingerprint, _ = self._fingerprint(chain)
        notify_at = wellbeing.next_send_time(now, self._int("wellbeing.quiet_hours_start", chain),
                                             self._int("wellbeing.quiet_hours_end", chain))
        one_at_a_time(self.db, f"profile:{org}:{subject}:{week}")
        pupils = sorted(self.directory.pupils_in(class_id), key=str)
        done = set(self.db.scalars(scoped(
            select(FocusDraw.pupil_id).where(FocusDraw.class_id == class_id,
                                             FocusDraw.subject == subject,
                                             FocusDraw.week_start == week,
                                             FocusDraw.method_version == focus_rule.METHOD_VERSION),
            FocusDraw.organisation_id, {org})))
        todo = [p for p in pupils if p not in done]
        evidence = self._evidence(org, todo, now, subject)
        below = self._below_minimum_latest(self.loop.check_results_for(org, todo, subject))
        # A pupil in two classes of one subject has one estimate for the week, not two.
        kept = {(r.pupil_id, r.standard_id) for r in self.db.execute(scoped(
            select(MasterySnapshot.pupil_id, MasterySnapshot.standard_id).where(
                MasterySnapshot.pupil_id.in_(todo), MasterySnapshot.week_start == week,
                MasterySnapshot.method_version == mastery.METHOD_VERSION),
            MasterySnapshot.organisation_id, {org}))}
        statuses: dict[str, int] = {}
        for p in todo:
            ev = evidence.get(p, [])
            est = mastery.estimate(ev, profile, now)
            for m in est:
                if (p, m.standard_id) in kept:
                    continue
                self.db.add(MasterySnapshot(
                    organisation_id=org, pupil_id=p, subject=subject,
                    standard_id=m.standard_id, week_start=week,
                    n=m.n, correct=m.correct, share=m.share, band=m.band, early=m.early,
                    secure=m.secure, review_due=m.review_due, method_version=m.method_version,
                    profile_key=m.profile_key))
            ms = mastery.by_standard(est)
            ids = set(ms) | below.get(p, set())
            prereq = {sid: list(self.standards.prerequisites(sid)) for sid in sorted(ids, key=str)}
            related = ids | {x for xs in prereq.values() for x in xs}
            scored = focus_rule.candidates(
                ms, profile, below_minimum=below.get(p, set()), prerequisites=prereq,
                weights=self.standards.weights(related),
                dependents=self.standards.dependents(related))
            d = focus_rule.draw(p, week, scored, count, signals.read(ev))
            current = self.loop.active_focus(org, p, subject)
            if any(f.set_by == "teacher" for f in current):
                status = "teacher_kept"
            elif approve_first:
                status = "awaiting_teacher"
            else:
                applied = self.loop.apply_rasikh_focus(
                    org, p, subject, [(x.standard_id, x.reason) for x in d.picks],
                    d.method_version, now)
                status = "applied" if applied else "teacher_kept"
            statuses[status] = statuses.get(status, 0) + 1
            self.db.add(FocusDraw(
                organisation_id=org, class_id=class_id, pupil_id=p, subject=subject,
                week_start=week, method_version=d.method_version,
                mastery_version=mastery.METHOD_VERSION,
                signals_version=signals.SIGNALS_VERSION, profile_key=profile.key, seed=d.seed,
                candidates=[_candidate_json(x) for x in d.candidates],
                picks=[_pick_json(x) for x in d.picks], status=status,
                settings_fingerprint=fingerprint, notify_at=notify_at))
        self.db.flush()
        made = self._suggest(c, chain, week, pupils, subject)
        return {"class_id": str(class_id), "subject": subject, "week_start": week.isoformat(),
                "drawn": len(todo), "already_drawn": len(done), "statuses": statuses,
                "suggestions_made": made, "notify_at": notify_at.isoformat()}

    def _evidence(self, org: UUID, pupils: Sequence[UUID], now: datetime, subject: str
                  ) -> dict[UUID, list[mastery.Evidence]]:
        out: dict[UUID, list[mastery.Evidence]] = {}
        rows: list[EvidenceRow] = self.loop.evidence_for(
            org, pupils, now - timedelta(days=LOOKBACK_DAYS), subject)
        for r in rows:
            out.setdefault(r.pupil_id, []).append(mastery.Evidence(
                r.standard_id, r.is_correct, r.at, r.difficulty, r.hints_used, r.rapid_guess,
                r.time_ms, r.tier))
        return out

    @staticmethod
    def _below_minimum_latest(results: Sequence[CheckResult]) -> dict[UUID, set[UUID]]:
        """Standards below the minimum in each pupil's latest finished check."""
        latest: dict[UUID, UUID] = {}
        for r in results:  # oldest first, so the last one seen wins
            latest[r.pupil_id] = r.sitting_id
        out: dict[UUID, set[UUID]] = {}
        for r in results:
            if latest.get(r.pupil_id) == r.sitting_id and r.below_minimum and not r.low_n:
                out.setdefault(r.pupil_id, set()).add(r.standard_id)
        return out

    def _focus_map(self, org: UUID, class_id: UUID, week: date, pupils: Sequence[UUID],
                   subject: str) -> dict[UUID, list[tuple[UUID, str]]]:
        """Each pupil's focus as the teacher should plan for it: the active focus, or the
        suggestion waiting for the teacher's approval."""
        waiting = {d.pupil_id: d for d in self._draws(org, class_id, week, subject)
                   if d.status == "awaiting_teacher"}
        out: dict[UUID, list[tuple[UUID, str]]] = {}
        for p in pupils:
            if p in waiting:
                out[p] = [(UUID(x["standard_id"]), x["reason"]) for x in waiting[p].picks]
            else:
                out[p] = [(f.standard_id, f.reason)
                          for f in self.loop.active_focus(org, p, subject)]
        return out

    def _suggest(self, c: SchoolClass, chain: ScopeChain, week: date,
                 pupils: Sequence[UUID], subject: str) -> int:
        existing = self.db.scalar(scoped(
            select(Suggestion.id).where(Suggestion.class_id == c.id,
                                        Suggestion.subject == subject,
                                        Suggestion.week_start == week),
            Suggestion.organisation_id, {c.organisation_id}).limit(1))
        if existing is not None:
            return 0
        fmap = self._focus_map(c.organisation_id, c.id, week, pupils, subject)
        made = groups.suggest(fmap, len(pupils),
                              small_groups=self._bool("profile.small_groups", chain))
        seq: dict[tuple[str, UUID], int] = {}
        for s in made:
            n = seq[(s.kind, s.standard_id)] = seq.get((s.kind, s.standard_id), -1) + 1
            self.db.add(Suggestion(
                organisation_id=c.organisation_id, class_id=c.id, subject=subject,
                week_start=week, kind=s.kind,
                standard_id=s.standard_id, seq=n, pupils=[str(p) for p in s.pupils],
                outline=s.outline, method_version=s.method_version))
        self.db.flush()
        return len(made)

    def _draws(self, org: UUID, class_id: UUID, week: date, subject: str) -> list[FocusDraw]:
        return list(self.db.scalars(scoped(
            select(FocusDraw).where(FocusDraw.class_id == class_id, FocusDraw.subject == subject,
                                    FocusDraw.week_start == week),
            FocusDraw.organisation_id, {org}).order_by(FocusDraw.pupil_id)))

    # ---- teacher decisions -----------------------------------------------------------------

    def decide_focus(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, week: date,
                     approve: bool, now: datetime, subject: str = DEFAULT_SUBJECT
                     ) -> FocusDraw:
        """Approve or decline a focus suggestion that waits for the teacher. Idempotent."""
        subject = self._subject(subject)
        c = self._require_staff(actor_id, class_id)
        self._require_pupil(pupil_id, class_id)
        d = self.db.scalar(scoped(
            select(FocusDraw).where(FocusDraw.class_id == class_id, FocusDraw.pupil_id == pupil_id,
                                    FocusDraw.subject == subject, FocusDraw.week_start == week),
            FocusDraw.organisation_id, {c.organisation_id}))
        if d is None:
            raise NotFound("focus suggestion")
        if d.status in ("approved", "declined"):
            return d
        if d.status != "awaiting_teacher":
            raise Refused("this suggestion does not wait for approval")
        if approve:
            ok = self.loop.apply_rasikh_focus(
                c.organisation_id, pupil_id, subject,
                [(UUID(x["standard_id"]), x["reason"]) for x in d.picks], d.method_version, now)
            d.status = "approved" if ok else "teacher_kept"
        else:
            d.status = "declined"
        d.decided_by, d.decided_at = actor_id, now
        self.db.flush()
        return d

    def decide_suggestion(self, actor_id: UUID, suggestion_id: UUID, status: str, now: datetime,
                          pupils: Sequence[UUID] | None = None) -> Suggestion:
        """The teacher approves, edits (with a new pupil list) or dismisses a suggestion."""
        s = self.db.get(Suggestion, suggestion_id)
        if s is None:
            raise NotFound("suggestion")
        try:
            c = self._require_staff(actor_id, s.class_id)
        except (Forbidden, NotFound):
            raise NotFound("suggestion") from None
        if status not in ("approved", "edited", "dismissed"):
            raise Refused("approve, edit or dismiss")
        if status == "edited":
            roster = set(self.directory.pupils_in(c.id))
            if not pupils or not set(pupils) <= roster:
                raise Refused("an edited group lists pupils of this class")
            s.pupils = [str(p) for p in sorted(set(pupils), key=str)]
        s.status, s.decided_by, s.decided_at = status, actor_id, now
        self.db.flush()
        return s

    # ---- comparisons -----------------------------------------------------------------------

    def _pool(self, c: SchoolClass, chain: ScopeChain) -> list[UUID]:
        if self.loop.setting("profile.comparison_scope", chain) == "class":
            return list(self.directory.pupils_in(c.id))
        out: set[UUID] = set()
        for k in self.directory.classes(c.organisation_id):
            if k.grade == c.grade:
                out.update(self.directory.pupils_in(k.id))
        return sorted(out, key=str)

    def _track(self, org: UUID, pupil: UUID, subject: str) -> str | None:
        if not subjects.get(subject).tracks:
            return None
        t = self.loop.current_track(org, pupil, subject)
        return t.track if t else None

    def _growth(self, c: SchoolClass, chain: ScopeChain, profile: bands.BandProfile,
                for_pupils: Sequence[UUID], subject: str) -> dict[UUID, growth.Growth]:
        """Growth for `for_pupils`, each compared only within their own track."""
        org = c.organisation_id
        pool = self._pool(c, chain)
        tracks = {p: self._track(org, p, subject) for p in set(pool) | set(for_pupils)}
        results = self.loop.check_results_for(org, sorted(tracks, key=str), subject)
        lv = growth.levels((r.pupil_id, r.sitting_id, r.window_id, r.ended_at, r.share, r.n)
                           for r in results)
        out: dict[UUID, growth.Growth] = {}
        min_group = self.min_group(chain)
        for track in {tracks[p] for p in for_pupils}:
            same = {p: lv.get(p, []) for p in pool if tracks[p] == track}
            for p in for_pupils:
                if tracks[p] == track:
                    same.setdefault(p, lv.get(p, []))
            cmp = growth.compare(same, profile, min_group)
            out.update({p: cmp[p] for p in for_pupils if tracks[p] == track})
        return out

    # ---- views -----------------------------------------------------------------------------

    def pupil_view(self, pupil_id: UUID, class_id: UUID, now: datetime,
                   subject: str = DEFAULT_SUBJECT) -> dict[str, Any]:
        """A pupil's own profile. Nothing about any other pupil, except a group middle."""
        subject = self._subject(subject)
        c = self._require_pupil(pupil_id, class_id)
        return self._own_view(c, pupil_id, "pupil", now, subject)

    def parent_view(self, parent_id: UUID, pupil_id: UUID, class_id: UUID,
                    now: datetime, subject: str = DEFAULT_SUBJECT) -> dict[str, Any]:
        """A parent sees their own child's profile, as the pupil does (parent settings apply)."""
        subject = self._subject(subject)
        c = self._require_pupil(pupil_id, class_id)
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise Forbidden("not this pupil's parent")
        return self._own_view(c, pupil_id, "parent", now, subject)

    def _own_view(self, c: SchoolClass, pupil_id: UUID, audience: str,
                  now: datetime, subject: str) -> dict[str, Any]:
        chain = self.directory.scope_chain(c.id)
        profile = self._profile(chain)
        g = self._growth(c, chain, profile, [pupil_id], subject)[pupil_id]
        pct_key = ("profile.pupils_see_percentile" if audience == "pupil"
                   else "profile.parents_see_percentile")
        marker = self._bool("profile.class_middle_marker", chain)
        _, local = self._fingerprint(chain)
        return {
            "pupil_id": str(pupil_id), "audience": audience, "subject": subject,
            "standards": self._standards(c.organisation_id, pupil_id, profile, subject),
            "focus": self._focus_view(c, pupil_id, subject),
            "growth": {
                "band_start": g.band_start, "band_now": g.band_now, "checks": g.checks,
                "growth": _r(g.growth), "compared_with": g.compared_with,
                "similar_start_middle_growth": _r(g.similar_start_middle_growth),
                "middle_of_group": _r(g.middle_now) if marker else None,
                "level_now": _r(g.level_now),
                "percentile": g.percentile_now if self._bool(pct_key, chain) else None,
                "method_version": g.method_version,
            },
            "note": STUDY_AID_NOTE, "placeholder_note": _placeholder(profile),
            "locally_configured": list(local),
            "teacher_evidence": (self.teacher_evidence.profile_entries(
                c.organisation_id, c.id, pupil_id, subject, audience)
                if self.teacher_evidence is not None else None),
        }

    def _standards(self, org: UUID, pupil_id: UUID, profile: bands.BandProfile, subject: str
                   ) -> list[dict[str, Any]]:
        week = self.db.scalar(scoped(
            select(MasterySnapshot.week_start).where(MasterySnapshot.pupil_id == pupil_id,
                                                     MasterySnapshot.subject == subject),
            MasterySnapshot.organisation_id, {org})
            .order_by(MasterySnapshot.week_start.desc()).limit(1))
        if week is None:
            return []
        rows = self.db.scalars(scoped(
            select(MasterySnapshot).where(MasterySnapshot.pupil_id == pupil_id,
                                          MasterySnapshot.subject == subject,
                                          MasterySnapshot.week_start == week),
            MasterySnapshot.organisation_id, {org}).order_by(MasterySnapshot.standard_id))
        return [{"standard_id": str(r.standard_id), "band": r.band, "based_on_answers": r.n,
                 "early_estimate": r.early, "secure": r.secure, "review_due": r.review_due,
                 "method_version": r.method_version, "profile": r.profile_key,
                 "study_aid": True} for r in rows]

    def _focus_view(self, c: SchoolClass, pupil_id: UUID, subject: str) -> list[dict[str, Any]]:
        """The pupil's active focus with the reason for each. A suggestion still waiting for
        the teacher is not shown (it is not active)."""
        latest = self.db.scalar(scoped(
            select(FocusDraw).where(FocusDraw.pupil_id == pupil_id, FocusDraw.class_id == c.id,
                                    FocusDraw.subject == subject,
                                    FocusDraw.status.in_(("applied", "approved"))),
            FocusDraw.organisation_id, {c.organisation_id})
            .order_by(FocusDraw.week_start.desc()).limit(1))
        why = {x["standard_id"]: x for x in (latest.picks if latest else [])}
        out = []
        for f in self.loop.active_focus(c.organisation_id, pupil_id, subject):
            p = why.get(str(f.standard_id)) if f.set_by == "rasikh" else None
            out.append({"standard_id": str(f.standard_id), "reason": f.reason,
                        "set_by": f.set_by, "practice_kind": p["practice_kind"] if p else None,
                        "explain": p["explain"] if p else {"reason": f.reason},
                        "plan_version": f.plan_version})
        return out

    def class_view(self, actor_id: UUID, class_id: UUID, now: datetime,
                   subject: str = DEFAULT_SUBJECT) -> dict[str, Any]:
        """The teacher's view: each pupil (by id, never ranked) with growth, percentile within
        the group when large enough, focus and reasons; a heatmap of study bands by standard;
        this week's suggestions; and who needs a conversation. One subject at a time."""
        subject = self._subject(subject)
        c = self._require_staff(actor_id, class_id)
        chain = self.directory.scope_chain(class_id)
        org = c.organisation_id
        profile = self._profile(chain)
        week = self.week_start(now, chain)
        pupils = sorted(self.directory.pupils_in(class_id), key=str)
        gs = self._growth(c, chain, profile, pupils, subject)
        draws = {d.pupil_id: d for d in self._draws(org, class_id, week, subject)}
        heat: dict[str, dict[str, int]] = {}
        for r in self.db.scalars(scoped(
                select(MasterySnapshot).where(MasterySnapshot.pupil_id.in_(pupils),
                                              MasterySnapshot.subject == subject,
                                              MasterySnapshot.week_start == week),
                MasterySnapshot.organisation_id, {org})):
            if r.band is not None:
                cell = heat.setdefault(str(r.standard_id), {})
                cell[str(r.band)] = cell.get(str(r.band), 0) + 1
        fmap = self._focus_map(org, class_id, week, pupils, subject)
        rechecks = self._recheck_history(org, pupils, profile, subject)
        talk = set(groups.needs_conversation(rechecks, fmap))
        sugg = self.db.scalars(scoped(
            select(Suggestion).where(Suggestion.class_id == class_id,
                                     Suggestion.subject == subject,
                                     Suggestion.week_start == week),
            Suggestion.organisation_id, {org}).order_by(Suggestion.kind, Suggestion.standard_id,
                                                         Suggestion.seq))
        _, local = self._fingerprint(chain)
        return {
            "class_id": str(class_id), "subject": subject, "week_start": week.isoformat(),
            "min_group": self.min_group(chain),
            "pupils": [{
                "pupil_id": str(p),
                "growth": _r(gs[p].growth), "band_start": gs[p].band_start,
                "band_now": gs[p].band_now, "compared_with": gs[p].compared_with,
                "similar_start_middle_growth": _r(gs[p].similar_start_middle_growth),
                "percentile_now": gs[p].percentile_now,
                "focus": [{"standard_id": str(s), "reason": r} for s, r in fmap[p]],
                "focus_status": draws[p].status if p in draws else None,
                "needs_conversation": p in talk,
            } for p in pupils],
            "heatmap": dict(sorted(heat.items())),
            "suggestions": [{"id": str(s.id), "kind": s.kind, "standard_id": str(s.standard_id),
                             "pupils": s.pupils, "outline": s.outline, "status": s.status,
                             "recheck_after": True} for s in sugg],
            "methods": {"mastery": mastery.METHOD_VERSION, "focus": focus_rule.METHOD_VERSION,
                        "growth": growth.METHOD_VERSION, "groups": groups.METHOD_VERSION,
                        "signals": signals.SIGNALS_VERSION},
            "note": STUDY_AID_NOTE, "placeholder_note": _placeholder(profile),
            "locally_configured": list(local),
            "teacher_evidence": (self.teacher_evidence.class_profile_evidence(
                actor_id, class_id, subject) if self.teacher_evidence is not None else None),
        }

    def _recheck_history(self, org: UUID, pupils: Sequence[UUID], profile: bands.BandProfile,
                         subject: str) -> dict[UUID, dict[UUID, list[bool]]]:
        out: dict[UUID, dict[UUID, list[bool]]] = {}
        for r in self.loop.check_results_for(org, pupils, subject):
            if r.kind != "recheck" or r.band is None:
                continue
            secure = r.band < profile.focus_from_band and not r.low_n
            out.setdefault(r.pupil_id, {}).setdefault(r.standard_id, []).append(secure)
        return out


# ---- helpers ---------------------------------------------------------------------------------

def _r(x: float | None) -> float | None:
    return None if x is None else round(x, 3)


def _placeholder(profile: bands.BandProfile) -> str | None:
    return profile.note if profile.provenance is not Provenance.OFFICIAL else None


def _candidate_json(c: focus_rule.Candidate) -> dict[str, Any]:
    return {"standard_id": str(c.standard_id), "reason": c.reason, "score": c.score,
            "gap": c.gap, "importance": c.importance, "memory": c.memory,
            "unlocks": [str(u) for u in c.unlocks]}


def _pick_json(p: focus_rule.Pick) -> dict[str, Any]:
    return {"standard_id": str(p.standard_id), "reason": p.reason,
            "practice_kind": p.practice_kind.value, "explain": p.explain}
