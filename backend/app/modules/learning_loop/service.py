"""Learning loop service: the only way other modules (and the API) use the loop.

Every call names the acting person and is authorised by memberships and rosters (invariant 7).
Every state change is idempotent (invariant 6): windows, assignments and sittings carry a client
key, answers carry a client revision, and submitting twice returns the same result. Marking,
scoring and planning are deterministic server code (invariant 1); the clock is `now`, which the
API takes from the server (invariant 5).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import one_at_a_time
from app.modules.adaptive import method as adaptive
from app.modules.contracts.evidence import EvidenceEvent, EvidenceSource, record_evidence
from app.modules.learning_loop import (
    attainment,
    bands,
    evidence,
    forms,
    integrity,
    planning,
    tracks,
    wellbeing,
)
from app.modules.learning_loop.models import (
    AnchorItem,
    Answer,
    AnswerDetail,
    Assignment,
    Attainment,
    FocusStandard,
    Form,
    FormItem,
    Sitting,
    TrackChange,
    Window,
)
from app.modules.learning_loop.ports import Directory, ItemsByStandard
from app.modules.learning_loop.windows import (
    WindowKind,
    WindowRefused,
    WindowRules,
    check_edit,
    check_new,
    is_open,
)
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.stamp import EffectiveSettings, effective
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.question_bank import service as qb
from app.modules.schools.service import SchoolClass
from app.modules.scoring import marking
from app.modules.standards import subjects
from app.modules.standards.provenance import Provenance
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

# Subjects with official standards loaded (Phase 3: Arabic, English, maths, science,
# computing). Islamic education and Qatar history wait for the official standards.
SUBJECTS = subjects.LOOP_SUBJECTS
CHECK_KINDS = ("diagnostic", "recheck", "check_in")
STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
WINDOW_ROLES = {Level.NATION: (Role.AUTHORITY_ADMIN,), Level.REGION: (Role.AUTHORITY_ADMIN,),
                Level.SCHOOL: (Role.SCHOOL_ADMIN, Role.SCHOOL_LEADER)}
PRACTICE_ITEMS = 8
CHECK_KEY = "check"  # one sitting per pupil per check assignment


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    """A request the rules do not allow, with a reason a person can read."""


class NoQuestions(Refused):
    """Nothing to practise: nobody has written questions for these standards yet."""


class SessionEnded(Refused):
    pass


@dataclass(frozen=True)
class EvidenceRow:
    """One marked answer, for the learner profile (WS9)."""

    pupil_id: UUID
    standard_id: UUID
    question_version_id: UUID
    is_correct: bool
    tier: str  # evidence.Tier value
    kind: str  # diagnostic, recheck, check_in or practice
    at: datetime
    difficulty: int | None  # 1..7, from the question version
    hints_used: int
    time_ms: int | None
    rapid_guess: bool
    confidence: str | None = None  # sure, think or guess (practice only), for WS12 calibration


@dataclass(frozen=True)
class CheckResult:
    """One per-standard result of a finished check sitting (WS9 growth comparisons)."""

    pupil_id: UUID
    sitting_id: UUID
    window_id: UUID | None
    kind: str
    ended_at: datetime
    standard_id: UUID
    tier: str
    n: int
    share: float | None
    band: int | None
    below_minimum: bool
    low_n: bool
    profile_key: str
    method_version: str


@dataclass(frozen=True)
class SavedAnswer:
    question_version_id: UUID
    revision: int
    # Practice only: marked at once with feedback. Checks show nothing until results.
    is_correct: bool | None = None
    feedback: dict[str, Any] | None = None
    suggest_break: bool = False



def _practice_is_for(a: Assignment, pupil_id: UUID) -> bool:
    """Practice set for named pupils (their pathway's next steps) is theirs alone."""
    if a.kind != "practice" or "pupils" not in a.detail:
        return True
    return str(pupil_id) in a.detail["pupils"]

@dataclass
class LearningLoopService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    items: ItemsByStandard

    def start_subject(self, person_id: UUID, pupil_ids: Sequence[UUID]) -> str | None:
        """The subject a person's screens open on: what the pupil (or a parent's child) last
        worked on, or what a teacher last set. Only their own rows are read."""
        if pupil_ids:
            return self.db.scalar(select(Sitting.subject).where(
                Sitting.pupil_id.in_(list(pupil_ids))).order_by(
                    Sitting.started_at.desc()).limit(1))
        return self.db.scalar(select(Assignment.subject).where(
            Assignment.created_by == person_id).order_by(Assignment.opens_at.desc()).limit(1))

    # ---- authorisation ---------------------------------------------------------------------

    def _memberships(self, person_id: UUID) -> Sequence[Membership]:
        return self.directory.memberships_for(person_id)

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _require_staff(self, actor_id: UUID, class_id: UUID, roles: Sequence[Role] = STAFF
                       ) -> SchoolClass:
        """WS3's rule: a teacher sees only the classes they are assigned to (a class-level
        membership on this class; a teacher's school-level membership opens no class), while
        school leaders and admins see every class in their school."""
        c = self._class(class_id)
        for m in self._memberships(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in roles:
                continue
            if m.role is Role.TEACHER:
                if m.scope_level is Level.CLASS and m.scope_id == class_id:
                    return c
            elif m.scope_level is Level.SCHOOL and m.scope_id == c.organisation_id:
                return c
        raise Forbidden("not staff for this class")

    def _require_pupil(self, pupil_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise Forbidden("not a pupil in this class")
        return c

    def _require_scope_role(self, actor_id: UUID, level: Level, scope_id: UUID,
                            roles: Sequence[Role]) -> Membership:
        for m in self._memberships(actor_id):
            if m.scope_level is level and m.scope_id == scope_id and m.role in roles:
                return m
        raise Forbidden(f"needs {', '.join(roles)} at this {level.name.lower()}")

    # ---- settings --------------------------------------------------------------------------

    def setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        d = REGISTRY.get(key)
        others = ({d.requires: self.settings_store.records(d.requires, chain)}
                  if d.requires else None)
        return resolve(key, self.settings_store.records(key, chain), others=others).value

    def _effective(self, chain: ScopeChain) -> EffectiveSettings:
        loader.load()
        keys = [d.key for d in REGISTRY if d.key.startswith(("loop.", "wellbeing."))]
        return effective(resolve(k, self.settings_store.records(k, chain)) for k in keys)

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self.setting(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    # ---- forms and anchors (content operations) --------------------------------------------

    def build_forms(self, set_key: str, subject: str, grade: int, track: str | None,
                    pool: dict[UUID, list[UUID]], anchors: dict[UUID, list[UUID]],
                    per_standard: int, provenance: Provenance) -> tuple[Form, Form]:
        """Store parallel forms A and B. Run by content import, not by schools. Idempotent: a set
        that exists is returned unchanged (forms are immutable once built, like questions)."""
        _require_subject(subject)
        found = list(self.db.scalars(select(Form).where(Form.set_key == set_key)
                                     .order_by(Form.label)))
        if len(found) == 2:
            return found[0], found[1]
        anchor_ids = {q for qs in anchors.values() for q in qs}
        if any(q in anchor_ids for qs in pool.values() for q in qs):
            raise Refused("anchor items are not also pool items")
        built = forms.build_parallel(pool, anchors, per_standard, set_key)
        out = []
        for label, items in (("A", built.a), ("B", built.b)):
            f = Form(set_key=set_key, label=label, subject=subject, grade=grade, track=track,
                     provenance=provenance.value, forms_version=built.version)
            self.db.add(f)
            self.db.flush()
            for pos, it in enumerate(items, start=1):
                self.db.add(FormItem(form_id=f.id, position=pos,
                                     question_version_id=it.question_version_id,
                                     standard_id=it.standard_id, is_anchor=it.is_anchor))
            out.append(f)
        self.db.flush()
        return out[0], out[1]

    def add_anchor(self, actor_id: UUID, level: Level, scope_id: UUID, question_version_id: UUID,
                   standard_id: UUID, subject: str, grade: int,
                   provenance: Provenance) -> AnchorItem:
        """An authority marks an item as an anchor for its checks. Idempotent."""
        if not level.is_authority:
            raise Refused("anchor items are set by an authority")
        self._require_scope_role(actor_id, level, scope_id, (Role.AUTHORITY_ADMIN,))
        found = self.db.scalar(select(AnchorItem).where(
            AnchorItem.question_version_id == question_version_id,
            AnchorItem.scope_id == scope_id))
        if found:
            return found
        a = AnchorItem(question_version_id=question_version_id, standard_id=standard_id,
                       subject=subject, grade=grade, scope_level=int(level), scope_id=scope_id,
                       provenance=provenance.value, created_by=actor_id)
        self.db.add(a)
        self.db.flush()
        return a

    def anchors_for(self, chain: ScopeChain, subject: str, grade: int) -> dict[UUID, list[UUID]]:
        """Anchor items (standard -> items) set by the authorities above a scope."""
        ids = [i for lvl, i in chain.ids().items() if lvl.is_authority]
        out: dict[UUID, list[UUID]] = {}
        if not ids:
            return out
        rows = self.db.scalars(select(AnchorItem).where(
            AnchorItem.scope_id.in_(ids), AnchorItem.subject == subject,
            AnchorItem.grade == grade).order_by(AnchorItem.created_at, AnchorItem.id))
        for a in rows:
            out.setdefault(a.standard_id, []).append(a.question_version_id)
        return out

    def _secure_items(self) -> set[UUID]:
        """Items that must never appear in practice: anchors and every check form item."""
        anchors = set(self.db.scalars(select(AnchorItem.question_version_id)))
        return anchors | set(self.db.scalars(select(FormItem.question_version_id)))

    # ---- windows ---------------------------------------------------------------------------

    def create_window(self, actor_id: UUID, *, level: Level, scope_id: UUID, kind: WindowKind,
                      subject: str, grade: int, opens_at: datetime, closes_at: datetime,
                      supervised: bool, locked: bool, form_set_key: str, client_key: str,
                      measurement_profile: str | None = None) -> Window:
        """An authority pushes a window to the schools below it, or a school creates its own."""
        found = self.db.scalar(select(Window).where(Window.scope_id == scope_id,
                                                    Window.client_key == client_key))
        roles = WINDOW_ROLES.get(level)
        if roles is None:
            raise Refused("windows are created at nation, region or school level")
        self._require_scope_role(actor_id, level, scope_id, roles)
        if found:
            return found
        _require_subject(subject)
        profile = measurement_profile or str(self.setting(
            "loop.band_profile", ScopeChain(**{_chain_field(level): scope_id})))
        rules = WindowRules(kind, level, opens_at, closes_at, supervised, locked, profile)
        try:
            check_new(rules)
        except WindowRefused as e:
            raise Refused(str(e)) from e
        pair = list(self.db.scalars(select(Form).where(Form.set_key == form_set_key)))
        if len(pair) != 2 or any(f.subject != subject or f.grade != grade for f in pair):
            raise Refused("the window needs a built pair of forms for this subject and grade")
        w = Window(client_key=client_key, kind=kind.value, subject=subject, grade=grade,
                   scope_level=int(level), scope_id=scope_id,
                   organisation_id=scope_id if level is Level.SCHOOL else None,
                   opens_at=opens_at, closes_at=closes_at, supervised=supervised, locked=locked,
                   measurement_profile=profile, form_set_key=form_set_key, created_by=actor_id)
        self.db.add(w)
        self.db.flush()
        return w

    def delete_window(self, actor_id: UUID, window_id: UUID, actor_level: Level,
                      actor_scope_id: UUID, now: datetime) -> None:
        w = self._window(window_id)
        roles = WINDOW_ROLES.get(actor_level, ())
        self._require_scope_role(actor_id, actor_level, actor_scope_id, roles)
        if actor_level is Level(w.scope_level) and actor_scope_id != w.scope_id:
            raise Forbidden("not this window's owner")
        try:
            check_edit(_rules(w), actor_level, now)
        except WindowRefused as e:
            raise Refused(str(e)) from e
        if w.deleted_at is None:
            w.deleted_at = now
            self.db.flush()

    def _window(self, window_id: UUID) -> Window:
        w = self.db.get(Window, window_id)
        if w is None or w.deleted_at is not None:
            raise NotFound("window")
        return w

    def windows_for_class(self, actor_id: UUID, class_id: UUID) -> list[Window]:
        c = self._require_staff(actor_id, class_id)
        chain = self.directory.scope_chain(class_id)
        ids = list(chain.ids().values())
        return list(self.db.scalars(select(Window).where(
            Window.scope_id.in_(ids), Window.grade == c.grade, Window.deleted_at.is_(None))
            .order_by(Window.opens_at)))

    def _applies(self, w: Window, class_id: UUID, c: SchoolClass) -> bool:
        chain = self.directory.scope_chain(class_id)
        return chain.ids().get(Level(w.scope_level)) == w.scope_id and w.grade == c.grade

    # ---- assignments -----------------------------------------------------------------------

    def assign_check(self, actor_id: UUID, class_id: UUID, window_id: UUID, *,
                     opens_at: datetime | None, closes_at: datetime | None, client_key: str,
                     now: datetime) -> Assignment:
        """A teacher sets a check for the class inside a window. In a locked window the dates
        are the window's own. A re-check is set only for pupils below the minimum."""
        c = self._require_staff(actor_id, class_id)
        found = self._assignment_by_key(class_id, client_key)
        if found:
            return found
        w = self._window(window_id)
        if not self._applies(w, class_id, c):
            raise Refused("this window is not for this class")
        chain = self.directory.scope_chain(class_id)
        if w.kind == "diagnostic" and not self.setting("loop.start_of_period_diagnostic", chain):
            raise Refused("the start-of-period diagnostic is switched off for this class")
        o, cl = opens_at or w.opens_at, closes_at or w.closes_at
        if w.locked and (o, cl) != (w.opens_at, w.closes_at):
            raise Refused("this window is locked: the check runs on the authority's dates")
        if not (w.opens_at <= o < cl <= w.closes_at):
            raise Refused("the assignment must fall inside the window")
        detail: dict[str, Any] = {}
        if w.kind == "recheck":
            detail = {"pupils": self._recheck_plan(c, class_id, w.subject)}
            if not detail["pupils"]:
                raise Refused("no pupil in this class is below the minimum: no re-check needed")
        a = Assignment(organisation_id=c.organisation_id, class_id=class_id, window_id=w.id,
                       kind=w.kind, subject=w.subject, detail=detail, opens_at=o, closes_at=cl,
                       notify_at=self._notify_at(chain, max(o, now)), client_key=client_key,
                       created_by=actor_id)
        self.db.add(a)
        self.db.flush()
        return a

    def assign_practice(self, actor_id: UUID, class_id: UUID, standard_ids: Sequence[UUID], *,
                        opens_at: datetime, closes_at: datetime, client_key: str,
                        now: datetime, pupil_ids: Sequence[UUID] | None = None) -> Assignment:
        """Practice on one to five standards for the class, or only for `pupil_ids` (each
        pupil's own next steps on their pathway: individualised exercises)."""
        c = self._require_staff(actor_id, class_id)
        found = self._assignment_by_key(class_id, client_key)
        if found:
            return found
        if not 1 <= len(standard_ids) <= 5:
            raise Refused("practice covers one to five standards")
        if closes_at <= opens_at:
            raise Refused("closes before it opens")
        subject = self._subject_of(standard_ids)
        chain = self.directory.scope_chain(class_id)
        scopes, secure = list(chain.ids().values()), self._secure_items()
        if not any(q not in secure for s in standard_ids
                   for q in self.items.practice_items(s, scopes)):
            raise NoQuestions("there are no practice questions for these standards yet: write or "
                              "import some first")
        detail: dict[str, Any] = {"standards": [str(s) for s in standard_ids]}
        if pupil_ids is not None:
            roster = set(self.directory.pupils_in(class_id))
            if not pupil_ids or not set(pupil_ids) <= roster:
                raise Refused("practice is for pupils in this class")
            detail["pupils"] = sorted(str(p) for p in set(pupil_ids))
        a = Assignment(organisation_id=c.organisation_id, class_id=class_id, window_id=None,
                       kind="practice", subject=subject, detail=detail,
                       opens_at=opens_at, closes_at=closes_at,
                       notify_at=self._notify_at(chain, max(opens_at, now)),
                       client_key=client_key, created_by=actor_id)
        self.db.add(a)
        self.db.flush()
        return a

    def _subject_of(self, standard_ids: Sequence[UUID]) -> str:
        """The one subject these standards belong to; practice and focus never mix subjects."""
        found = self.items.subjects_of(standard_ids)
        if len(found) != len(set(standard_ids)):
            raise Refused("unknown standards")
        names = set(found.values())
        if len(names) != 1:
            raise Refused("choose standards from one subject at a time")
        subject = names.pop()
        _require_subject(subject)
        return subject

    def _assignment_by_key(self, class_id: UUID, client_key: str) -> Assignment | None:
        return self.db.scalar(select(Assignment).where(Assignment.class_id == class_id,
                                                       Assignment.client_key == client_key))

    def _notify_at(self, chain: ScopeChain, when: datetime) -> datetime:
        return wellbeing.next_send_time(when, self._int("wellbeing.quiet_hours_start", chain),
                                        self._int("wellbeing.quiet_hours_end", chain))

    def _recheck_plan(self, c: SchoolClass, class_id: UUID,
                      subject: str) -> dict[str, list[str]]:
        """Pupil -> the standards to re-check: active focus standards in this subject on which
        the pupil's latest check result in it is below the minimum."""
        out: dict[str, list[str]] = {}
        for pupil in self.directory.pupils_in(class_id):
            latest = self._latest_check_results(c.organisation_id, pupil, subject)
            below = {r.standard_id for r in latest if r.below_minimum}
            focus = [f.standard_id
                     for f in self._active_focus(c.organisation_id, pupil, subject)]
            chosen = [s for s in focus if s in below] or sorted(below, key=str)
            if chosen:
                out[str(pupil)] = [str(s) for s in chosen]
        return out

    def assignments_for_pupil(self, pupil_id: UUID, class_id: UUID,
                              now: datetime) -> list[dict[str, Any]]:
        """What a pupil can work on now in a class: open checks (re-checks only if set for this
        pupil) and open practice, each with the pupil's own sitting if one exists."""
        c = self._require_pupil(pupil_id, class_id)
        stmt = scoped(select(Assignment).where(Assignment.class_id == class_id,
                                               Assignment.opens_at <= now,
                                               Assignment.closes_at > now),
                      Assignment.organisation_id, {c.organisation_id})
        out = []
        for a in self.db.scalars(stmt.order_by(Assignment.opens_at, Assignment.id)):
            if a.kind == "recheck" and str(pupil_id) not in a.detail.get("pupils", {}):
                continue
            if not _practice_is_for(a, pupil_id):
                continue
            mine = list(self.db.scalars(select(Sitting).where(
                Sitting.assignment_id == a.id, Sitting.pupil_id == pupil_id)
                .order_by(Sitting.started_at)))
            out.append({"assignment_id": str(a.id), "kind": a.kind, "subject": a.subject,
                        "closes_at": a.closes_at.isoformat(),
                        "sittings": [{"sitting_id": str(x.id), "status": x.status}
                                     for x in mine]})
        return out

    # ---- sittings --------------------------------------------------------------------------

    def start(self, pupil_id: UUID, assignment_id: UUID, now: datetime,
              client_key: str = CHECK_KEY) -> Sitting:
        a = self.db.get(Assignment, assignment_id)
        if a is None:
            raise NotFound("assignment")
        c = self._require_pupil(pupil_id, a.class_id)
        if not _practice_is_for(a, pupil_id):
            raise NotFound("assignment")  # another pupil's own practice
        is_check = a.kind in CHECK_KINDS
        key = CHECK_KEY if is_check else client_key
        found = self.db.scalar(select(Sitting).where(
            Sitting.assignment_id == a.id, Sitting.pupil_id == pupil_id,
            Sitting.client_key == key))
        if found:
            return found
        if not (a.opens_at <= now < a.closes_at):
            raise Refused("this assignment is not open now")
        chain = self.directory.scope_chain(a.class_id)
        fingerprint = self._effective(chain).fingerprint
        if is_check:
            w = self._window(_need(a.window_id, "window"))
            if not is_open(_rules(w), now):
                raise Refused("the window is not open now")
            form, items = self._check_items(a, w, pupil_id)
            tier = evidence.tier_for(in_window=True, supervised=w.supervised,
                                     scope_level=Level(w.scope_level), locked=w.locked)
            s = Sitting(organisation_id=c.organisation_id, class_id=a.class_id,
                        assignment_id=a.id, window_id=w.id, form_id=form.id, pupil_id=pupil_id,
                        kind=a.kind, subject=a.subject, tier=tier.value, items=items,
                        client_key=key,
                        settings_fingerprint=fingerprint)
        else:
            self._check_break(c.organisation_id, pupil_id, now)
            s = Sitting(organisation_id=c.organisation_id, class_id=a.class_id,
                        assignment_id=a.id, window_id=None, form_id=None, pupil_id=pupil_id,
                        kind="practice", subject=a.subject, tier=evidence.Tier.PRACTICE.value,
                        items=self._practice_items(a, pupil_id), client_key=key,
                        settings_fingerprint=fingerprint)
        s.started_at = now
        self.db.add(s)
        self.db.flush()
        return s

    def _check_items(self, a: Assignment, w: Window, pupil_id: UUID
                     ) -> tuple[Form, list[dict[str, str]]]:
        label = forms.form_label_for(pupil_id, w.id, self.directory.pupils_in(a.class_id))
        focus: list[UUID] = []
        if a.kind == "recheck":
            focus = [UUID(s) for s in a.detail.get("pupils", {}).get(str(pupil_id), [])]
            if not focus:
                raise Refused("this re-check is not set for you")
            last = self._last_check_form_label(pupil_id, a.subject)
            label = forms.other(last) if last else label
        form = self.db.scalar(select(Form).where(Form.set_key == w.form_set_key,
                                                 Form.label == label))
        if form is None:
            raise NotFound("form")
        rows = self.db.scalars(select(FormItem).where(FormItem.form_id == form.id)
                               .order_by(FormItem.position))
        items = [forms.FormItem(r.question_version_id, r.standard_id, r.is_anchor) for r in rows]
        if a.kind == "recheck":
            items = forms.recheck_items(items, focus)
        ordered = forms.order_for(items, pupil_id, w.id)
        return form, [{"q": str(i.question_version_id), "s": str(i.standard_id)} for i in ordered]

    def _last_check_form_label(self, pupil_id: UUID, subject: str) -> str | None:
        return self.db.scalar(
            select(Form.label).join(Sitting, Sitting.form_id == Form.id)
            .where(Sitting.pupil_id == pupil_id, Sitting.kind == "diagnostic",
                   Sitting.subject == subject)
            .order_by(Sitting.started_at.desc()).limit(1))

    def _practice_items(self, a: Assignment, pupil_id: UUID) -> list[dict[str, str]]:
        secure = self._secure_items()
        answered = set(self.db.scalars(
            select(Answer.question_version_id).join(Sitting, Sitting.id == Answer.sitting_id)
            .where(Sitting.pupil_id == pupil_id, Sitting.kind == "practice")))
        standards = [UUID(s) for s in a.detail["standards"]]
        per = max(1, PRACTICE_ITEMS // len(standards))
        scopes = list(self.directory.scope_chain(a.class_id).ids().values())
        out: list[dict[str, str]] = []
        for sid in standards:
            fresh = [q for q in self.items.practice_items(sid, scopes) if q not in secure]
            # Individualised order (adaptive-pick-v1): unseen items nearest the difficulty the
            # pupil's own recent practice on this standard points to. Stored on each item.
            target = adaptive.target_difficulty(self._practice_history(pupil_id, sid))
            level = qb.difficulties(self.db, fresh)
            ordered = adaptive.order_items([(q, level.get(q)) for q in fresh], target, answered)
            out += [{"q": str(q), "s": str(sid), "pick": f"{adaptive.METHOD}:{target}"}
                    for q in ordered[:per]]
        if not out:
            raise NoQuestions("there are no practice questions here yet; tell your teacher")
        return out

    def _practice_history(self, pupil_id: UUID, standard_id: UUID) -> list[adaptive.Past]:
        """The pupil's marked practice answers on one standard, oldest first, with each item's
        difficulty: what adaptive-pick-v1 steers by. Practice only; checks never steer it."""
        rows = self.db.execute(
            select(Answer.question_version_id, Answer.is_correct)
            .join(Sitting, Sitting.id == Answer.sitting_id)
            .where(Sitting.pupil_id == pupil_id, Sitting.kind == "practice",
                   Answer.standard_id == standard_id, Answer.is_correct.is_not(None))
            .order_by(Answer.first_answered_at.desc(), Answer.id).limit(adaptive.HISTORY)).all()
        level = qb.difficulties(self.db, {q for q, _ in rows})
        return [adaptive.Past(level.get(q), bool(ok)) for q, ok in reversed(rows)]

    def _check_break(self, organisation_id: UUID, pupil_id: UUID, now: datetime) -> None:
        capped = self.db.scalar(select(Sitting.ended_at).where(
            Sitting.organisation_id == organisation_id, Sitting.pupil_id == pupil_id,
            Sitting.status == "capped").order_by(Sitting.ended_at.desc()).limit(1))
        if not wellbeing.break_over(capped, now):
            raise SessionEnded(f"time for a break: practice again in "
                               f"{wellbeing.BREAK_MINUTES} minutes")

    def _sitting_for(self, pupil_id: UUID, sitting_id: UUID) -> Sitting:
        s = self.db.get(Sitting, sitting_id)
        if s is None or s.pupil_id != pupil_id:
            raise NotFound("sitting")  # never reveal another pupil's sitting exists
        return s

    def view(self, pupil_id: UUID, sitting_id: UUID) -> dict[str, Any]:
        """What the pupil sees: the questions in their order, never answer keys during a check."""
        s = self._sitting_for(pupil_id, sitting_id)
        given = {str(a.question_version_id): a for a in self.db.scalars(
            select(Answer).where(Answer.sitting_id == s.id))}
        # A finished practice shows the pupil what they did: only the questions they answered,
        # each marked right or not yet (they saw that feedback when they answered), and a count.
        # A check never says right or wrong here; its results come as bands (`results`).
        done_practice = s.kind == "practice" and s.status != "in_progress"
        questions = []
        for it in s.items:
            if "out" in it:
                continue  # taken off by adaptive-live-v1
            mine = given.get(it["q"])
            if done_practice and mine is None:
                continue  # never asked, or left unanswered: nothing to look back on
            qv = qb.get_version(self.db, UUID(it["q"]))
            if qv is not None:
                questions.append({"question_version_id": it["q"], **qb.public_view(qv),
                                  "answered": mine is not None, **_own_answer(mine),
                                  **({"is_correct": mine.is_correct}
                                     if done_practice and mine is not None else {})})
        chain = self.directory.scope_chain(s.class_id)
        summary = ({"summary": {
            "answered": len(questions),
            "right": sum(1 for q in questions if q.get("is_correct") is True)}}
            if done_practice else {})
        return {"sitting_id": str(s.id), "kind": s.kind, "status": s.status,
                "questions": questions, **summary,
                # Practice adapts as the pupil goes: the screen shows one new question at a time.
                "adaptive": s.kind == "practice" and self.setting(
                    "loop.adapt_in_session", self.directory.scope_chain(s.class_id)) is True,
                "ask_confidence": s.kind == "practice" and bool(
                    self.setting("loop.ask_confidence", chain))}

    def answer(self, pupil_id: UUID, sitting_id: UUID, question_version_id: UUID, raw: str, *,
               revision: int, now: datetime, time_ms: int | None = None,
               confidence: str | None = None) -> SavedAnswer:
        s = self._sitting_for(pupil_id, sitting_id)
        item = next((i for i in s.items if i["q"] == str(question_version_id)), None)
        if item is None:
            raise NotFound("question")
        qv = qb.get_version(self.db, question_version_id)
        if qv is None:
            raise NotFound("question")
        entry = marking.normalise_answer(qv.answer_type, raw)
        options, parts = qb.answer_shape(qv)
        if entry is None or marking.entry_problem(qv.answer_type, entry, options, parts):
            raise Refused("that answer cannot be read")
        if confidence is not None and confidence not in ("sure", "think", "guess"):
            raise Refused("confidence is sure, think or guess")
        if time_ms is not None and not 0 <= time_ms <= 3_600_000:
            raise Refused("time on a question is between 0 and an hour")
        existing = self.db.scalar(select(Answer).where(
            Answer.sitting_id == s.id, Answer.question_version_id == question_version_id))
        correct = marking.mark_typed(qv.answer_type, entry, qb.answer_key(qv),
                                     qb.accepted_answers(qv))
        if s.kind == "practice":
            return self._practice_answer(s, qv.id, item, existing, entry, correct, now, time_ms,
                                         confidence, qb.feedback_view(qv))
        if s.status != "in_progress":
            raise Refused("this check is finished")
        self._require_check_open(s, now)
        if existing is None:
            existing = Answer(sitting_id=s.id, organisation_id=s.organisation_id,
                              question_version_id=qv.id, standard_id=UUID(item["s"]),
                              answer=entry, revision=revision, last_changed_at=now)
            existing.first_answered_at = now
            self.db.add(existing)
            self.db.flush()
        elif revision > existing.revision:  # a lower or equal revision is a stale or repeat save
            was = marking.mark_typed(qv.answer_type, existing.answer, qb.answer_key(qv),
                                     qb.accepted_answers(qv))
            if entry != existing.answer:
                existing.wrong_to_right += int(not was and correct)
                existing.answer = entry
                existing.last_changed_at = now
            existing.revision = revision
        self._detail(existing, s.organisation_id, now, time_ms=time_ms)
        self.db.flush()
        return SavedAnswer(qv.id, existing.revision)

    def _require_check_open(self, s: Sitting, now: datetime) -> None:
        a = self.db.get(Assignment, s.assignment_id)
        a = _need(a, "assignment")
        w = _need(self.db.get(Window, _need(s.window_id, "window")), "window")
        if not (a.opens_at <= now < a.closes_at) or not is_open(_rules(w), now):
            raise Refused("this check has closed")

    def _practice_answer(self, s: Sitting, qv_id: UUID, item: dict[str, str],
                         existing: Answer | None, entry: str, correct: bool, now: datetime,
                         time_ms: int | None, confidence: str | None,
                         feedback: dict[str, Any]) -> SavedAnswer:
        state = self._session(s, now)
        if existing is not None:  # the first answer is final; a repeat returns the same result
            if existing.answer != entry:
                raise Refused("already answered")
            return SavedAnswer(qv_id, existing.revision, existing.is_correct, feedback,
                               state.suggest_break)
        if s.status != "in_progress":
            raise SessionEnded("this practice session has ended")
        if state.must_end:
            s.status, s.ended_at = "capped", now
            self.db.flush()
            raise SessionEnded("that's enough for one sitting: take a break")
        a = Answer(sitting_id=s.id, organisation_id=s.organisation_id, question_version_id=qv_id,
                   standard_id=UUID(item["s"]), answer=entry, is_correct=correct, revision=1,
                   last_changed_at=now)
        a.first_answered_at = now
        self.db.add(a)
        self.db.flush()
        self._detail(a, s.organisation_id, now, time_ms=time_ms, confidence=confidence,
                     rapid=integrity.rapid_guess(time_ms))
        self.db.flush()
        if self.setting("loop.adapt_in_session", self.directory.scope_chain(s.class_id)) is True:
            self._replan_practice(s)
        return SavedAnswer(qv_id, 1, correct, feedback, state.suggest_break)

    def _replan_practice(self, s: Sitting) -> None:
        """adaptive-live-v1: after each practice answer, choose again the questions not yet
        answered in this session, per standard, from the pupil's history including this session
        (same staircase as adaptive-pick-v1). Answered questions keep their place and the number
        per standard stays. A question taken off is kept in the list marked "out" (not shown;
        still answerable, so a screen that has not reloaded never loses an answer)."""
        done_here = {str(q) for q in self.db.scalars(
            select(Answer.question_version_id).where(Answer.sitting_id == s.id))}
        items = [dict(it) for it in s.items]
        for it in items:  # an "out" question the pupil answered anyway is back in
            if it["q"] in done_here:
                it.pop("out", None)
        left = [it for it in items if "out" not in it and it["q"] not in done_here]
        if not left:
            if items != s.items:
                s.items = items
                self.db.flush()
            return
        per: dict[str, int] = {}
        for it in left:
            per[it["s"]] = per.get(it["s"], 0) + 1
        secure = self._secure_items()
        seen = set(self.db.scalars(
            select(Answer.question_version_id).join(Sitting, Sitting.id == Answer.sitting_id)
            .where(Sitting.pupil_id == s.pupil_id, Sitting.kind == "practice")))
        picks: list[dict[str, str]] = []
        scopes = list(self.directory.scope_chain(s.class_id).ids().values())
        for sid, n in per.items():
            pool = [q for q in self.items.practice_items(UUID(sid), scopes)
                    if q not in secure and str(q) not in done_here]
            target = adaptive.target_difficulty(self._practice_history(s.pupil_id, UUID(sid)))
            level = qb.difficulties(self.db, pool)
            ordered = adaptive.order_items([(q, level.get(q)) for q in pool], target, seen)
            picks += [{"q": str(q), "s": sid, "pick": f"{adaptive.LIVE_METHOD}:{target}"}
                      for q in ordered[:n]]
        if [p["q"] for p in picks] == [it["q"] for it in left]:
            return
        chosen = {p["q"] for p in picks}
        keep = [it for it in items if it["q"] not in chosen]
        for it in keep:
            if it in left:
                it["out"] = adaptive.LIVE_METHOD
        s.items = keep + picks  # a new list, so the JSON column is saved
        self.db.flush()

    def _session(self, s: Sitting, now: datetime) -> wellbeing.SessionState:
        chain = self.directory.scope_chain(s.class_id)
        return wellbeing.session_state(
            s.started_at, now, self._int("wellbeing.practice_session_cap_minutes", chain),
            self._int("loop.session_length_guide_minutes", chain))

    def hint(self, pupil_id: UUID, sitting_id: UUID, question_version_id: UUID,
             now: datetime) -> dict[str, Any]:
        """The next hint for a practice question (up to three). Never in a check."""
        s = self._sitting_for(pupil_id, sitting_id)
        if s.kind != "practice":
            raise Refused("hints are for practice, not checks")
        if not any(i["q"] == str(question_version_id) for i in s.items):
            raise NotFound("question")
        qv = _need(qb.get_version(self.db, question_version_id), "question")
        hints = qb.stored_list(qv, "hints", 3)
        d = self._detail_for("loop", _hint_key(s.id, question_version_id))
        used = d.hints_used if d else 0
        if used >= len(hints):
            return {"hint": None, "hints_used": used, "hints_available": len(hints)}
        if d is None:
            d = AnswerDetail(answer_source="loop", answer_id=_hint_key(s.id, question_version_id),
                             organisation_id=s.organisation_id,
                             flags_version=integrity.FLAGS_VERSION, updated_at=now)
            self.db.add(d)
        d.hints_used = used + 1
        d.updated_at = now
        self.db.flush()
        return {"hint": hints[used], "hints_used": used + 1, "hints_available": len(hints)}

    def _detail_for(self, source: str, answer_id: UUID) -> AnswerDetail | None:
        return self.db.scalar(select(AnswerDetail).where(AnswerDetail.answer_source == source,
                                                         AnswerDetail.answer_id == answer_id))

    def _detail(self, a: Answer, organisation_id: UUID, now: datetime, *, time_ms: int | None,
                confidence: str | None = None, rapid: bool = False) -> AnswerDetail:
        d = self._detail_for("loop", a.id)
        hint_row = self._detail_for("loop", _hint_key(a.sitting_id, a.question_version_id))
        if d is None:
            d = AnswerDetail(answer_source="loop", answer_id=a.id,
                             organisation_id=organisation_id,
                             flags_version=integrity.FLAGS_VERSION, updated_at=now)
            self.db.add(d)
        d.hints_used = hint_row.hints_used if hint_row else d.hints_used or 0
        if time_ms is not None:
            d.time_ms = (d.time_ms or 0) + time_ms if d.time_ms is not None else time_ms
        if confidence is not None:
            d.confidence = confidence
        d.rapid_guess = rapid
        d.updated_at = now
        return d

    # ---- submit, results and plan ----------------------------------------------------------

    def submit(self, pupil_id: UUID, sitting_id: UUID, now: datetime) -> Sitting:
        s = self._sitting_for(pupil_id, sitting_id)
        return self._close(s, now, "submitted")

    def close_expired(self, now: datetime) -> int:
        """Scheduled job: close and score check sittings whose assignment or window has closed.
        Server time decides (invariant 5)."""
        rows = self.db.scalars(
            select(Sitting).join(Assignment, Assignment.id == Sitting.assignment_id)
            .join(Window, Window.id == Sitting.window_id)
            .where(Sitting.status == "in_progress", Sitting.kind.in_(CHECK_KINDS),
                   (Assignment.closes_at <= now) | (Window.closes_at <= now)))
        n = 0
        for s in rows:
            self._close(s, now, "closed")
            n += 1
        return n

    def _close(self, s: Sitting, now: datetime, status: str) -> Sitting:
        if s.status != "in_progress":
            return s  # idempotent
        s.status, s.ended_at = status, now
        if s.kind == "practice":
            self.db.flush()
            self._practice_evidence(s, now)
            return s
        answers = list(self.db.scalars(select(Answer).where(Answer.sitting_id == s.id)))
        marked: list[attainment.MarkedAnswer] = []
        wtr = 0
        rapid = 0
        details: dict[UUID, AnswerDetail] = {}
        for a in answers:
            qv = _need(qb.get_version(self.db, a.question_version_id), "question")
            a.is_correct = marking.mark_typed(qv.answer_type, a.answer, qb.answer_key(qv),
                                              qb.accepted_answers(qv))
            d = self._detail_for("loop", a.id)
            quick = integrity.rapid_guess(d.time_ms if d else None)
            if d is not None:
                d.rapid_guess = quick
                details[a.id] = d
            rapid += int(quick)
            wtr += a.wrong_to_right
            marked.append(attainment.MarkedAnswer(a.standard_id, a.is_correct, quick))
        # Unanswered questions count as not correct: a skipped item is not evidence of mastery.
        answered = {a.question_version_id for a in answers}
        for it in s.items:
            if UUID(it["q"]) not in answered:
                marked.append(attainment.MarkedAnswer(UUID(it["s"]), False))
        sig = integrity.sitting_integrity(len(answers), rapid, wtr)
        for a in answers:
            if sig.implausible_changes and a.wrong_to_right and a.id in details:
                details[a.id].implausible_change = True
        s.integrity = {"version": sig.version, "answered": sig.answered,
                       "unanswered": len(s.items) - len(answers), "rapid_guesses": rapid,
                       "wrong_to_right": wtr, "implausible_changes": sig.implausible_changes}
        w = _need(self.db.get(Window, _need(s.window_id, "window")), "window")
        f = _need(self.db.get(Form, _need(s.form_id, "form")), "form")
        profile = bands.profile(w.measurement_profile)
        tier = evidence.Tier(s.tier)
        ok = evidence.reportable(tier, profile.provenance, Provenance(f.provenance))
        results = attainment.score(marked, profile)
        for r in results:
            self.db.add(Attainment(
                organisation_id=s.organisation_id, pupil_id=s.pupil_id, sitting_id=s.id,
                window_id=s.window_id, standard_id=r.standard_id, tier=tier.value,
                reportable=ok and not sig.implausible_changes, n=r.n, correct=r.correct,
                excluded=r.excluded, share=r.share, lower=r.lower, upper=r.upper, band=r.band,
                band_best=r.band_best, band_worst=r.band_worst, below_minimum=r.below_minimum,
                low_n=r.low_n, method_version=r.method_version, profile_key=r.profile_key,
                settings_fingerprint=s.settings_fingerprint))
        self.db.flush()
        self._check_evidence(s, results, reported=ok and not sig.implausible_changes, now=now)
        if s.kind == "diagnostic":
            self._suggest_focus(s, results, profile, now)
        elif s.kind == "recheck":
            self._update_focus_after_recheck(s, results, now)
        self.db.flush()
        return s

    # ---- continuous assessment: every closed sitting feeds the pupil's evidence record -----

    def _hand_on(self, s: Sitting, scores: dict[UUID, float], source: EvidenceSource,
                 method: str, now: datetime) -> None:
        tags = {st.id: st for st in self.items.standards_by_id(list(scores))}
        events = [EvidenceEvent(pupil_id=s.pupil_id, standard_code=tags[sid].code,
                                framework_id=tags[sid].framework_id, source=source,
                                score=round(min(1.0, max(0.0, sc)), 4), at=now,
                                organisation_id=s.organisation_id, origin_kind="ws4.sitting",
                                origin_id=s.id, method=method)
                  for sid, sc in sorted(scores.items(), key=lambda kv: str(kv[0]))
                  if sid in tags]
        if events:
            record_evidence(self.db, events)

    def _practice_evidence(self, s: Sitting, now: datetime) -> None:
        """Practice is evidence for the pupil's own pathway and study aids, never for reports
        (contracts.evidence: PRACTICE is not a reported source)."""
        tally: dict[UUID, list[int]] = {}
        for a in self.db.scalars(select(Answer).where(Answer.sitting_id == s.id)):
            if a.is_correct is None:
                continue
            t = tally.setdefault(a.standard_id, [0, 0])
            t[0] += int(a.is_correct)
            t[1] += 1
        self._hand_on(s, {sid: r / n for sid, (r, n) in tally.items() if n},
                      EvidenceSource.PRACTICE, "ws4.practice-share-v1", now)

    def _check_evidence(self, s: Sitting, results: Sequence[attainment.StandardResult], *,
                        reported: bool, now: datetime) -> None:
        """A check result is supervised evidence only where WS4 marked it reportable (official
        standards and bands, supervised window, no implausible changes). Otherwise it still
        helps the pupil's pathway, as practice."""
        scores = {r.standard_id: r.share for r in results if r.share is not None}
        if not scores:
            return
        source = EvidenceSource.SUPERVISED if reported else EvidenceSource.PRACTICE
        self._hand_on(s, scores, source, results[0].method_version, now)

    def _suggest_focus(self, s: Sitting, results: Sequence[attainment.StandardResult],
                       profile: bands.BandProfile, now: datetime) -> None:
        chain = self.directory.scope_chain(s.class_id)
        count = self._int("loop.focus_standards_per_pupil", chain)
        prereq = {r.standard_id: list(self.items.prerequisites(r.standard_id)) for r in results}
        chosen = planning.focus_for(results, profile, count, prereq)
        one_at_a_time(self.db, f"focus:{s.pupil_id}")
        current = self._active_focus(s.organisation_id, s.pupil_id, s.subject)
        if any(f.set_by == "teacher" for f in current):
            return  # the teacher has set this pupil's focus: Rasikh does not override it
        for f in current:
            f.status, f.updated_at = "removed", now
        self.db.flush()
        for pos, fo in enumerate(chosen, start=1):
            self.db.add(FocusStandard(
                organisation_id=s.organisation_id, pupil_id=s.pupil_id,
                standard_id=fo.standard_id, subject=s.subject, from_sitting_id=s.id,
                position=pos, reason=fo.reason,
                set_by="rasikh", plan_version=planning.PLAN_VERSION, updated_at=now))

    def _update_focus_after_recheck(self, s: Sitting,
                                    results: Sequence[attainment.StandardResult],
                                    now: datetime) -> None:
        met = {r.standard_id for r in results if r.band is not None and not r.below_minimum
               and not r.low_n}
        for f in self._active_focus(s.organisation_id, s.pupil_id, s.subject):
            if f.standard_id in met:
                f.status, f.updated_at = "met", now

    def _active_focus(self, organisation_id: UUID, pupil_id: UUID,
                      subject: str) -> list[FocusStandard]:
        stmt = scoped(select(FocusStandard).where(FocusStandard.pupil_id == pupil_id,
                                                  FocusStandard.subject == subject,
                                                  FocusStandard.status == "active"),
                      FocusStandard.organisation_id, {organisation_id})
        return list(self.db.scalars(stmt.order_by(FocusStandard.position)))

    def _latest_check_results(self, organisation_id: UUID, pupil_id: UUID,
                              subject: str) -> list[attainment.StandardResult]:
        latest = self.db.scalar(scoped(
            select(Sitting.id).where(Sitting.pupil_id == pupil_id, Sitting.subject == subject,
                                     Sitting.kind.in_(("diagnostic", "recheck")),
                                     Sitting.status != "in_progress"),
            Sitting.organisation_id, {organisation_id}).order_by(Sitting.ended_at.desc()).limit(1))
        if latest is None:
            return []
        rows = self.db.scalars(select(Attainment).where(Attainment.sitting_id == latest))
        return [_result(r) for r in rows]

    def my_focus(self, pupil_id: UUID, class_id: UUID,
                 subject: str) -> list[FocusStandard]:
        c = self._require_pupil(pupil_id, class_id)
        return self._active_focus(c.organisation_id, pupil_id, subject)

    def pupil_focus(self, actor_id: UUID, class_id: UUID, pupil_id: UUID,
                    subject: str) -> list[FocusStandard]:
        """Staff: the pupil's current focus in one subject."""
        c = self._require_staff(actor_id, class_id)
        self._require_pupil(pupil_id, class_id)
        return self._active_focus(c.organisation_id, pupil_id, subject)

    def set_focus(self, actor_id: UUID, class_id: UUID, pupil_id: UUID,
                  standard_ids: Sequence[UUID], now: datetime,
                  subject: str | None = None) -> list[FocusStandard]:
        """The teacher decides: replace the pupil's focus in one subject (the standards'
        subject; name it to clear a subject's focus with an empty list). Other subjects'
        focus is left alone. Idempotent for the same list."""
        c = self._require_staff(actor_id, class_id)
        self._require_pupil(pupil_id, class_id)
        if not 0 <= len(standard_ids) <= 5 or len(set(standard_ids)) != len(standard_ids):
            raise Refused("up to five different standards")
        if standard_ids:
            found = self._subject_of(standard_ids)
            if subject is not None and subject != found:
                raise Refused(f"these standards are {found}, not {subject}")
            subject = found
        elif subject is None:
            raise Refused("name the subject whose focus to clear")
        else:
            _require_subject(subject)
        one_at_a_time(self.db, f"focus:{pupil_id}")
        current = self._active_focus(c.organisation_id, pupil_id, subject)
        if [f.standard_id for f in current] == list(standard_ids) and all(
                f.set_by == "teacher" for f in current):
            return current
        for f in current:
            f.status, f.updated_at = "removed", now
        self.db.flush()
        for pos, sid in enumerate(standard_ids, start=1):
            self.db.add(FocusStandard(
                organisation_id=c.organisation_id, pupil_id=pupil_id, standard_id=sid,
                subject=subject, position=pos, reason="teacher", set_by="teacher",
                set_by_user=actor_id, plan_version=planning.PLAN_VERSION, updated_at=now))
        self.db.flush()
        return self._active_focus(c.organisation_id, pupil_id, subject)

    def results(self, pupil_id: UUID, sitting_id: UUID) -> dict[str, Any]:
        """A pupil's own results after a check: band and range per standard, never a rank."""
        s = self._sitting_for(pupil_id, sitting_id)
        if s.status == "in_progress":
            raise Refused("results come when the check is finished")
        rows = self.db.scalars(select(Attainment).where(Attainment.sitting_id == s.id))
        return {"sitting_id": str(s.id), "standards": [_public(r) for r in rows]}

    def class_picture(self, actor_id: UUID, class_id: UUID, window_id: UUID) -> dict[str, Any]:
        """The teacher's view after a check: per standard, how many pupils in each band; the
        suggested small groups; and who needs a re-check. Pupils are listed by id in a fixed
        order, never ranked (ADR 0003)."""
        c = self._require_staff(actor_id, class_id)
        stmt = scoped(select(Attainment).join(Sitting, Sitting.id == Attainment.sitting_id)
                      .where(Sitting.class_id == class_id, Attainment.window_id == window_id),
                      Attainment.organisation_id, {c.organisation_id})
        rows = list(self.db.scalars(stmt))
        by_std: dict[UUID, dict[int, int]] = {}
        for r in rows:
            if r.band is not None:
                cell = by_std.setdefault(r.standard_id, {})
                cell[r.band] = cell.get(r.band, 0) + 1
        pupils = sorted({r.pupil_id for r in rows}, key=str)
        w = self.db.get(Window, window_id)
        subject = w.subject if w else "arabic"
        focus = {p: [planning.Focus(f.standard_id, f.reason)
                     for f in self._active_focus(c.organisation_id, p, subject)]
                 for p in pupils}
        profile = bands.profile(w.measurement_profile) if w else None
        return {
            "class_id": str(class_id), "window_id": str(window_id), "sat": len(pupils),
            "roster": len(self.directory.pupils_in(class_id)),
            "profile": profile.key if profile else None,
            "placeholder_note": profile.note if profile and
            profile.provenance is not Provenance.OFFICIAL else None,
            "reportable": bool(rows) and all(r.reportable for r in rows),
            "bands_by_standard": {str(k): {str(b): n for b, n in sorted(v.items())}
                                  for k, v in sorted(by_std.items(), key=lambda kv: str(kv[0]))},
            "groups": [{"standard_id": str(g.standard_id), "pupils": [str(p) for p in g.pupils]}
                       for g in planning.suggest_groups(focus)],
            "needs_recheck": [str(p) for p in pupils
                              if any(r.below_minimum for r in rows if r.pupil_id == p)],
        }

    # ---- reads and writes for the learner profile (WS9) ----------------------------------
    # WS9 (learner_intelligence) builds each pupil's study profile from these. Callers have
    # already authorised the person; these take an organisation id and stay inside it.

    def evidence_for(self, organisation_id: UUID, pupil_ids: Sequence[UUID],
                     since: datetime, subject: str | None = None) -> list[EvidenceRow]:
        """Every marked answer of these pupils since `since`, practice and checks alike, with
        its tier. Practice rows are study aids only: they may plan practice, never be reported
        (`evidence.require_reported`)."""
        if not pupil_ids:
            return []
        stmt = scoped(
            select(Answer, Sitting.pupil_id, Sitting.tier, Sitting.kind, AnswerDetail)
            .join(Sitting, Sitting.id == Answer.sitting_id)
            .outerjoin(AnswerDetail, (AnswerDetail.answer_source == "loop")
                       & (AnswerDetail.answer_id == Answer.id))
            .where(Sitting.pupil_id.in_(list(pupil_ids)), Answer.is_correct.is_not(None),
                   Answer.last_changed_at >= since,
                   *([Sitting.subject == subject] if subject else [])),
            Answer.organisation_id, {organisation_id})
        rows = self.db.execute(stmt.order_by(Answer.last_changed_at, Answer.id)).all()
        difficulty = qb.difficulties(self.db, {r[0].question_version_id for r in rows})
        return [EvidenceRow(
            pupil_id=pid, standard_id=a.standard_id, question_version_id=a.question_version_id,
            is_correct=bool(a.is_correct), tier=tier, kind=kind, at=a.last_changed_at,
            difficulty=difficulty.get(a.question_version_id), hints_used=d.hints_used if d else 0,
            time_ms=d.time_ms if d else None, rapid_guess=bool(d and d.rapid_guess),
            confidence=d.confidence if d else None)
            for a, pid, tier, kind, d in rows]

    def check_results_for(self, organisation_id: UUID, pupil_ids: Sequence[UUID],
                          subject: str | None = None) -> list[CheckResult]:
        """Per-standard results of finished check sittings (never practice), oldest first."""
        if not pupil_ids:
            return []
        stmt = scoped(
            select(Attainment, Sitting.kind, Sitting.ended_at)
            .join(Sitting, Sitting.id == Attainment.sitting_id)
            .where(Attainment.pupil_id.in_(list(pupil_ids)),
                   Attainment.tier.in_([t.value for t in evidence.REPORTED_TIERS]),
                   Sitting.status != "in_progress",
                   *([Sitting.subject == subject] if subject else [])),
            Attainment.organisation_id, {organisation_id})
        rows = self.db.execute(stmt.order_by(Sitting.ended_at, Attainment.id)).all()
        return [CheckResult(r.pupil_id, r.sitting_id, r.window_id, kind, ended, r.standard_id,
                            r.tier, r.n, r.share, r.band, r.below_minimum, r.low_n,
                            r.profile_key, r.method_version)
                for r, kind, ended in rows if ended is not None]

    def recent_assignments(self, class_id: UUID, since: datetime) -> list[dict[str, Any]]:
        """The class's practice and checks open since `since`, newest first (for the class
        pulse's picker). No actor: the caller authorises."""
        c = self.directory.school_class(class_id)
        if c is None:
            return []
        rows = self.db.scalars(scoped(select(Assignment).where(
            Assignment.class_id == class_id, Assignment.closes_at >= since),
            Assignment.organisation_id, {c.organisation_id})
            .order_by(Assignment.opens_at.desc()).limit(30))
        return [{"id": str(a.id), "kind": a.kind, "subject": a.subject,
                 "opens_at": a.opens_at, "closes_at": a.closes_at} for a in rows]

    def live_answers(self, class_id: UUID, assignment_id: UUID, since: datetime
                     ) -> list[tuple[UUID, UUID, int, str, bool]]:
        """Marked answers on one of the class's assignments since `since`, oldest first, as
        (pupil, question version, position in the pupil's sitting, answer, correct). Check
        answers are only marked when the sitting closes, so live answers are mostly practice.
        No actor: the caller authorises."""
        c = self.directory.school_class(class_id)
        if c is None:
            return []
        rows = self.db.execute(scoped(
            select(Answer, Sitting.pupil_id, Sitting.items)
            .join(Sitting, Sitting.id == Answer.sitting_id)
            .where(Sitting.class_id == class_id, Sitting.assignment_id == assignment_id,
                   Answer.is_correct.is_not(None), Answer.last_changed_at >= since),
            Answer.organisation_id, {c.organisation_id})
            .order_by(Answer.last_changed_at, Answer.id)).all()
        out = []
        for a, pupil, items in rows:
            order = next((i for i, it in enumerate(items or [])
                          if it.get("q") == str(a.question_version_id)), 0)
            out.append((pupil, a.question_version_id, order + 1, a.answer, bool(a.is_correct)))
        return out

    def active_focus(self, organisation_id: UUID, pupil_id: UUID,
                     subject: str) -> list[FocusStandard]:
        return self._active_focus(organisation_id, pupil_id, subject)

    def apply_rasikh_focus(self, organisation_id: UUID, pupil_id: UUID, subject: str,
                           picks: Sequence[tuple[UUID, str]], plan_version: str,
                           now: datetime) -> bool:
        """Replace Rasikh's suggested focus for a pupil in one subject with `picks` (standard
        id, reason). Never overrides a teacher: returns False and changes nothing if the
        teacher has set this pupil's focus in the subject. Idempotent for the same picks."""
        if picks and self._subject_of([sid for sid, _ in picks]) != subject:
            raise Refused(f"focus picks must all be {subject} standards")
        one_at_a_time(self.db, f"focus:{pupil_id}")
        current = self._active_focus(organisation_id, pupil_id, subject)
        if any(f.set_by == "teacher" for f in current):
            return False
        if [(f.standard_id, f.reason, f.plan_version) for f in current] == [
                (sid, reason, plan_version) for sid, reason in picks]:
            return True
        for f in current:
            f.status, f.updated_at = "removed", now
        self.db.flush()
        for pos, (sid, reason) in enumerate(picks, start=1):
            self.db.add(FocusStandard(
                organisation_id=organisation_id, pupil_id=pupil_id, standard_id=sid,
                subject=subject, position=pos, reason=reason, set_by="rasikh",
                plan_version=plan_version,
                updated_at=now))
        self.db.flush()
        return True

    # ---- tracks ----------------------------------------------------------------------------

    def set_track(self, actor_id: UUID, class_id: UUID, pupil_id: UUID, subject: str,
                  track: tracks.Track, reason: str, now: datetime) -> TrackChange:
        c = self._require_staff(actor_id, class_id)
        self._require_pupil(pupil_id, class_id)
        _require_subject(subject)
        if track.value not in subjects.get(subject).tracks:
            raise Refused(f"{subject} has no {track.value} track: only Arabic has tracks")
        offered = str(self.setting("loop.arabic_tracks_offered",
                                   self.directory.scope_chain(class_id)))
        try:
            tracks.check_track(track, offered, reason)
        except tracks.TrackRefused as e:
            raise Refused(str(e)) from e
        current = self.current_track(c.organisation_id, pupil_id, subject)
        if current is not None and current.track == track.value:
            return current  # idempotent: no new history row for the same track
        t = TrackChange(organisation_id=c.organisation_id, pupil_id=pupil_id, subject=subject,
                        track=track.value, method=tracks.TrackMethod.SCHOOL.value,
                        reason=reason.strip(), set_by=actor_id)
        t.set_at = now
        self.db.add(t)
        self.db.flush()
        return t

    def pupil_track(self, actor_id: UUID, class_id: UUID, pupil_id: UUID,
                    subject: str) -> tuple[TrackChange | None, str]:
        """Staff: the pupil's current track in a subject and the school's "tracks offered"
        setting (both | native | additional)."""
        c = self._require_staff(actor_id, class_id)
        self._require_pupil(pupil_id, class_id)
        return (self.current_track(c.organisation_id, pupil_id, subject),
                str(self.setting("loop.arabic_tracks_offered",
                                 self.directory.scope_chain(class_id))))

    def current_track(self, organisation_id: UUID, pupil_id: UUID,
                      subject: str) -> TrackChange | None:
        stmt = scoped(select(TrackChange).where(TrackChange.pupil_id == pupil_id,
                                                TrackChange.subject == subject),
                      TrackChange.organisation_id, {organisation_id})
        return self.db.scalar(stmt.order_by(TrackChange.set_at.desc(),
                                            TrackChange.id.desc()).limit(1))


# ---- helpers ---------------------------------------------------------------------------------

def _require_subject(subject: str) -> None:
    try:
        subjects.require_loop(subject)
    except (subjects.UnknownSubject, subjects.NotInLoop) as e:
        raise Refused(str(e)) from None


def _need[T](x: T | None, what: str) -> T:
    if x is None:
        raise NotFound(what)
    return x


def _chain_field(level: Level) -> str:
    return {Level.NATION: "nation", Level.REGION: "region", Level.SCHOOL: "school"}[level]


def _rules(w: Window) -> WindowRules:
    return WindowRules(WindowKind(w.kind), Level(w.scope_level), w.opens_at, w.closes_at,
                       w.supervised, w.locked, w.measurement_profile)


def _own_answer(a: Answer | None) -> dict[str, Any]:
    """What the pupil gave last time, so a reopened check shows it and the next change is saved
    (a lower revision counts as a repeat). Never says whether it was right."""
    return {} if a is None else {"answer": a.answer, "revision": a.revision}


def _hint_key(sitting_id: UUID, question_version_id: UUID) -> UUID:
    """Hints can be taken before an answer exists, so they are counted on a key derived from the
    sitting and question, then copied onto the answer's detail row."""
    from uuid import uuid5

    return uuid5(sitting_id, f"hint:{question_version_id}")


def _result(r: Attainment) -> attainment.StandardResult:
    return attainment.StandardResult(
        r.standard_id, r.n, r.correct, r.excluded, r.share, r.lower, r.upper, r.band,
        r.band_best, r.band_worst, r.below_minimum, r.low_n, r.method_version, r.profile_key)


def _public(r: Attainment) -> dict[str, Any]:
    p = bands.profile(r.profile_key)
    return {"standard_id": str(r.standard_id), "band": r.band,
            "band_range": [r.band_best, r.band_worst], "answers_scored": r.n,
            "too_few_answers": r.low_n, "below_minimum": r.below_minimum,
            "method_version": r.method_version, "profile": r.profile_key,
            "placeholder_note": p.note if p.provenance is not Provenance.OFFICIAL else None}
