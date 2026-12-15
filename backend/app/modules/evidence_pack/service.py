"""Evidence service (B7): the only way other modules and the API use supervised and oral
evidence and the school evidence pack.

Rules this service keeps (each has a test):
- Only a teacher of the class records or corrects a check, and only for pupils on its roster
  whose data the school may hold (invariant 7, PDPPL).
- A check is recorded only when the teacher confirms the pupils worked in their sight. Practice
  belongs to the learning loop and is never evidence (red-team C1).
- Results on placeholder standards are kept for the teacher and never reported.
- Scores come from the outcome by fixed, versioned code (invariants 1 and 3); absence is not
  evidence.
- Each pupil is in at most `evidence.max_checks_per_pupil_per_week` checks in seven days.
- Recording is idempotent on the client key (invariant 6); corrections keep the old row.
- Staff notes never reach pupils, parents, the pack or an AI. Pupils and parents see teacher
  evidence only when the settings allow.
- The pack is built by school leaders, holds aggregates only, is frozen with a SHA-256, and
  never ranks, scores or predicts.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.evidence_pack import pack as pack_rules
from app.modules.evidence_pack import sections
from app.modules.evidence_pack.events import EvidenceEvent
from app.modules.evidence_pack.models import Check, CheckResult, Pack
from app.modules.evidence_pack.outcomes import (
    MAX_STANDARDS,
    METHOD_VERSION,
    MODES_FOR,
    NEXT_STEP_MAX,
    NOTE_MAX,
    PACK_VERSION,
    SOURCE_FOR,
    TITLE_MAX,
    Explained,
    Kind,
    Mode,
    Outcome,
    score,
)
from app.modules.evidence_pack.ports import (
    Directory,
    EvidenceSink,
    PupilConsent,
    SelfReview,
    StandardInfo,
    StandardsLookup,
)
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.stamp import effective
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.standards.provenance import Provenance
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped

LEADERS = (Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
CORRECTION_WINDOW = timedelta(days=14)
WEEK = timedelta(days=7)
WORK_REF_KINDS = ("assignment_submission", "writing_draft", "portfolio_item", "project",
                  "other")


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    """A request the rules do not allow, with a reason a person can read."""


@dataclass(frozen=True)
class ResultIn:
    pupil_id: UUID
    standard_id: UUID
    outcome: Outcome
    next_step: str | None = None
    note: str | None = None
    work_ref_kind: str | None = None
    work_ref_id: UUID | None = None
    explained: Explained | None = None


@dataclass
class EvidenceService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    consent: PupilConsent
    standards: StandardsLookup
    sink: EvidenceSink
    self_review: SelfReview | None = None
    _std_cache: dict[UUID, StandardInfo] = field(default_factory=dict)

    # ---- authorisation (invariant 7) -------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _require_teacher(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if actor_id not in self.directory.teachers_of(class_id):
            raise Forbidden("not a teacher of this class")
        return c

    def _is_leader(self, actor_id: UUID, org: UUID) -> bool:
        return any(m.organisation_id == org and m.role in LEADERS
                   for m in self.directory.memberships_for(actor_id))

    def _require_leader(self, actor_id: UUID, org: UUID) -> None:
        if not self._is_leader(actor_id, org):
            raise Forbidden("school leaders only")

    def _setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        d = REGISTRY.get(key)
        others = ({d.requires: self.settings_store.records(d.requires, chain)}
                  if d.requires else None)
        return resolve(key, self.settings_store.records(key, chain), others=others).value

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self._setting(key, chain)
        assert isinstance(v, int) and not isinstance(v, bool)
        return v

    def _fingerprint(self, chain: ScopeChain) -> str:
        loader.load()
        keys = [d.key for d in REGISTRY if d.key.startswith("evidence.")]
        return effective(resolve(k, self.settings_store.records(k, chain)) for k in keys
                         ).fingerprint

    def _std(self, ids: Sequence[UUID]) -> dict[UUID, StandardInfo]:
        missing = [i for i in ids if i not in self._std_cache]
        if missing:
            self._std_cache.update(self.standards.info(missing))
        return {i: self._std_cache[i] for i in ids if i in self._std_cache}

    # ---- recording -------------------------------------------------------------------------

    def record_check(self, actor_id: UUID, class_id: UUID, *, client_key: str, kind: Kind,
                     mode: Mode, conditions: str, title: str, standard_ids: Sequence[UUID],
                     supervised: bool, results: Sequence[ResultIn], now: datetime
                     ) -> dict[str, Any]:
        c = self._require_teacher(actor_id, class_id)
        org = c.organisation_id
        existing = self.db.scalar(scoped(select(Check).where(Check.client_key == client_key),
                                         Check.organisation_id, {org}))
        if existing is not None:
            if existing.teacher_id != actor_id or existing.class_id != class_id:
                raise Refused("this key was already used for another check")
            return self._check_view(existing)
        if not supervised:
            raise Refused("record a check only when pupils worked in your sight; practice "
                          "belongs in the learning loop and is never evidence")
        if mode not in MODES_FOR[kind]:
            raise Refused(f"a {kind.value} check cannot be {mode.value}")
        if conditions not in ("closed", "open_book"):
            raise Refused("conditions must be closed or open_book")
        title = title.strip()
        if not title or len(title) > TITLE_MAX:
            raise Refused(f"a title of 1 to {TITLE_MAX} characters")
        ids = list(dict.fromkeys(standard_ids))
        if not 1 <= len(ids) <= MAX_STANDARDS:
            raise Refused(f"a check covers 1 to {MAX_STANDARDS} standards")
        info = self._std(ids)
        if len(info) != len(ids):
            raise Refused("unknown standard")
        subjects = {i.subject for i in info.values()}
        if len(subjects) != 1 or None in subjects:
            raise Refused("all standards of a check belong to one subject")
        subject = str(next(iter(subjects)))
        if not results:
            raise Refused("record at least one result")
        roster = set(self.directory.pupils_in(class_id))
        seen: set[tuple[UUID, UUID]] = set()
        for r in results:
            if r.pupil_id not in roster:
                raise Refused("pupil not in this class")
            if not self.consent.data_allowed(r.pupil_id):
                raise Refused("the school may not hold this pupil's data")
            if r.standard_id not in info:
                raise Refused("result for a standard the check does not cover")
            if (r.pupil_id, r.standard_id) in seen:
                raise Refused("two results for the same pupil and standard")
            seen.add((r.pupil_id, r.standard_id))
            self._validate_result(kind, r)
        chain = self.directory.scope_chain(class_id)
        cap = self._int("evidence.max_checks_per_pupil_per_week", chain)
        taking_part = {r.pupil_id for r in results if r.outcome is not Outcome.ABSENT}
        over = self._over_cap(org, taking_part, now, cap)
        if over:
            raise Refused(f"{len(over)} pupil(s) already had {cap} checks in the last seven "
                          "days; check them next week (more time learning, less time testing)")
        reportable = all(i.provenance is Provenance.OFFICIAL for i in info.values())
        check = Check(client_key=client_key, organisation_id=org, class_id=class_id,
                      teacher_id=actor_id, subject=subject, grade=c.grade, kind=kind.value,
                      mode=mode.value, conditions=conditions, title=title, standard_ids=ids,
                      supervised=True, reportable=reportable, method_version=METHOD_VERSION,
                      held_at=now)
        self.db.add(check)
        self.db.flush()
        for r in results:
            self._add_result(check, r, actor_id, now, info)
        self.db.flush()
        return self._check_view(check)

    @staticmethod
    def _validate_result(kind: Kind, r: ResultIn) -> None:
        if r.next_step is not None and len(r.next_step.strip()) > NEXT_STEP_MAX:
            raise Refused(f"a next step is at most {NEXT_STEP_MAX} characters")
        if r.note is not None and len(r.note.strip()) > NOTE_MAX:
            raise Refused(f"a note is at most {NOTE_MAX} characters")
        if (r.work_ref_kind is None) != (r.work_ref_id is None):
            raise Refused("a piece of work needs both its kind and id")
        if r.work_ref_kind is not None and r.work_ref_kind not in WORK_REF_KINDS:
            raise Refused("unknown kind of work")
        if r.explained is not None and (kind is not Kind.ORAL or r.work_ref_id is None):
            raise Refused("'explained' is only for an oral check about a piece of work")
        if r.outcome is Outcome.ABSENT and (r.next_step or r.explained):
            raise Refused("an absent pupil has no next step or explanation")

    def _over_cap(self, org: UUID, pupils: set[UUID], now: datetime, cap: int) -> set[UUID]:
        if not pupils:
            return set()
        rows = self.db.execute(scoped(
            select(CheckResult.pupil_id, func.count(func.distinct(CheckResult.check_id)))
            .join(Check, Check.id == CheckResult.check_id)
            .where(CheckResult.pupil_id.in_(list(pupils)), CheckResult.outcome != "absent",
                   CheckResult.superseded_at.is_(None), Check.voided_at.is_(None),
                   Check.held_at > now - WEEK)
            .group_by(CheckResult.pupil_id),
            Check.organisation_id, {org})).all()
        return {p for p, n in rows if n >= cap}

    def _add_result(self, check: Check, r: ResultIn, actor_id: UUID, now: datetime,
                    info: dict[UUID, StandardInfo], supersedes: UUID | None = None
                    ) -> CheckResult:
        row = CheckResult(check_id=check.id, organisation_id=check.organisation_id,
                          pupil_id=r.pupil_id, standard_id=r.standard_id,
                          outcome=r.outcome.value, score=score(r.outcome),
                          next_step=(r.next_step or "").strip() or None,
                          note=(r.note or "").strip() or None,
                          work_ref_kind=r.work_ref_kind, work_ref_id=r.work_ref_id,
                          explained=r.explained.value if r.explained else None,
                          recorded_by=actor_id, recorded_at=now, supersedes_id=supersedes)
        self.db.add(row)
        s = score(r.outcome)
        if s is not None and check.voided_at is None:
            self.sink.publish(EvidenceEvent(r.pupil_id, info[r.standard_id].code,
                                            SOURCE_FOR[Kind(check.kind)].value, s, now))
        return row

    def _check(self, check_id: UUID) -> Check:
        c = self.db.get(Check, check_id)
        if c is None:
            raise NotFound("check")
        return c

    def correct_result(self, actor_id: UUID, result_id: UUID, *, outcome: Outcome,
                       next_step: str | None, note: str | None,
                       explained: Explained | None, now: datetime) -> dict[str, Any]:
        """Correct a slip within 14 days. The old row stays, stamped superseded."""
        old = self.db.get(CheckResult, result_id)
        if old is None:
            raise NotFound("result")
        check = self._check(old.check_id)
        self._require_teacher(actor_id, check.class_id)
        if old.superseded_at is not None:
            raise Refused("this result was already corrected: correct the newest one")
        if check.voided_at is not None:
            raise Refused("this check was withdrawn")
        if now - check.held_at > CORRECTION_WINDOW:
            raise Refused("results can be corrected for 14 days after the check")
        new = ResultIn(old.pupil_id, old.standard_id, outcome, next_step, note,
                       old.work_ref_kind, old.work_ref_id, explained)
        self._validate_result(Kind(check.kind), new)
        if (outcome.value, (next_step or "").strip() or None, (note or "").strip() or None,
                explained.value if explained else None) == (
                old.outcome, old.next_step, old.note, old.explained):
            return self._result_view(old)  # idempotent
        old.superseded_at = now
        self.db.flush()
        row = self._add_result(check, new, actor_id, now, self._std([old.standard_id]),
                               supersedes=old.id)
        self.db.flush()
        return self._result_view(row)

    def void_check(self, actor_id: UUID, check_id: UUID, reason: str, now: datetime
                   ) -> dict[str, Any]:
        """Withdraw a check (wrong class, not really supervised). Its results stop counting."""
        check = self._check(check_id)
        self._require_teacher(actor_id, check.class_id)
        reason = reason.strip()
        if not reason or len(reason) > 200:
            raise Refused("give a reason of up to 200 characters")
        if check.voided_at is None:
            check.voided_at, check.void_reason = now, reason
            self.db.flush()
        return self._check_view(check)

    # ---- views -----------------------------------------------------------------------------

    def _live(self, org: UUID, *where: Any) -> list[tuple[CheckResult, Check]]:
        rows = self.db.execute(scoped(
            select(CheckResult, Check).join(Check, Check.id == CheckResult.check_id)
            .where(CheckResult.superseded_at.is_(None), Check.voided_at.is_(None), *where),
            Check.organisation_id, {org}).order_by(Check.held_at, CheckResult.pupil_id,
                                                   CheckResult.standard_id)).all()
        return [(r, c) for r, c in rows]

    @staticmethod
    def _result_view(r: CheckResult, *, staff: bool = True) -> dict[str, Any]:
        out: dict[str, Any] = {"id": str(r.id), "pupil_id": str(r.pupil_id),
                               "standard_id": str(r.standard_id), "outcome": r.outcome,
                               "score": r.score, "next_step": r.next_step}
        if staff:
            out |= {"note": r.note, "explained": r.explained,
                    "work_ref": ({"kind": r.work_ref_kind, "id": str(r.work_ref_id)}
                                 if r.work_ref_id else None),
                    "recorded_at": r.recorded_at.isoformat(),
                    "supersedes_id": str(r.supersedes_id) if r.supersedes_id else None}
        return out

    def _check_view(self, c: Check) -> dict[str, Any]:
        results = self.db.scalars(select(CheckResult).where(
            CheckResult.check_id == c.id, CheckResult.superseded_at.is_(None))
            .order_by(CheckResult.pupil_id, CheckResult.standard_id))
        return {"check_id": str(c.id), "class_id": str(c.class_id), "kind": c.kind,
                "mode": c.mode, "conditions": c.conditions, "title": c.title,
                "subject": c.subject, "grade": c.grade,
                "standard_ids": [str(s) for s in c.standard_ids], "supervised": c.supervised,
                "reportable": c.reportable, "method_version": c.method_version,
                "held_at": c.held_at.isoformat(),
                "voided": c.voided_at is not None, "void_reason": c.void_reason,
                "results": [self._result_view(r) for r in results]}

    def class_evidence(self, actor_id: UUID, class_id: UUID, subject: str | None = None
                       ) -> dict[str, Any]:
        """The teacher's view: recent checks, each pupil's latest judgement per standard, and
        who to follow up (latest judgement 'not yet'). Pupils by id, never ranked."""
        c = self._require_teacher(actor_id, class_id)
        where = [Check.class_id == class_id]
        if subject:
            where.append(Check.subject == subject)
        live = self._live(c.organisation_id, *where)
        latest: dict[tuple[UUID, UUID], tuple[CheckResult, Check]] = {}
        for r, ch in live:
            if r.outcome != Outcome.ABSENT.value:
                latest[(r.pupil_id, r.standard_id)] = (r, ch)
        grid: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
        for (p, s), (r, ch) in sorted(latest.items(), key=lambda x: (str(x[0][0]), str(x[0][1]))):
            grid[str(p)][str(s)] = {"outcome": r.outcome, "kind": ch.kind,
                                    "at": ch.held_at.isoformat(),
                                    "reportable": ch.reportable}
        follow = sorted({(str(p), str(s)) for (p, s), (r, _) in latest.items()
                         if r.outcome == Outcome.NOT_YET.value})
        checks = self.db.scalars(scoped(
            select(Check).where(*where), Check.organisation_id, {c.organisation_id})
            .order_by(Check.held_at.desc()).limit(20))
        return {"class_id": str(class_id), "subject": subject,
                "checks": [{"check_id": str(x.id), "title": x.title, "kind": x.kind,
                            "held_at": x.held_at.isoformat(), "voided": x.voided_at is not None,
                            "reportable": x.reportable} for x in checks],
                "latest": dict(sorted(grid.items())),
                "follow_up": [{"pupil_id": p, "standard_id": s} for p, s in follow],
                "method_version": METHOD_VERSION,
                "note": "Teacher judgements from supervised checks. Pupils are listed by id, "
                        "never ranked."}

    def check(self, actor_id: UUID, check_id: UUID) -> dict[str, Any]:
        c = self._check(check_id)
        self._require_teacher(actor_id, c.class_id)
        return self._check_view(c)

    # ---- learner profile -------------------------------------------------------------------

    def profile_entries(self, org: UUID, class_id: UUID, pupil_id: UUID, subject: str,
                        audience: str) -> list[dict[str, Any]] | None:
        """Teacher evidence for the learner profile: the latest judgement per standard, with
        the teacher's next step. None when the audience may not see it. Never staff notes."""
        chain = self.directory.scope_chain(class_id)
        if audience == "pupil" and not self._setting("evidence.pupils_see_teacher_evidence",
                                                     chain):
            return None
        if audience == "parent" and not self._setting("evidence.parents_see_teacher_evidence",
                                                      chain):
            return None
        latest: dict[UUID, tuple[CheckResult, Check]] = {}
        for r, ch in self._live(org, CheckResult.pupil_id == pupil_id, Check.subject == subject):
            if r.outcome != Outcome.ABSENT.value:
                latest[r.standard_id] = (r, ch)
        return [{"standard_id": str(s), "outcome": r.outcome, "kind": ch.kind,
                 "at": ch.held_at.isoformat(), "next_step": r.next_step,
                 "source": "teacher", "method_version": ch.method_version}
                for s, (r, ch) in sorted(latest.items(), key=lambda x: str(x[0]))]

    # ---- school evidence pack --------------------------------------------------------------

    def _pack_rows(self, org: UUID, school_year: int) -> tuple[list[pack_rules.Row],
                                                              dict[tuple[str, int], int],
                                                              dict[tuple[str, int], int]]:
        year = f"{school_year}-{school_year + 1}"
        classes = [k for k in self.directory.classes(org) if k.academic_year == year]
        ids = [k.id for k in classes]
        rows: list[pack_rules.Row] = []
        if ids:
            for r, ch in self._live(org, Check.class_id.in_(ids)):
                rows.append(pack_rules.Row(
                    r.pupil_id, ch.grade, ch.subject, r.standard_id, Outcome(r.outcome),
                    Kind(ch.kind), ch.held_at, ch.reportable,
                    Explained(r.explained) if r.explained else None))
        on_roll: dict[int, set[UUID]] = defaultdict(set)
        for k in classes:
            on_roll[k.grade] |= set(self.directory.pupils_in(k.id))
        subjects = sorted({r.subject for r in rows} | {"arabic"})
        roster = {(s, g): len(p) for s in subjects for g, p in on_roll.items()}
        std_counts = {(s, g): self.standards.count_for_grade(s, g)
                      for s in subjects for g in on_roll}
        return rows, roster, std_counts

    def build_pack(self, actor_id: UUID, organisation_id: UUID, school_year: int, *,
                   client_key: str, now: datetime) -> dict[str, Any]:
        """One click: freeze the school's evidence for a school year into a versioned pack."""
        self._require_leader(actor_id, organisation_id)
        existing = self.db.scalar(scoped(select(Pack).where(Pack.client_key == client_key),
                                         Pack.organisation_id, {organisation_id}))
        if existing is not None:
            return self._pack_view(existing)
        chain = self.directory.school_chain(organisation_id)
        min_n = self._int("evidence.pack_min_pupils", chain)
        rows, roster, std_counts = self._pack_rows(organisation_id, school_year)
        review = (self.self_review.self_review_pack(actor_id, organisation_id, school_year)
                  if self.self_review is not None else {"domains": [], "unavailable": True})
        cmap = pack_rules.load_map()
        org = self.directory.organisation(organisation_id)
        seq = (self.db.scalar(scoped(select(func.max(Pack.seq)).where(
            Pack.school_year == school_year), Pack.organisation_id, {organisation_id})) or 0) + 1
        fp = self._fingerprint(chain)
        header = {"school": org.name if org else "", "school_year": school_year,
                  "version": seq, "built_at": now.isoformat(), "settings_fingerprint": fp}
        content = pack_rules.build(
            rows, roster=roster, standards_in_grade=std_counts, min_n=min_n,
            self_review=review,
            connected=sections.build_all(self.db, organisation_id, school_year, min_n),
            header=header, cmap=cmap)
        p = Pack(client_key=client_key, organisation_id=organisation_id,
                 school_year=school_year, seq=seq, pack_version=PACK_VERSION,
                 map_version=cmap.version, settings_fingerprint=fp, content=content,
                 sha256=pack_rules.digest(content), status="built", built_by=actor_id,
                 built_at=now)
        self.db.add(p)
        self.db.flush()
        return self._pack_view(p)

    @staticmethod
    def _pack_view(p: Pack, *, full: bool = True) -> dict[str, Any]:
        out: dict[str, Any] = {"pack_id": str(p.id), "school_year": p.school_year,
                               "version": p.seq, "status": p.status,
                               "built_at": p.built_at.isoformat(), "sha256": p.sha256,
                               "pack_version": p.pack_version, "map_version": p.map_version}
        if full:
            out["content"] = p.content
        return out

    def _pack(self, actor_id: UUID, pack_id: UUID) -> Pack:
        p = self.db.get(Pack, pack_id)
        if p is None:
            raise NotFound("pack")
        if not self._is_leader(actor_id, p.organisation_id):
            raise NotFound("pack")  # do not reveal that it exists
        return p

    def packs(self, actor_id: UUID, organisation_id: UUID, school_year: int
              ) -> list[dict[str, Any]]:
        self._require_leader(actor_id, organisation_id)
        return [self._pack_view(p, full=False) for p in self.db.scalars(scoped(
            select(Pack).where(Pack.school_year == school_year), Pack.organisation_id,
            {organisation_id}).order_by(Pack.seq.desc()))]

    def pack(self, actor_id: UUID, pack_id: UUID) -> dict[str, Any]:
        return self._pack_view(self._pack(actor_id, pack_id))

    def pack_csv(self, actor_id: UUID, pack_id: UUID) -> list[list[str]]:
        p = self._pack(actor_id, pack_id)
        if p.status != "built":
            raise Refused("this pack was withdrawn")
        return list(pack_rules.csv_rows(p.content))

    def withdraw_pack(self, actor_id: UUID, pack_id: UUID, now: datetime) -> dict[str, Any]:
        p = self._pack(actor_id, pack_id)
        if p.status == "built":
            p.status, p.withdrawn_at = "withdrawn", now
            self.db.flush()
        return self._pack_view(p, full=False)

    # ---- privacy (registered with B0's hook when it lands) ---------------------------------

    def export_pupil(self, pupil_id: UUID) -> list[dict[str, Any]]:
        rows = self.db.scalars(select(CheckResult).where(CheckResult.pupil_id == pupil_id)
                               .order_by(CheckResult.recorded_at))
        return [self._result_view(r) for r in rows]

    def erase_pupil(self, pupil_id: UUID) -> int:
        """Delete every result about a pupil. Packs hold aggregates only, so they stay."""
        rows = list(self.db.scalars(select(CheckResult).where(
            CheckResult.pupil_id == pupil_id).order_by(CheckResult.recorded_at.desc())))
        for r in rows:  # newest first, so a correction goes before the row it corrects
            self.db.delete(r)
            self.db.flush()
        return len(rows)
