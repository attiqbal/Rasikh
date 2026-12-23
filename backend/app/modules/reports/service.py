"""Reports service (WS5): period-end snapshots and the views built on them.

Every report reads a snapshot, never live results, so a report can always be explained and its
totals reconcile with the results it was built from. Every call names the acting person and is
authorised by memberships (invariant 7); state changes are idempotent (invariant 6); the clock is
`now`, which the API takes from the server (invariant 5).

Who sees what:
- teacher: their own classes (results, the below-minimum list, catch-up, support plans) and
  their evidence pack. They see it before any leader sees results by teacher.
- school leader and school admin: whole-school views, the self-review pack, the licence and fee
  readiness view; results by teacher only when the setting is on (off by default).
- welfare team and school leader: the welfare-team view and every support plan.
- parent: their own child's report.
- authority roles: nothing here. National and regional figures come from snapshot aggregates
  (WS10), never from these pupil-level views.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from hashlib import sha256
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.contracts.privacy import log_access
from app.modules.learning_loop import bands, readout
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.stamp import LOCAL_STAMP, LOCAL_STAMP_AR, EffectiveSettings, effective
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.reports import aggregate, domains, gains
from app.modules.reports.models import (
    Exclusion,
    PackView,
    SelfReviewNote,
    Snapshot,
    SnapshotCell,
    SnapshotPupil,
    SupportEvent,
    SupportPlan,
)
from app.modules.reports.ports import PeriodInfo, ReportsDirectory, StandardLabel, Standards
from app.modules.standards.provenance import (
    PLACEHOLDER_LABEL,
    PlaceholderInEvidence,
    Provenance,
)
from app.modules.standards.subjects import LOOP_SUBJECTS
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

LEADERS = (Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
WELFARE = (Role.WELFARE_TEAM, Role.SCHOOL_LEADER)
EXCLUSION_REASONS = ("absent_or_ill", "accommodation_not_given", "technical_problem",
                     "new_arrival", "other")
TEACHER_FIRST = timedelta(days=7)  # leaders wait for the teacher, at most this long
ENGAGEMENT_WINDOW = 21  # days: compare practice days in the last 3 weeks with the 3 before
ENGAGEMENT_VERSION = "engagement-v1"
PREVIEW_NOTE = "Placeholder preview: built from placeholder data, not evidence. Never exported."


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    """A request the rules do not allow, with a reason a person can read."""


@dataclass
class ReportsService:
    db: Session
    directory: ReportsDirectory
    settings_store: SettingStore
    standards: Standards

    # ---- authorisation ---------------------------------------------------------------------

    def _ms(self, actor_id: UUID) -> Sequence[Membership]:
        return self.directory.memberships_for(actor_id)

    def _school_role(self, actor_id: UUID, org: UUID, roles: Sequence[Role]) -> bool:
        return any(m.organisation_id == org and m.role in roles and m.scope_level is Level.SCHOOL
                   for m in self._ms(actor_id))

    def _require_school(self, actor_id: UUID, org: UUID, roles: Sequence[Role]) -> None:
        if not self._school_role(actor_id, org, roles):
            raise Forbidden("not allowed for this school")

    def _class(self, class_id: UUID) -> Any:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _teaches(self, actor_id: UUID, class_id: UUID, org: UUID) -> bool:
        """Assigned to the class (WS3 rule: a teacher sees only the classes they teach)."""
        return any(m.organisation_id == org and m.role is Role.TEACHER
                   and m.scope_level is Level.CLASS and m.scope_id == class_id
                   for m in self._ms(actor_id))

    def _require_class_staff(self, actor_id: UUID, class_id: UUID) -> Any:
        """A teacher of the class, or a school leader or admin of its school."""
        c = self._class(class_id)
        if self._teaches(actor_id, class_id, c.organisation_id) or self._school_role(
                actor_id, c.organisation_id, LEADERS):
            return c
        raise Forbidden("not staff for this class")

    # ---- settings --------------------------------------------------------------------------

    def _setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        d = REGISTRY.get(key)
        others = ({d.requires: self.settings_store.records(d.requires, chain)}
                  if d.requires else None)
        return resolve(key, self.settings_store.records(key, chain), others=others).value

    def _effective(self, chain: ScopeChain) -> EffectiveSettings:
        loader.load()
        keys = [d.key for d in REGISTRY if d.key.startswith(("loop.", "wellbeing.", "reports."))]
        return effective(resolve(k, self.settings_store.records(k, chain)) for k in keys)

    # ---- snapshots -------------------------------------------------------------------------

    def _period(self, org: UUID, school_year: int, seq: int, now: datetime, preview: bool
                ) -> PeriodInfo:
        period = next((p for p in self.directory.periods(org, school_year) if p.seq == seq), None)
        if period is None:
            raise NotFound("period")
        if not preview and now.astimezone(readout.SCHOOL_TZ).date() < period.ends_on:
            raise Refused("a period's snapshot is taken once the period has ended")
        return period

    def take_snapshot(self, actor_id: UUID, organisation_id: UUID, *, subject: str,
                      school_year: int, period_seq: int, client_key: str, now: datetime,
                      preview: bool = False) -> Snapshot:
        """Freeze a period's evidence. A reported snapshot is taken once the period has ended;
        a placeholder preview may be taken at any time for demos."""
        self._require_school(actor_id, organisation_id, LEADERS)
        if subject not in LOOP_SUBJECTS:
            raise Refused(f"{subject}: not a Rasikh subject yet")
        found = self.db.scalar(select(Snapshot).where(
            Snapshot.organisation_id == organisation_id, Snapshot.client_key == client_key))
        if found:
            return found
        period = self._period(organisation_id, school_year, period_seq, now, preview)
        classes = self._class_infos(organisation_id)
        sittings = readout.check_sittings(self.db, organisation_id, subject, period.starts_on,
                                          period.ends_on)
        rows = readout.standard_rows(self.db, organisation_id, [s.sitting_id for s in sittings])
        excluded = {e.sitting_id: e.reason for e in self.db.scalars(scoped(
            select(Exclusion).where(Exclusion.withdrawn_at.is_(None)),
            Exclusion.organisation_id, {organisation_id}))}
        pupils = sorted({p for c in classes.values() for p in c.roster}, key=str)
        tracks = readout.current_tracks(self.db, organisation_id, pupils, subject)
        labels = self.standards.labels({r.standard_id for r in rows})
        sel = aggregate.select_rows(
            classes, sittings, rows, excluded, tracks,
            lambda sid: sid in labels and labels[sid].provenance is Provenance.OFFICIAL,
            preview=preview)
        cell_list = aggregate.cells(classes, sel, tracks)
        chain = self.directory.school_chain(organisation_id)
        eff = self._effective(chain)
        org = self.directory.organisation(organisation_id)
        version = (self.db.scalar(select(func.max(Snapshot.version)).where(
            Snapshot.organisation_id == organisation_id, Snapshot.subject == subject,
            Snapshot.school_year == school_year, Snapshot.period_seq == period_seq)) or 0) + 1
        snap = Snapshot(
            organisation_id=organisation_id, client_key=client_key, subject=subject,
            school_year=school_year, period_seq=period_seq, period_name_en=period.name_en,
            period_name_ar=period.name_ar, starts_on=period.starts_on, ends_on=period.ends_on,
            version=version, evidence="placeholder_preview" if preview else "reported",
            method_version=aggregate.METHOD_VERSION, settings=dict(eff.values),
            settings_fingerprint=eff.fingerprint, locally_configured=list(eff.locally_configured),
            profile_keys=sel.profiles,
            school={"region_id": str(org.region_id) if org and org.region_id else None,
                    "curriculum_type": org.curriculum_type if org else None,
                    "school_type": org.school_type.value if org else None,
                    "voucher": org.voucher if org else None},
            integrity=aggregate.school_integrity(sel), created_by=actor_id)
        snap.created_at = now
        self.db.add(snap)
        self.db.flush()
        for c in cell_list:
            self.db.add(SnapshotCell(
                snapshot_id=snap.id, organisation_id=organisation_id, level=c.level,
                tier_scope=c.tier_scope, grade=c.grade, class_id=c.class_id, track=c.track,
                standard_id=c.standard_id, roster=c.roster, sat=c.sat,
                pupils_with_result=c.pupils_with_result, answers=c.answers, correct=c.correct,
                mean_share=c.mean_share, lower=c.lower, upper=c.upper,
                below_minimum=c.below_minimum, below_lower=c.below_lower,
                below_upper=c.below_upper, bands=c.bands, small_group=c.small_group,
                integrity=c.integrity, teacher_ids=[str(t) for t in c.teacher_ids]))
        for u in sel.used:
            r = u.row
            if None in (r.band, r.share, r.lower, r.upper, r.band_best, r.band_worst):
                raise ValueError("a used row always has a band and a range")
            self.db.add(SnapshotPupil(
                snapshot_id=snap.id, organisation_id=organisation_id, class_id=u.class_id,
                grade=u.grade, track=u.track, pupil_id=u.pupil_id, standard_id=r.standard_id,
                sitting_id=r.sitting_id, tier=r.tier, n=r.n, correct=r.correct, share=r.share,
                lower=r.lower, upper=r.upper, band=r.band, band_best=r.band_best,
                band_worst=r.band_worst, below_minimum=r.below_minimum, low_n=r.low_n,
                profile_key=r.profile_key, method_version=r.method_version))
        self.db.flush()
        return snap

    def take_period(self, actor_id: UUID, organisation_id: UUID, *, school_year: int,
                    period_seq: int, client_key: str, now: datetime, preview: bool = False
                    ) -> list[Snapshot]:
        """A snapshot for every subject with a check in the period, so a leader closes a period
        once and not once per subject. Each subject's key comes from the caller's, so a retry
        finds the snapshots already taken."""
        self._require_school(actor_id, organisation_id, LEADERS)
        period = self._period(organisation_id, school_year, period_seq, now, preview)
        sat = [s for s in LOOP_SUBJECTS if readout.check_sittings(
            self.db, organisation_id, s, period.starts_on, period.ends_on)]
        if not sat:
            raise Refused("no pupil took a check in this period")
        return [self.take_snapshot(
            actor_id, organisation_id, subject=s, school_year=school_year,
            period_seq=period_seq, now=now, preview=preview,
            client_key=sha256(f"{client_key}:{s}".encode()).hexdigest()) for s in sat]

    def _class_infos(self, org: UUID) -> dict[UUID, aggregate.ClassInfo]:
        return {c.id: aggregate.ClassInfo(c.id, c.grade, tuple(self.directory.pupils_in(c.id)),
                                          tuple(self.directory.teachers_of(c.id)))
                for c in self.directory.classes(org)}

    def _snapshot(self, snapshot_id: UUID) -> Snapshot:
        s = self.db.get(Snapshot, snapshot_id)
        if s is None:
            raise NotFound("snapshot")
        return s

    def snapshots(self, actor_id: UUID, organisation_id: UUID, subject: str,
                  school_year: int | None = None, *, include_preview: bool = False
                  ) -> list[Snapshot]:
        """The latest version of each period's snapshot, oldest period first."""
        staff = (*LEADERS, Role.TEACHER, Role.WELFARE_TEAM)
        if not any(m.organisation_id == organisation_id and m.role in staff
                   for m in self._ms(actor_id)):
            raise Forbidden("not staff of this school")
        return self._latest(organisation_id, subject, school_year, include_preview)

    def _latest(self, org: UUID, subject: str, school_year: int | None,
                include_preview: bool) -> list[Snapshot]:
        stmt = scoped(select(Snapshot).where(Snapshot.subject == subject),
                      Snapshot.organisation_id, {org})
        if school_year is not None:
            stmt = stmt.where(Snapshot.school_year == school_year)
        if not include_preview:
            stmt = stmt.where(Snapshot.evidence == "reported")
        latest: dict[tuple[int, int], Snapshot] = {}
        for s in self.db.scalars(stmt.order_by(Snapshot.version)):
            latest[(s.school_year, s.period_seq)] = s
        return [latest[k] for k in sorted(latest)]

    def _previous(self, snap: Snapshot) -> Snapshot | None:
        """The latest snapshot of the period before, of the same evidence kind."""
        earlier = [s for s in self._latest(snap.organisation_id, snap.subject, None,
                                           snap.evidence != "reported")
                   if (s.school_year, s.period_seq) < (snap.school_year, snap.period_seq)
                   and s.evidence == snap.evidence]
        return earlier[-1] if earlier else None

    # ---- exclusions ------------------------------------------------------------------------

    def exclude(self, actor_id: UUID, sitting_id: UUID, reason: str, now: datetime
                ) -> Exclusion:
        """Leave a check sitting out of the period's evidence. Leaders and admins only; every
        exclusion is counted, with its reason, in the snapshot's integrity data."""
        owner = readout.sitting_owner(self.db, sitting_id)
        if owner is None:
            raise NotFound("sitting")
        self._require_school(actor_id, owner.organisation_id, LEADERS)
        if reason not in EXCLUSION_REASONS:
            raise Refused(f"reason must be one of {', '.join(EXCLUSION_REASONS)}")
        if owner.kind not in aggregate.PERIOD_KINDS:
            raise Refused("only period checks (diagnostic or check-in) can be excluded")
        found = self.db.scalar(select(Exclusion).where(Exclusion.sitting_id == sitting_id,
                                                       Exclusion.withdrawn_at.is_(None)))
        if found:
            if found.reason != reason:
                raise Refused("already excluded for another reason: withdraw it first")
            return found
        e = Exclusion(organisation_id=owner.organisation_id, sitting_id=sitting_id,
                      pupil_id=owner.pupil_id, reason=reason, excluded_by=actor_id,
                      excluded_at=now)
        self.db.add(e)
        self.db.flush()
        return e

    def withdraw_exclusion(self, actor_id: UUID, exclusion_id: UUID, now: datetime) -> Exclusion:
        e = self.db.get(Exclusion, exclusion_id)
        if e is None:
            raise NotFound("exclusion")
        self._require_school(actor_id, e.organisation_id, LEADERS)
        if e.withdrawn_at is None:
            e.withdrawn_at, e.withdrawn_by = now, actor_id
            self.db.flush()
        return e

    def period_sittings(self, actor_id: UUID, organisation_id: UUID, subject: str,
                        school_year: int, period_seq: int, now: datetime) -> dict[str, Any]:
        """Who sat a period's checks in a subject, with any exclusion, so a leader can leave a
        sitting out before (or after) the period is closed. No results are shown here: an
        exclusion is decided by what happened on the day, never by the score."""
        self._require_school(actor_id, organisation_id, LEADERS)
        if subject not in LOOP_SUBJECTS:
            raise Refused(f"{subject}: not a Rasikh subject yet")
        period = self._period(organisation_id, school_year, period_seq, now, True)
        sittings = readout.check_sittings(self.db, organisation_id, subject, period.starts_on,
                                          period.ends_on, aggregate.PERIOD_KINDS)
        out = {e.sitting_id: e for e in self.db.scalars(scoped(
            select(Exclusion).where(Exclusion.withdrawn_at.is_(None)),
            Exclusion.organisation_id, {organisation_id}))}
        pupils = sorted({s.pupil_id for s in sittings}, key=str)
        names = self.directory.names(organisation_id, pupils)
        classes = {c.id: c.name for c in self.directory.classes(organisation_id)}
        log_access(self.db, viewer_id=actor_id, pupil_ids=pupils, what="ws5.period_sittings",
                   organisation_id=organisation_id)
        rows = [{"sitting_id": str(s.sitting_id), "pupil_id": str(s.pupil_id),
                 "name": names.get(s.pupil_id, ""), "class": classes.get(s.class_id, ""),
                 "kind": s.kind, "status": s.status, "started_at": s.started_at.isoformat(),
                 "exclusion": ({"id": str(out[s.sitting_id].id),
                                "reason": out[s.sitting_id].reason}
                               if s.sitting_id in out else None)} for s in sittings]
        rows.sort(key=lambda r: (str(r["class"]), str(r["name"]), str(r["started_at"])))
        return {"subject": subject, "period": {"seq": period.seq, "name_en": period.name_en,
                                               "name_ar": period.name_ar},
                "sittings": rows}

    # ---- shared pieces ---------------------------------------------------------------------

    def _cells(self, snap: Snapshot, *, level: str, tier_scope: str = "reported",
               class_id: UUID | None = None) -> list[SnapshotCell]:
        stmt = scoped(select(SnapshotCell).where(SnapshotCell.snapshot_id == snap.id,
                                                 SnapshotCell.level == level,
                                                 SnapshotCell.tier_scope == tier_scope),
                      SnapshotCell.organisation_id, {snap.organisation_id})
        if class_id is not None:
            stmt = stmt.where(SnapshotCell.class_id == class_id)
        return list(self.db.scalars(stmt))

    def _pupil_rows(self, snap: Snapshot, class_id: UUID | None = None,
                    pupil_id: UUID | None = None) -> list[SnapshotPupil]:
        stmt = scoped(select(SnapshotPupil).where(SnapshotPupil.snapshot_id == snap.id),
                      SnapshotPupil.organisation_id, {snap.organisation_id})
        if class_id is not None:
            stmt = stmt.where(SnapshotPupil.class_id == class_id)
        if pupil_id is not None:
            stmt = stmt.where(SnapshotPupil.pupil_id == pupil_id)
        return list(self.db.scalars(stmt.order_by(SnapshotPupil.pupil_id,
                                                  SnapshotPupil.standard_id)))

    def _header(self, snap: Snapshot) -> dict[str, Any]:
        preview = snap.evidence != "reported"
        return {
            "snapshot_id": str(snap.id), "version": snap.version, "subject": snap.subject,
            "school_year": snap.school_year, "period": {
                "seq": snap.period_seq, "name_en": snap.period_name_en,
                "name_ar": snap.period_name_ar, "starts_on": snap.starts_on.isoformat(),
                "ends_on": snap.ends_on.isoformat()},
            "evidence": snap.evidence, "method_version": snap.method_version,
            "settings_fingerprint": snap.settings_fingerprint,
            "locally_configured": list(snap.locally_configured),
            "stamp_en": LOCAL_STAMP if snap.locally_configured else None,
            "stamp_ar": LOCAL_STAMP_AR if snap.locally_configured else None,
            "placeholder_note": PREVIEW_NOTE if preview else None,
            "taken_at": snap.created_at.isoformat(),
        }

    def _label(self, labels: dict[UUID, StandardLabel], sid: UUID | None) -> dict[str, Any]:
        if sid is None:
            return {"standard_id": None, "code": "all"}
        lab = labels.get(sid)
        if lab is None:
            return {"standard_id": str(sid), "code": "?"}
        return {"standard_id": str(sid), "code": lab.code, "title_ar": lab.title_ar,
                "title_en": lab.title_en, "text_status": lab.text_status,
                "provenance_note": PLACEHOLDER_LABEL
                if lab.provenance is not Provenance.OFFICIAL else None}

    @staticmethod
    def _figures(c: SnapshotCell) -> dict[str, Any]:
        return {"roster": c.roster, "sat": c.sat, "pupils_with_result": c.pupils_with_result,
                "participation": round(c.sat / c.roster, 3) if c.roster else None,
                "mean_share": c.mean_share, "range": [c.lower, c.upper],
                "below_minimum": c.below_minimum,
                "below_minimum_share_range": [c.below_lower, c.below_upper],
                "bands": c.bands, "small_group": c.small_group}

    def _gain(self, snap: Snapshot, *, class_id: UUID | None = None,
              grade: int | None = None) -> dict[str, Any]:
        prev = self._previous(snap)
        if prev is None:
            return {"method_version": gains.METHOD_VERSION, "note": "no earlier period yet"}

        def rows(s: Snapshot) -> list[gains.PupilResult]:
            return [gains.PupilResult(r.pupil_id, r.standard_id, r.n, r.correct, r.below_minimum)
                    for r in self._pupil_rows(s)
                    if (class_id is None or r.class_id == class_id)
                    and (grade is None or r.grade == grade)]

        # Pupils are matched on themselves, so a pupil who changed class is followed by pupil.
        after = rows(snap)
        wanted = {r.pupil_id for r in after}
        before = [r for r in (gains.PupilResult(p.pupil_id, p.standard_id, p.n, p.correct,
                                                p.below_minimum) for p in self._pupil_rows(prev))
                  if r.pupil_id in wanted]
        g = gains.gain(before, after)
        return {"method_version": g.method_version, "since": {
                    "school_year": prev.school_year, "period_seq": prev.period_seq,
                    "name_en": prev.period_name_en, "name_ar": prev.period_name_ar},
                "matched_pupils": g.matched, "common_standards": g.common_standards,
                "mean_gain": g.mean_gain, "range": [g.lower, g.upper],
                "started_below_minimum": g.started_below,
                "adjusted_gain_for_those_below": g.below_adjusted_gain,
                "adjusted_range": [g.below_lower, g.below_upper],
                "reliability_estimate": g.reliability, "note": g.note,
                "comparison_note": "No comparison group yet: read the gain with its range, and "
                                   "the below-minimum gain after the regression adjustment."}

    def _support_loop(self, org: UUID, pupil_rows: Sequence[SnapshotPupil],
                      snap: Snapshot) -> dict[str, Any]:
        """Below-minimum pupils from the period check, and how far the catch-up loop has got:
        focus standards set and met, re-checks taken."""
        below: dict[UUID, set[UUID]] = defaultdict(set)
        for r in pupil_rows:
            if r.below_minimum:
                below[r.pupil_id].add(r.standard_id)
        pupils = sorted(below, key=str)
        focus = readout.focus(self.db, org, pupils)
        rechecks = readout.check_sittings(self.db, org, snap.subject, snap.starts_on,
                                          snap.ends_on, kinds=("recheck",))
        rechecked = {s.pupil_id for s in rechecks if s.status != "in_progress"}
        met = {(f.pupil_id, f.standard_id) for f in focus if f.status == "met"}
        in_focus = {(f.pupil_id, f.standard_id) for f in focus}
        return {
            "pupils_below_minimum": len(pupils),
            "standards_below_minimum": sum(len(v) for v in below.values()),
            "with_catch_up_focus": sum(1 for p in pupils
                                       if any((p, s) in in_focus for s in below[p])),
            "rechecked": sum(1 for p in pupils if p in rechecked),
            "standards_met_at_recheck": sum(1 for p in pupils for s in below[p] if (p, s) in met),
            "note": "Re-check results are the support loop's own outcome; pupils picked for a "
                    "low score tend to score higher next time anyway, so read this as follow-up, "
                    "not as proof that catch-up worked.",
            "_below": below,
        }

    # ---- teacher: class report and evidence pack -------------------------------------------

    def class_report(self, actor_id: UUID, class_id: UUID, snapshot_id: UUID, now: datetime
                     ) -> dict[str, Any]:
        c = self._require_class_staff(actor_id, class_id)
        snap = self._snapshot(snapshot_id)
        if snap.organisation_id != c.organisation_id:
            raise NotFound("snapshot")
        if self._teaches(actor_id, class_id, c.organisation_id):
            self._seen(snap, actor_id, class_id, now)
        cells = self._cells(snap, level="class", class_id=class_id)
        rows = self._pupil_rows(snap, class_id=class_id)
        labels = self.standards.labels({x.standard_id for x in cells if x.standard_id}
                                       | {r.standard_id for r in rows})
        names = self.directory.names(c.organisation_id, {r.pupil_id for r in rows})
        whole = next((x for x in cells if x.standard_id is None), None)
        loop = self._support_loop(c.organisation_id, rows, snap)
        below = loop.pop("_below")
        plans = {p: ps[0] for p, ps in self._open_plans(
            c.organisation_id, list(below), snap.subject).items()}
        return {
            **self._header(snap), "class_id": str(class_id), "class_name": c.name,
            "grade": c.grade,
            "whole_class": self._figures(whole) if whole else None,
            "integrity": whole.integrity if whole else {},
            "by_standard": [{**self._label(labels, x.standard_id), **self._figures(x)}
                            for x in sorted((x for x in cells if x.standard_id),
                                            key=lambda x: self._label(labels, x.standard_id)
                                            ["code"])],
            "progress": self._gain(snap, class_id=class_id),
            # Pupils listed by name, never ranked: alphabetical, with the standards they are
            # below the minimum on, so the teacher can plan catch-up.
            "below_minimum": [
                {"pupil_id": str(p), "name": names.get(p, ""),
                 "standards": sorted(self._label(labels, s)["code"] for s in below[p]),
                 "support_level": plans[p].level if p in plans else None}
                for p in sorted(below, key=lambda p: (names.get(p, ""), str(p)))],
            "support_loop": loop,
        }

    def _seen(self, snap: Snapshot, teacher_id: UUID, class_id: UUID, now: datetime) -> None:
        if self.db.scalar(select(PackView.id).where(PackView.snapshot_id == snap.id,
                                                    PackView.teacher_id == teacher_id,
                                                    PackView.class_id == class_id)) is None:
            self.db.add(PackView(snapshot_id=snap.id, organisation_id=snap.organisation_id,
                                 teacher_id=teacher_id, class_id=class_id, first_seen_at=now))
            self.db.flush()

    def _require_exportable(self, snap: Snapshot) -> None:
        """Placeholder content never appears in an export (done-when, WS5)."""
        if snap.evidence != "reported":
            raise PlaceholderInEvidence("a placeholder preview is never exported")
        rows = self.db.scalars(select(SnapshotPupil.standard_id).where(
            SnapshotPupil.snapshot_id == snap.id).distinct())
        labels = self.standards.labels(rows)
        for lab in labels.values():
            if lab.provenance is not Provenance.OFFICIAL:
                raise PlaceholderInEvidence(f"{lab.code} is {lab.provenance.value}")
        for key in snap.profile_keys:
            if key not in bands.PROFILES or bands.PROFILES[key].provenance \
                    is not Provenance.OFFICIAL:
                raise PlaceholderInEvidence(f"band profile {key} is not official")

    def evidence_pack(self, actor_id: UUID, class_id: UUID, snapshot_id: UUID, now: datetime
                      ) -> dict[str, Any]:
        """The teacher evidence pack: class figures only, no pupil names, for a licence portfolio
        or a leader conversation. Labelled by class (licence areas once confirmed)."""
        report = self.class_report(actor_id, class_id, snapshot_id, now)
        snap = self._snapshot(snapshot_id)
        self._require_exportable(snap)
        rm = domains.load()
        return {k: v for k, v in report.items() if k != "below_minimum"} | {
            "pupils_below_minimum": len(report["below_minimum"]),
            "licence_areas": None if not rm.licence_areas_confirmed else [],
            "licence_note": rm.licence_note}

    def evidence_pack_rows(self, actor_id: UUID, class_id: UUID, snapshot_id: UUID,
                           now: datetime) -> list[dict[str, Any]]:
        """Rows for the class CSV: one per pupil and standard, the teacher's own class only."""
        c = self._require_class_staff(actor_id, class_id)
        snap = self._snapshot(snapshot_id)
        if snap.organisation_id != c.organisation_id:
            raise NotFound("snapshot")
        self._require_exportable(snap)
        rows = self._pupil_rows(snap, class_id=class_id)
        labels = self.standards.labels({r.standard_id for r in rows})
        names = self.directory.names(c.organisation_id, {r.pupil_id for r in rows})
        out = [{"pupil": names.get(r.pupil_id, ""), "standard": labels[r.standard_id].code,
                "band": r.band, "band_range": f"{r.band_best}-{r.band_worst}",
                "answers_scored": r.n, "correct": r.correct,
                "below_minimum": "yes" if r.below_minimum else "no",
                "too_few_answers": "yes" if r.low_n else "no",
                "profile": r.profile_key, "method": r.method_version}
               for r in rows]
        return sorted(out, key=lambda d: (str(d["pupil"]), str(d["standard"])))

    # ---- leaders ---------------------------------------------------------------------------

    def leader_summary(self, actor_id: UUID, organisation_id: UUID, subject: str,
                       school_year: int, *, include_preview: bool = False) -> dict[str, Any]:
        self._require_school(actor_id, organisation_id, LEADERS)
        periods_out = []
        for snap in self._latest(organisation_id, subject, school_year, include_preview):
            school = self._cells(snap, level="school")
            grades = self._cells(snap, level="grade")
            labels = self.standards.labels({x.standard_id for x in grades if x.standard_id})
            by_grade = []
            for g in sorted({x.grade for x in grades if x.grade is not None}):
                gc = [x for x in grades if x.grade == g]
                whole = next(x for x in gc if x.standard_id is None and x.track is None)
                stds = [x for x in gc if x.standard_id and x.track is None]
                fw = {labels[x.standard_id].framework_code for x in stds
                      if x.standard_id in labels}
                total = sum(self.standards.count_for_grade(f, g) for f in fw)
                by_grade.append({
                    "grade": g, **self._figures(whole),
                    "coverage": {"standards_with_results": len(stds), "standards_in_grade": total},
                    "tracks": [{"track": x.track, **self._figures(x)} for x in gc
                               if x.standard_id is None and x.track is not None],
                    "by_standard": [{**self._label(labels, x.standard_id), **self._figures(x)}
                                    for x in sorted(stds, key=lambda x: self._label(
                                        labels, x.standard_id)["code"])],
                    "progress": self._gain(snap, grade=g)})
            whole_school = school[0] if school else None
            loop = self._support_loop(organisation_id, self._pupil_rows(snap), snap)
            loop.pop("_below")
            periods_out.append({
                **self._header(snap),
                "school": self._figures(whole_school) if whole_school else None,
                "integrity": snap.integrity, "grades": by_grade, "support_loop": loop,
                "progress": self._gain(snap)})
        return {"organisation_id": str(organisation_id), "subject": subject,
                "school_year": school_year, "periods": periods_out,
                "support_plans": self._plan_counts(organisation_id)}

    def readiness_view(self, actor_id: UUID, organisation_id: UUID, school_year: int
                       ) -> dict[str, Any]:
        """Licence and fee readiness: compulsory-subject results over successive periods,
        mapped to rating criterion 3.2. Unofficial, mapped by Rasikh; never a predicted rating."""
        self._require_school(actor_id, organisation_id, LEADERS)
        chain = self.directory.school_chain(organisation_id)
        if self._setting("reports.licence_readiness_view", chain) is not True:
            raise Refused("this school has switched the readiness view off")
        rm = domains.load()
        subjects = []
        for s in rm.subjects:
            if not s.in_rasikh:
                subjects.append({"code": s.code, "name_en": s.name_en, "name_ar": s.name_ar,
                                 "in_rasikh": False, "periods": []})
                continue
            series = []
            for snap in self._latest(organisation_id, s.code, None, False):
                if snap.school_year > school_year:
                    continue
                cell = next(iter(self._cells(snap, level="school")), None)
                series.append({**self._header(snap),
                               "school": self._figures(cell) if cell else None,
                               "progress": self._gain(snap)})
            subjects.append({"code": s.code, "name_en": s.name_en, "name_ar": s.name_ar,
                             "in_rasikh": True, "periods": series})
        crit = rm.criterion("3.2")
        return {"label_en": rm.label_en, "label_ar": rm.label_ar, "map_version": rm.version,
                "source": rm.source_url, "criterion": crit.code if crit else None,
                "criterion_en": crit.en if crit else None,
                "criterion_ar": crit.ar if crit else None, "subjects": subjects,
                "note": "Rasikh does not predict ratings, licence decisions or fee decisions."}

    def teacher_results(self, actor_id: UUID, organisation_id: UUID, snapshot_id: UUID,
                        now: datetime) -> dict[str, Any]:
        """Results by teacher for leaders, off by default (red-team H3). Rows are in name
        order, never sorted by result and never numbered as a rank."""
        self._require_school(actor_id, organisation_id, (Role.SCHOOL_LEADER,))
        chain = self.directory.school_chain(organisation_id)
        if self._setting("reports.leaders_see_teacher_results", chain) is not True:
            raise Refused("results by teacher are off for this school")
        min_n = _int(self._setting("reports.teacher_results_min_pupils", chain))
        snap = self._snapshot(snapshot_id)
        if snap.organisation_id != organisation_id:
            raise NotFound("snapshot")
        if snap.evidence != "reported":
            raise Refused("results by teacher are never shown from a placeholder preview")
        class_cells = [x for x in self._cells(snap, level="class") if x.standard_id is None]
        rows = self._pupil_rows(snap)
        by_teacher: dict[UUID, list[SnapshotCell]] = defaultdict(list)
        for x in class_cells:
            for tid in x.teacher_ids:
                by_teacher[UUID(tid)].append(x)
        seen = {(v.teacher_id) for v in self.db.scalars(select(PackView).where(
            PackView.snapshot_id == snap.id))}
        waited = now >= snap.created_at + TEACHER_FIRST
        names = self.directory.names(organisation_id, by_teacher)
        out = []
        for t in sorted(by_teacher, key=lambda t: (names.get(t, ""), str(t))):
            cls = by_teacher[t]
            ids = {x.class_id for x in cls}
            pupils = {r.pupil_id for r in rows if r.class_id in ids}
            entry: dict[str, Any] = {"teacher_id": str(t), "name": names.get(t, ""),
                                     "classes": len(cls)}
            if t not in seen and not waited:
                entry["status"] = "waiting_for_teacher"
            elif len(pupils) < min_n:
                entry["status"] = "too_few_pupils"
            else:
                agg = aggregate._cell("class", "reported", None, None, None, None,
                                      sum(x.roster for x in cls), sum(x.sat for x in cls),
                                      [_used(r) for r in rows if r.class_id in ids], None)
                entry |= {"status": "shown", **{k: v for k, v in {
                    "roster": agg.roster, "sat": agg.sat,
                    "pupils_with_result": agg.pupils_with_result, "mean_share": agg.mean_share,
                    "range": [agg.lower, agg.upper], "below_minimum": agg.below_minimum,
                    "below_minimum_share_range": [agg.below_lower, agg.below_upper],
                    "integrity": [x.integrity for x in cls]}.items()}}
            out.append(entry)
        return {**self._header(snap), "minimum_pupils": min_n, "teachers": out,
                "note": "Results depend on who is in a class. Read them with their ranges and "
                        "context; they are never a ranking. Each teacher sees their own pack "
                        "first."}

    # ---- self-review -----------------------------------------------------------------------

    def self_review_pack(self, actor_id: UUID, organisation_id: UUID, school_year: int,
                         subject: str = "arabic") -> dict[str, Any]:
        """Evidence Rasikh holds, laid out against each rating criterion, with the school's own
        judgement and improvement actions. Rasikh never writes or predicts a judgement."""
        self._require_school(actor_id, organisation_id, LEADERS)
        rm = domains.load()
        summary = self.leader_summary(actor_id, organisation_id, subject, school_year)
        chain = self.directory.school_chain(organisation_id)
        parent_on = self._setting("reports.parent_report", chain) == "each_period"
        notes = {n.criterion: n for n in self.db.scalars(scoped(
            select(SelfReviewNote).where(SelfReviewNote.school_year == school_year),
            SelfReviewNote.organisation_id, {organisation_id}))}
        periods = summary["periods"]
        evidence: dict[str, Any] = {
            "coverage": [{"period": p["period"]["name_en"],
                          "grades": [{"grade": g["grade"], **g["coverage"]} for g in p["grades"]]}
                         for p in periods],
            "attainment_over_periods": [{"period": p["period"]["name_en"],
                                         "school": p["school"]} for p in periods],
            "progress": [{"period": p["period"]["name_en"], **p["progress"]} for p in periods],
            "support_loop": {"by_period": [{"period": p["period"]["name_en"],
                                            **p["support_loop"]} for p in periods],
                             "support_plans": summary["support_plans"]},
            "parent_reports": {"setting": "each_period" if parent_on else "off",
                               "periods_with_reports": len(periods) if parent_on else 0},
            "self_review_actions": {"criteria_with_actions": sum(
                1 for n in notes.values() if n.actions.strip())},
        }
        out_domains = []
        for d in rm.domains:
            crits = []
            for c in d.criteria:
                n = notes.get(c.code)
                crits.append({"code": c.code, "en": c.en, "ar": c.ar,
                              "rasikh_evidence": {k: evidence[k] for k in c.evidence},
                              "no_rasikh_evidence": not c.evidence,
                              "judgement": n.judgement if n else "",
                              "actions": n.actions if n else "",
                              "revision": n.revision if n else 0})
            out_domains.append({"code": d.code, "name_en": d.name_en, "name_ar": d.name_ar,
                                "criteria": crits})
        return {"label_en": rm.label_en, "label_ar": rm.label_ar, "map_version": rm.version,
                "translation_status": rm.translation_status, "source": rm.source_url,
                "school_year": school_year, "subject": subject, "domains": out_domains}

    def save_self_review(self, actor_id: UUID, organisation_id: UUID, school_year: int,
                         criterion: str, *, judgement: str, actions: str, revision: int,
                         now: datetime) -> SelfReviewNote:
        """Save the school's own words. `revision` is the one the writer started from, so two
        leaders editing at once cannot overwrite each other silently."""
        self._require_school(actor_id, organisation_id, (Role.SCHOOL_LEADER,))
        if domains.load().criterion(criterion) is None:
            raise NotFound("criterion")
        judgement, actions = judgement.strip(), actions.strip()
        if len(judgement) > 2000 or len(actions) > 2000:
            raise Refused("at most 2,000 characters each")
        n = self.db.scalar(scoped(select(SelfReviewNote).where(
            SelfReviewNote.school_year == school_year, SelfReviewNote.criterion == criterion),
            SelfReviewNote.organisation_id, {organisation_id}))
        if n is None:
            if revision != 0:
                raise Refused("someone else changed this note: reload it")
            n = SelfReviewNote(organisation_id=organisation_id, school_year=school_year,
                               criterion=criterion, judgement=judgement, actions=actions,
                               updated_by=actor_id, updated_at=now, revision=1)
            self.db.add(n)
        elif (n.judgement, n.actions) == (judgement, actions):
            return n  # idempotent
        elif n.revision != revision:
            raise Refused("someone else changed this note: reload it")
        else:
            n.judgement, n.actions, n.updated_by, n.updated_at = judgement, actions, actor_id, now
            n.revision += 1
        self.db.flush()
        return n

    # ---- support plans (tiered support, Finland) -------------------------------------------

    def _open_plans(self, org: UUID, pupils: Sequence[UUID], subject: str | None = None
                    ) -> dict[UUID, list[SupportPlan]]:
        """Each pupil's open plans, at most one per subject, in subject order."""
        if not pupils:
            return {}
        stmt = select(SupportPlan).where(SupportPlan.pupil_id.in_(list(pupils)),
                                         SupportPlan.status == "open")
        if subject is not None:
            stmt = stmt.where(SupportPlan.subject == subject)
        out: dict[UUID, list[SupportPlan]] = defaultdict(list)
        for p in self.db.scalars(scoped(stmt.order_by(SupportPlan.subject),
                                        SupportPlan.organisation_id, {org})):
            out[p.pupil_id].append(p)
        return dict(out)

    def _plan_counts(self, org: UUID) -> dict[str, int]:
        rows = self.db.execute(scoped(
            select(SupportPlan.level, func.count()).where(SupportPlan.status == "open")
            .group_by(SupportPlan.level), SupportPlan.organisation_id, {org})).all()
        counts = {f"level_{lvl}": n for lvl, n in rows}
        return {f"level_{i}": counts.get(f"level_{i}", 0) for i in (1, 2, 3)}

    def _may_set_level(self, actor_id: UUID, class_id: UUID, org: UUID, level: int) -> bool:
        if self._school_role(actor_id, org, WELFARE):
            return True
        return level == 1 and self._teaches(actor_id, class_id, org)

    def _event(self, plan: SupportPlan, kind: str, actor_id: UUID, now: datetime,
               **detail: Any) -> None:
        seq = (self.db.scalar(select(func.max(SupportEvent.seq)).where(
            SupportEvent.plan_id == plan.id)) or 0) + 1
        self.db.add(SupportEvent(plan_id=plan.id, organisation_id=plan.organisation_id, seq=seq,
                                 kind=kind, detail=detail, actor_id=actor_id, at=now))
        self.db.flush()

    def open_plan(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, *, subject: str,
                  level: int, standard_ids: Sequence[UUID], actions: str, review_on: date,
                  client_key: str, now: datetime) -> SupportPlan:
        """Open a support plan. A class teacher may open level 1 (help in class); levels 2 and 3
        need the welfare team or a school leader."""
        c = self._class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("pupil")
        if level not in (1, 2, 3):
            raise Refused("level is 1, 2 or 3")
        if not self._may_set_level(actor_id, class_id, c.organisation_id, level):
            raise Forbidden("levels 2 and 3 are set by the welfare team or a school leader")
        found = self.db.scalar(select(SupportPlan).where(
            SupportPlan.organisation_id == c.organisation_id, SupportPlan.pupil_id == pupil_id,
            SupportPlan.client_key == client_key))
        if found:
            return found
        actions = actions.strip()
        if not actions or len(actions) > 500:
            raise Refused("describe the learning actions in 1 to 500 characters")
        if review_on <= now.astimezone(readout.SCHOOL_TZ).date():
            raise Refused("the review date must be in the future")
        if self._open_plans(c.organisation_id, [pupil_id], subject):
            raise Refused("this pupil already has an open plan in this subject: change it instead")
        p = SupportPlan(organisation_id=c.organisation_id, pupil_id=pupil_id, class_id=class_id,
                        subject=subject, level=level,
                        standard_ids=[str(s) for s in standard_ids], actions=actions,
                        review_on=review_on, client_key=client_key, created_by=actor_id,
                        created_at=now, updated_at=now)
        self.db.add(p)
        self.db.flush()
        self._event(p, "opened", actor_id, now, level=level)
        self.db.flush()
        return p

    def _plan(self, plan_id: UUID) -> SupportPlan:
        p = self.db.get(SupportPlan, plan_id)
        if p is None:
            raise NotFound("plan")
        return p

    def change_level(self, actor_id: UUID, plan_id: UUID, level: int, now: datetime
                     ) -> SupportPlan:
        p = self._plan(plan_id)
        if p.status != "open":
            raise Refused("the plan is closed")
        if level not in (1, 2, 3):
            raise Refused("level is 1, 2 or 3")
        if not self._may_set_level(actor_id, p.class_id, p.organisation_id, max(level, p.level)):
            raise Forbidden("levels 2 and 3 are set by the welfare team or a school leader")
        if p.level != level:
            self._event(p, "level_changed", actor_id, now, old=p.level, new=level)
            p.level, p.updated_at = level, now
            if level >= 2:
                p.parent_agreed_on = None  # a new individual plan is agreed with the parents
            self.db.flush()
        return p

    def review_plan(self, actor_id: UUID, plan_id: UUID, *, actions: str, review_on: date,
                    now: datetime) -> SupportPlan:
        p = self._plan(plan_id)
        if not self._may_set_level(actor_id, p.class_id, p.organisation_id, p.level):
            raise Forbidden("not allowed to change this plan")
        if p.status != "open":
            raise Refused("the plan is closed")
        actions = actions.strip()
        if not actions or len(actions) > 500:
            raise Refused("describe the learning actions in 1 to 500 characters")
        if (p.actions, p.review_on) == (actions, review_on):
            return p
        if review_on <= now.astimezone(readout.SCHOOL_TZ).date():
            raise Refused("the review date must be in the future")
        self._event(p, "reviewed", actor_id, now, review_on=review_on.isoformat())
        p.actions, p.review_on, p.updated_at = actions, review_on, now
        self.db.flush()
        return p

    def record_parent_agreement(self, actor_id: UUID, plan_id: UUID, agreed_on: date,
                                now: datetime) -> SupportPlan:
        p = self._plan(plan_id)
        if not self._school_role(actor_id, p.organisation_id, WELFARE):
            raise Forbidden("the welfare team or a school leader records parent agreement")
        if p.level < 2:
            raise Refused("parent agreement is recorded for individual plans (level 2 or 3)")
        if p.parent_agreed_on != agreed_on:
            p.parent_agreed_on, p.updated_at = agreed_on, now
            self._event(p, "parent_agreed", actor_id, now, on=agreed_on.isoformat())
            self.db.flush()
        return p

    def close_plan(self, actor_id: UUID, plan_id: UUID, reason: str, now: datetime
                   ) -> SupportPlan:
        p = self._plan(plan_id)
        if not self._may_set_level(actor_id, p.class_id, p.organisation_id, p.level):
            raise Forbidden("not allowed to close this plan")
        if reason not in ("met", "moved_school", "escalated", "other"):
            raise Refused("reason is met, moved_school, escalated or other")
        if p.status == "open":
            p.status, p.closed_reason, p.closed_at, p.updated_at = "closed", reason, now, now
            self._event(p, "closed", actor_id, now, reason=reason)
            self.db.flush()
        return p

    def plans_for_class(self, actor_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        c = self._class(class_id)
        if not (self._teaches(actor_id, class_id, c.organisation_id)
                or self._school_role(actor_id, c.organisation_id, WELFARE)):
            raise Forbidden("not staff for this class")
        roster = list(self.directory.pupils_in(class_id))
        plans = self._open_plans(c.organisation_id, roster)
        names = self.directory.names(c.organisation_id, plans)
        welfare = self._school_role(actor_id, c.organisation_id, WELFARE)
        return [_plan_view(plan, names.get(p, "")) | {"can_change": welfare or plan.level == 1,
                                                      "is_welfare": welfare}
                for p in sorted(plans, key=lambda p: (names.get(p, ""), str(p)))
                for plan in plans[p]]

    def plan_history(self, actor_id: UUID, plan_id: UUID) -> list[dict[str, Any]]:
        p = self._plan(plan_id)
        if not self._school_role(actor_id, p.organisation_id, WELFARE):
            raise Forbidden("the welfare team or a school leader")
        evs = self.db.scalars(select(SupportEvent).where(SupportEvent.plan_id == p.id)
                              .order_by(SupportEvent.seq))
        rows = list(evs)
        names = self.directory.names(p.organisation_id, {e.actor_id for e in rows})
        return [{"kind": e.kind, "detail": e.detail, "by": str(e.actor_id),
                 "by_name": names.get(e.actor_id, ""), "at": e.at.isoformat()} for e in rows]

    # ---- welfare team (Finland) ------------------------------------------------------------

    def welfare_view(self, actor_id: UUID, organisation_id: UUID, now: datetime
                     ) -> dict[str, Any]:
        """For the school's own welfare team only: pupils on individual plans, plans due for
        review, and pupils whose practice has stopped or fallen. Practice here is a support
        signal, never evidence; nothing here leaves the school."""
        self._require_school(actor_id, organisation_id, WELFARE)
        chain = self.directory.school_chain(organisation_id)
        quiet_days = _int(self._setting("reports.welfare_no_practice_days", chain))
        today = now.astimezone(readout.SCHOOL_TZ).date()
        classes = {c.id: c for c in self.directory.classes(organisation_id)}
        pupil_class: dict[UUID, UUID] = {}
        for cid in sorted(classes, key=str):
            for p in self.directory.pupils_in(cid):
                pupil_class.setdefault(p, cid)
        pupils = sorted(pupil_class, key=str)
        plans = self._open_plans(organisation_id, pupils)
        since = now - timedelta(days=max(2 * ENGAGEMENT_WINDOW, quiet_days))
        days = readout.practice_days(self.db, organisation_id, pupils, since)
        names = self.directory.names(organisation_id, pupils)
        recent_from = today - timedelta(days=ENGAGEMENT_WINDOW)
        prior_from = today - timedelta(days=2 * ENGAGEMENT_WINDOW)
        no_practice, falling = [], []
        for p in pupils:
            ds = days.get(p, [])
            last = ds[-1] if ds else None
            if last is None or (today - last).days >= quiet_days:
                no_practice.append(p)
                continue
            recent = sum(1 for d in ds if d > recent_from)
            prior = sum(1 for d in ds if prior_from < d <= recent_from)
            if prior >= 3 and recent * 2 < prior:
                falling.append(p)

        def who(p: UUID) -> dict[str, Any]:
            c = classes.get(pupil_class[p])
            return {"pupil_id": str(p), "name": names.get(p, ""),
                    "class": c.name if c else "",
                    "plan_level": max((x.level for x in plans.get(p, ())), default=None)}

        def by_name(ps: Sequence[UUID]) -> list[UUID]:
            return sorted(ps, key=lambda p: (names.get(p, ""), str(p)))

        checkin = self._setting("wellbeing.checkin_enabled", chain)
        return {
            "individual_plans": [who(p) | _plan_view(x, names.get(p, ""))
                                 | {"can_change": True, "is_welfare": True}
                                 for p in by_name(list(plans)) for x in plans[p]
                                 if x.level >= 2],
            "reviews_due": [who(p) | _plan_view(x, names.get(p, ""))
                            | {"can_change": True, "is_welfare": True}
                            for p in by_name(list(plans)) for x in plans[p]
                            if x.review_on <= today],
            "class_plans": [who(p) | _plan_view(x, names.get(p, ""))
                            | {"can_change": True, "is_welfare": True}
                            for p in by_name(list(plans)) for x in plans[p] if x.level == 1],
            # So the team can open an individual plan itself: a teacher may open level 1 only.
            "pupils": [{"pupil_id": str(p), "name": names.get(p, ""),
                        "class_id": str(pupil_class[p]), "class": classes[pupil_class[p]].name}
                       for p in by_name(pupils)],
            "no_practice_for_days": quiet_days,
            "no_recent_practice": [who(p) for p in by_name(no_practice)],
            "practice_falling": [who(p) for p in by_name(falling)],
            "engagement_method": ENGAGEMENT_VERSION,
            "wellbeing_checkin": {"enabled": bool(checkin), "built": False,
                                  "note": "The optional wellbeing check-in is not built yet; it "
                                          "needs the authority's permission and stays in the "
                                          "school."},
            "note": "For the school's welfare team only. Practice is a support signal here, "
                    "never evidence, and nothing on this page leaves the school.",
        }

    # ---- parents ---------------------------------------------------------------------------

    def parent_reports(self, actor_id: UUID, pupil_id: UUID) -> list[dict[str, Any]]:
        """The reported periods a parent can open for their own child, newest first. Only
        snapshots that hold the child's results, and only if the school sends parent reports."""
        if pupil_id not in set(self.directory.children_of(actor_id)):
            raise Forbidden("not this pupil's parent")
        ids = set(self.db.scalars(select(SnapshotPupil.snapshot_id).where(
            SnapshotPupil.pupil_id == pupil_id).distinct()))
        snaps = [s for s in (self.db.get(Snapshot, i) for i in ids)
                 if s is not None and s.evidence == "reported"]
        latest: dict[tuple[UUID, str, int, int], Snapshot] = {}
        for s in sorted(snaps, key=lambda s: s.version):
            latest[(s.organisation_id, s.subject, s.school_year, s.period_seq)] = s
        out = []
        for s in latest.values():
            if self._setting("reports.parent_report",
                             self.directory.school_chain(s.organisation_id)) != "each_period":
                continue
            out.append(self._header(s))
        return sorted(out, key=lambda h: (h["school_year"], h["period"]["seq"]), reverse=True)

    def parent_report(self, actor_id: UUID, pupil_id: UUID, snapshot_id: UUID
                      ) -> dict[str, Any]:
        """A parent's report on their own child for a period, in the school's languages. Bands
        against the standards, never a rank, a percentile or a comparison with other pupils."""
        snap = self._snapshot(snapshot_id)
        if snap.evidence != "reported":
            raise Refused("parents never get a report built from placeholder data")
        org = snap.organisation_id
        is_parent = pupil_id in set(self.directory.children_of(actor_id))
        rows = self._pupil_rows(snap, pupil_id=pupil_id)
        staff = bool(rows) and (self._teaches(actor_id, rows[0].class_id, org)
                                or self._school_role(actor_id, org, LEADERS))
        if not (is_parent or staff):
            raise Forbidden("not this pupil's parent or teacher")
        chain = self.directory.school_chain(org)
        if self._setting("reports.parent_report", chain) != "each_period":
            raise Refused("this school does not send parent reports")
        langs = str(self._setting("reports.parent_report_languages", chain))
        labels = self.standards.labels({r.standard_id for r in rows})
        focus = {f.standard_id for f in readout.focus(self.db, org, [pupil_id])
                 if f.status == "active"}
        names = self.directory.names(org, [pupil_id])
        items = []
        for r in sorted(rows, key=lambda r: self._label(labels, r.standard_id)["code"]):
            prof = bands.PROFILES.get(r.profile_key)
            status = ("needs_support" if r.below_minimum else
                      "working_towards" if prof and r.band >= prof.focus_from_band else "secure")
            items.append({**self._label(labels, r.standard_id), "band": r.band,
                          "band_range": [r.band_best, r.band_worst],
                          "too_few_answers": r.low_n, "status": status,
                          "focus_now": r.standard_id in focus})
        return {**self._header(snap), "pupil_id": str(pupil_id),
                "name": names.get(pupil_id, ""), "languages": langs.split("_"),
                "standards": items,
                "note_en": "Bands show how securely your child meets each standard, from 1 (most "
                           "secure). They are not a comparison with other pupils.",
                "note_ar": "تبيّن المستويات مدى تمكّن طفلك من كل معيار، بدءًا من المستوى 1 "
                           "(الأكثر تمكّنًا). وهي ليست مقارنة مع الطلبة الآخرين."}


def _int(v: Value) -> int:
    if not isinstance(v, int) or isinstance(v, bool):
        raise TypeError("expected a whole number setting")
    return v


def _used(r: SnapshotPupil) -> aggregate.UsedRow:
    return aggregate.UsedRow(r.pupil_id, r.class_id, r.grade, r.track, readout.StandardRow(
        r.sitting_id, r.pupil_id, r.standard_id, r.tier, True, r.n, r.correct, 0, r.share,
        r.lower, r.upper, r.band, r.band_best, r.band_worst, r.below_minimum, r.low_n,
        r.method_version, r.profile_key, "official", ""))


def _plan_view(p: SupportPlan, name: str) -> dict[str, Any]:
    return {"plan_id": str(p.id), "pupil_id": str(p.pupil_id), "name": name,
            "subject": p.subject, "level": p.level,
            "standards": list(p.standard_ids), "actions": p.actions,
            "review_on": p.review_on.isoformat(),
            "parent_agreed_on": p.parent_agreed_on.isoformat() if p.parent_agreed_on else None,
            "awaiting_parent_agreement": p.level >= 2 and p.parent_agreed_on is None}
