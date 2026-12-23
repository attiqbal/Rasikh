"""Questions written by a school or an authority, and the checks built from them (22 December
audit: the learning loop had no way to get a question for any Qatar subject).

- A teacher, school leader or school admin writes questions for their school; an authority admin
  writes them for every school below. Each is tied to one or more curriculum standards.
- A second person checks a question before pupils see it (setting `questions.second_check`).
- A question is either for practice or kept for checks, from the day it is written, so a pupil
  never practises a question that later decides a result.
- A check is built from the "check" questions as two parallel forms with its dates, in one step.
  Its forms are Rasikh's or the school's own, never "official", unless the nation made them.

One school's questions are never shown to another. Anything a caller may not see is NotFound.
"""

import hashlib
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.modules.interop import qti
from app.modules.learning_loop import forms
from app.modules.learning_loop.models import Form, FormItem, Window
from app.modules.learning_loop.service import LearningLoopService
from app.modules.learning_loop.windows import WindowKind
from app.modules.policy.store import ScopeChain
from app.modules.question_bank import authoring as bank
from app.modules.question_bank.importer import hash_of as content_hash
from app.modules.question_bank.models import Question, QuestionVersion
from app.modules.school_questions import content as qc
from app.modules.school_questions.content import Draft, Invalid
from app.modules.schools.access import Actor
from app.modules.schools.models import SchoolClass
from app.modules.schools.service import Schools
from app.modules.schools.store import DbSettingStore, UnknownScope, chain_for
from app.modules.standards import subjects
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import SqlStandardsService, Standard
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

WRITERS = frozenset({Role.SCHOOL_ADMIN, Role.SCHOOL_LEADER, Role.TEACHER})
STATUSES = ("draft", "in_review", "published", "retired")
MAX_CHECK_STANDARDS = 10


class NotFound(LookupError):
    pass


@dataclass(frozen=True)
class Place:
    """Where the person is working: the school or authority, and what they may do there."""

    level: Level
    id: UUID
    chain: ScopeChain
    leads: bool  # may change anyone's question and set up checks

    @property
    def organisation_id(self) -> UUID | None:
        return self.id if self.level is Level.SCHOOL else None

    @property
    def scopes(self) -> list[UUID]:
        return list(self.chain.ids().values())


@dataclass
class SchoolQuestions:
    db: Session
    schools: Schools
    loop: LearningLoopService

    @property
    def standards(self) -> SqlStandardsService:
        return SqlStandardsService(self.db)

    # ---- who ---------------------------------------------------------------------------------

    def place(self, actor: Actor, level: Level, scope_id: UUID) -> Place:
        if level is Level.SCHOOL:
            ok = any(m.organisation_id == scope_id and m.role in WRITERS
                     for m in actor.memberships)
            leads = actor.leads_school(scope_id)
        else:
            ok = leads = level.is_authority and any(
                m.role is Role.AUTHORITY_ADMIN and m.scope_level is level
                and m.scope_id == scope_id for m in actor.memberships)
        if not ok:
            raise NotFound
        try:
            return Place(level, scope_id, chain_for(self.db, level, scope_id), leads)
        except UnknownScope:
            raise NotFound from None

    def second_check(self, place: Place) -> bool:
        store = DbSettingStore(self.db)
        return store.resolve("questions.second_check", place.chain).value is True

    def _mine(self, actor: Actor, question_id: str, *, change: bool = True
              ) -> tuple[Place, Question, QuestionVersion]:
        q = bank.owned(self.db, question_id)
        if q is None or q.scope_id is None or q.scope_level is None:
            raise NotFound
        place = self.place(actor, Level(q.scope_level), q.scope_id)
        qv = bank.latest(self.db, q.id)
        if qv is None:
            raise NotFound
        if change and not (place.leads or q.created_by == actor.person_id):
            raise Invalid("not_yours", "Only the person who wrote it or a school leader can "
                                       "change this question")
        return place, q, qv

    # ---- reading -----------------------------------------------------------------------------

    def _tags(self, version_ids: Sequence[UUID]) -> dict[UUID, list[Standard]]:
        return {vid: list(self.standards.standards_for_item(vid)) for vid in version_ids}

    def listing(self, actor: Actor, level: Level, scope_id: UUID, *, subject: str | None = None,
                grade: int | None = None, status: str | None = None) -> dict[str, Any]:
        """This place's questions (newest version of each) and those from the authorities above
        it, which can be read but not changed."""
        place = self.place(actor, level, scope_id)
        rows = bank.in_scopes(self.db, [place.id], subject=subject,
                              statuses=[status] if status else None)
        if len(place.scopes) > 1 and status in (None, "published"):
            above = [s for s in place.scopes if s != place.id]
            rows += bank.in_scopes(self.db, above, subject=subject, statuses=["published"])
        tags = self._tags([qv.id for _, qv in rows])
        if grade is not None:
            rows = [r for r in rows if any(s.grade == grade for s in tags[r[1].id])]
        live = bank.live(self.db, [q.id for q, _ in rows])
        notes = bank.last_notes(self.db, [qv.id for _, qv in rows if qv.status == "draft"])
        return {"second_check": self.second_check(place), "leads": place.leads,
                "level": level.name.lower(),
                "waiting": sum(1 for q, qv in rows if qv.status == "in_review"
                               and q.scope_id == place.id),
                "questions": [self._view(actor, place, q, qv, tags[qv.id], q.id in live,
                                         notes.get(qv.id)) for q, qv in rows]}

    def one(self, actor: Actor, question_id: str) -> dict[str, Any]:
        place, q, qv = self._mine(actor, question_id, change=False)
        return self._view(actor, place, q, qv, self._tags([qv.id])[qv.id],
                          q.id in bank.live(self.db, [q.id]),
                          bank.last_notes(self.db, [qv.id]).get(qv.id))

    def _view(self, actor: Actor, place: Place, q: Question, qv: QuestionVersion,
              tags: Sequence[Standard], live: bool, note: str | None) -> dict[str, Any]:
        c = qv.content
        own = q.scope_id == place.id
        author = q.created_by == actor.person_id
        change = own and (place.leads or author)
        level = next((k for k, v in reversed(qc.LEVELS.items()) if qv.difficulty >= v), "easy")
        return {
            "id": q.id, "version": qv.version, "status": qv.status, "live": live,
            "subject": q.domain, "use": q.use, "level": level,
            "mine": author, "from_above": not own,
            "stem": c["stem"], "options": c.get("options", []),
            "answers": c.get("accepted_answers") or [c["correct_answer"]],
            "passage": c.get("stimulus"), "explanation": c.get("explanation"),
            "hints": c.get("hints", []), "language": c.get("lang", "en"), "note": note or None,
            "standards": [{"id": str(s.id), "code": s.code, "grade": s.grade,
                           "text_ar": s.title_ar, "text_en": s.title_en} for s in tags],
            "can_change": change,
            "can_review": own and qv.status == "in_review"
            and not (author and self.second_check(place)),
        }

    def catalogue(self, actor: Actor, level: Level, scope_id: UUID, subject: str, grade: int
                  ) -> list[dict[str, Any]]:
        """Every standard of a subject and grade with how many questions this place has for it:
        ready for practice, and kept for checks."""
        place = self.place(actor, level, scope_id)
        return self._counts(place.scopes, subject, grade)

    def _counts(self, scopes: Sequence[UUID], subject: str, grade: int) -> list[dict[str, Any]]:
        std = self.standards
        out = []
        for f in std.frameworks_for(subject):
            for s in std.standards_for(f.id, grade):
                out.append({
                    "id": str(s.id), "code": s.code, "text_ar": s.title_ar,
                    "text_en": s.title_en, "stream": s.stream, "provenance": f.provenance.value,
                    "framework": f.code,
                    "practice": len(std.items_for_standard(s.id, scopes=scopes)),
                    "check": len(std.items_for_standard(s.id, scopes=scopes, use="check"))})
        return out

    def for_class(self, actor: Actor, class_id: UUID, subject: str) -> list[dict[str, Any]]:
        """The same counts for one class, for its teachers setting practice."""
        k = self.db.get(SchoolClass, class_id)
        if k is None or not actor.sees_class(k.organisation_id, class_id):
            raise NotFound
        chain = chain_for(self.db, Level.CLASS, class_id)
        return self._counts(list(chain.ids().values()), subject, k.grade)

    # ---- writing -----------------------------------------------------------------------------

    def _standards(self, ids: Sequence[UUID]) -> tuple[str, list[Standard]]:
        wanted = list(dict.fromkeys(ids))
        if not 1 <= len(wanted) <= qc.MAX_STANDARDS:
            raise Invalid("standard", f"Choose one to {qc.MAX_STANDARDS} standards")
        found = {s.id: s for s in self.standards.by_ids(wanted)}
        of = self.standards.subjects_of(wanted)
        if len(found) != len(wanted):
            raise Invalid("standard", "Choose standards from the list")
        if len(set(of.values())) != 1:
            raise Invalid("one_subject", "A question's standards belong to one subject")
        subject = next(iter(of.values()))
        try:
            subjects.require_loop(subject)
        except (subjects.UnknownSubject, subjects.NotInLoop) as exc:
            raise Invalid("subject", str(exc)) from None
        return subject, [found[i] for i in wanted]

    @staticmethod
    def _written(subject: str, d: Draft) -> bank.Written:
        return bank.Written(subject, d.answer_type, qc.LEVELS[d.level], d.content(), d.use)

    def write(self, actor: Actor, level: Level, scope_id: UUID, draft: Draft,
              standard_ids: Sequence[UUID], client_key: str) -> dict[str, Any]:
        place = self.place(actor, level, scope_id)
        qid = f"SQ-{_digest(place.id, f'{actor.person_id}|{client_key}')[:32]}"
        if bank.owned(self.db, qid) is not None:  # the same request again
            return self.one(actor, qid)
        subject, stds = self._standards(standard_ids)
        qv = self._store(actor, place, subject, qc.clean(draft), [s.id for s in stds], "draft",
                         question_id=qid)
        return self.one(actor, qv.question_id)

    def _store(self, actor: Actor, place: Place, subject: str, d: Draft,
               standard_ids: Sequence[UUID], status: str, question_id: str | None = None
               ) -> QuestionVersion:
        qv = bank.create(self.db, self._written(subject, d), scope_level=int(place.level),
                         scope_id=place.id, organisation_id=place.organisation_id,
                         author=actor.person_id, status=status, question_id=question_id)
        self.standards.link_item(qv.id, standard_ids, primary=standard_ids[0])
        return qv

    def change(self, actor: Actor, question_id: str, draft: Draft, standard_ids: Sequence[UUID]
               ) -> dict[str, Any]:
        _, q, qv = self._mine(actor, question_id)
        d = qc.clean(draft)
        subject, stds = self._standards(standard_ids)
        if (d.use != q.use or subject != q.domain) and qv.version > 1 or \
                (qv.status in ("published", "retired") and (d.use != q.use
                                                            or subject != q.domain)):
            raise Invalid("fixed_use", "Pupils may have seen this question, so its subject and "
                                       "use stay as they are. Write a new question instead")
        new = bank.revise(self.db, q, self._written(subject, d))
        ids = [s.id for s in stds]
        self.standards.link_item(new.id, ids, primary=ids[0])
        return self.one(actor, q.id)

    def submit(self, actor: Actor, question_id: str, now: datetime) -> dict[str, Any]:
        """Ready: to a second person, or straight to pupils where the school needs no second
        check. Idempotent."""
        place, q, qv = self._mine(actor, question_id)
        if qv.status in ("draft", "in_review"):
            if self.second_check(place):
                qv.status = "in_review"
                self.db.flush()
            else:
                bank.publish(self.db, qv, now)
        return self.one(actor, q.id)

    def review(self, actor: Actor, question_ids: Sequence[str], accept: bool, note: str | None,
               now: datetime) -> int:
        """A second person accepts questions, or sends them back with a note. Returns how many
        changed; one already decided the same way is left as it is."""
        done = 0
        for qid in dict.fromkeys(question_ids):
            place, q, qv = self._mine(actor, qid, change=False)
            if qv.status != "in_review":
                continue
            if q.created_by == actor.person_id and self.second_check(place):
                raise Invalid("own_question", "Someone else checks a question you wrote")
            if not accept and not (note or "").strip():
                raise Invalid("say_why", "Say what to change, so the writer can fix it")
            bank.add_review(self.db, qv, actor.person_id, accept, (note or "").strip() or None)
            if accept:
                bank.publish(self.db, qv, now)
            else:
                qv.status = "draft"
                self.db.flush()
            done += 1
        return done

    def retire(self, actor: Actor, question_id: str, now: datetime) -> None:
        """Take a question away from pupils (or drop a draft). Past answers keep it. Idempotent."""
        _, q, _ = self._mine(actor, question_id)
        bank.retire(self.db, q.id, now)

    # ---- import ------------------------------------------------------------------------------

    def import_file(self, actor: Actor, level: Level, scope_id: UUID, filename: str, data: bytes,
                    use: str) -> dict[str, Any]:
        """Questions from a CSV spreadsheet or a QTI 3 package. Good rows wait for a check; each
        bad row is reported with its line. Importing the same file twice adds nothing."""
        place = self.place(actor, level, scope_id)
        if not data or len(data) > qc.MAX_BYTES:
            raise Invalid("file", "The file is empty or larger than 5 MB")
        parsed = self._read_qti(filename, data, use) \
            if filename.lower().endswith((".zip", ".xml")) else qc.read_csv(data)
        known = self.standards.by_codes([c for r in parsed.rows for c in r.codes])
        ready: list[tuple[Draft, str, list[UUID]]] = []
        for r in parsed.rows:
            try:
                ids = []
                for code in r.codes:
                    match = [s for s in known.get(code, []) if self._in_loop(s.id)]
                    if not match:
                        raise Invalid("unknown_standard", f"No standard has the code {code}",
                                      value=code)
                    ids.append(match[0].id)
                subject, stds = self._standards(ids)
                ready.append((r.draft, subject, [s.id for s in stds]))
            except Invalid as exc:
                parsed.fail(r.line, exc)
        hashes = [content_hash(d.content()) for d, _, _ in ready]
        seen = bank.known_hashes(self.db, place.id, hashes)
        added = 0
        for (d, subject, ids), digest in zip(ready, hashes, strict=True):
            if digest in seen:
                continue
            seen.add(digest)
            self._store(actor, place, subject, d, ids, "in_review")
            added += 1
        return {"added": added, "already_there": len(ready) - added,
                "errors": sorted(parsed.errors, key=lambda e: (str(type(e["line"])), e["line"]))}

    def export(self, actor: Actor, level: Level, scope_id: UUID) -> bytes:
        """This place's own published questions as a QTI 3 package, answers and standards
        included, so they can move to another system. Questions kept for checks come out only
        for leaders."""
        place = self.place(actor, level, scope_id)
        rows = [(q, qv) for q, qv in bank.in_scopes(self.db, [place.id], subject=None,
                                                    statuses=["published"])
                if place.leads or q.use != "check"]
        tags = self._tags([qv.id for _, qv in rows])
        codes = {f.id: f.code for f in self.standards.frameworks()}
        out = []
        for q, qv in rows:
            stds = tags[qv.id]
            c = qv.content
            if c.get("stimulus"):  # QTI items here have one text: the passage leads it
                c = {**c, "stem": f"{c['stimulus']}\n\n{c['stem']}"}
            out.append(qti.from_engine(q.id, qv.version, qv.answer_type, c,
                                       [s.code for s in stds],
                                       codes.get(stds[0].framework_id) if stds else None))
        return qti.package(out)

    def _in_loop(self, standard_id: UUID) -> bool:
        s = self.standards.subjects_of([standard_id]).get(standard_id)
        return s in subjects.LOOP_SUBJECTS

    @staticmethod
    def _read_qti(filename: str, data: bytes, use: str) -> qc.Parsed:
        try:
            result = qti.read(filename, data)
        except qti.QtiError as exc:
            raise Invalid("qti", str(exc)) from exc
        out = qc.Parsed()
        for e in result.errors:
            out.errors.append({"line": str(e.get("file", "")), "code": "qti",
                               "message": str(e.get("error", ""))})
        for item in result.items:
            try:
                if not item.standard_codes:
                    raise Invalid("standard", "The question names no standard")
                d = qc.from_qti(item.stem, item.options, item.correct, item.language)
                out.rows.append(qc.Row(0, item.standard_codes, replace(d, use=use)))
            except (Invalid, ValueError) as exc:
                bad = exc if isinstance(exc, Invalid) else Invalid("qti", str(exc))
                out.fail(item.identifier, bad)
        return out

    # ---- checks ------------------------------------------------------------------------------

    def checks(self, actor: Actor, level: Level, scope_id: UUID) -> list[dict[str, Any]]:
        """The checks this place has set up, newest first."""
        place = self.place(actor, level, scope_id)
        rows = self.db.scalars(select(Window).where(
            Window.scope_id == place.id, Window.deleted_at.is_(None))
            .order_by(Window.opens_at.desc()).limit(100))
        return [self._check_view(w) for w in rows]

    def _check_view(self, w: Window) -> dict[str, Any]:
        n = self.db.execute(
            select(func.count(func.distinct(FormItem.question_version_id)),
                   func.count(func.distinct(FormItem.standard_id)))
            .where(FormItem.form_id.in_(forms_of(w.form_set_key)))).one()
        return {"id": str(w.id), "kind": w.kind, "subject": w.subject, "grade": w.grade,
                "opens_at": w.opens_at.isoformat(), "closes_at": w.closes_at.isoformat(),
                "supervised": w.supervised, "locked": w.locked,
                "questions": n[0] // 2, "standards": n[1]}

    def set_up_check(self, actor: Actor, level: Level, scope_id: UUID, *, kind: WindowKind,
                     standard_ids: Sequence[UUID], per_standard: int, opens_at: datetime,
                     closes_at: datetime, supervised: bool, locked: bool,
                     repeat_of: UUID | None, client_key: str) -> dict[str, Any]:
        """Build the two forms and open the dates in one step. A re-check repeats an earlier
        check: each pupil gets the form they did not sit, on the standards they missed."""
        place = self.place(actor, level, scope_id)
        if not place.leads:
            raise Invalid("leaders_only", "A school leader or admin sets up checks")
        made = self.db.scalar(select(Window).where(Window.scope_id == place.id,
                                                   Window.client_key == client_key))
        if made is not None:
            return self._check_view(made)
        if kind is WindowKind.RECHECK:
            first = self.db.get(Window, repeat_of) if repeat_of else None
            if first is None or first.scope_id != place.id or first.deleted_at is not None:
                raise Invalid("repeat_of", "Choose the check this one repeats")
            subject, grade, set_key = first.subject, first.grade, first.form_set_key
        else:
            subject, grade, set_key = self._build(actor, place, standard_ids, per_standard,
                                                  client_key)
        w = self.loop.create_window(
            actor.person_id, level=level, scope_id=place.id, kind=kind, subject=subject,
            grade=grade, opens_at=opens_at, closes_at=closes_at, supervised=supervised,
            locked=locked, form_set_key=set_key, client_key=client_key)
        return self._check_view(w)

    def _build(self, actor: Actor, place: Place, standard_ids: Sequence[UUID],
               per_standard: int, client_key: str) -> tuple[str, int, str]:
        ids = list(dict.fromkeys(standard_ids))
        if not 1 <= len(ids) <= MAX_CHECK_STANDARDS or not 1 <= per_standard <= 5:
            raise Invalid("check_size", f"Choose one to {MAX_CHECK_STANDARDS} standards and one "
                                        f"to five questions on each")
        if len(ids) * per_standard > forms.MAX_DIAGNOSTIC_ITEMS:
            raise Invalid("check_size", f"A check has at most {forms.MAX_DIAGNOSTIC_ITEMS} "
                                        f"questions")
        subjects_of = self.standards.subjects_of(ids)
        stds = self.standards.by_ids(ids)
        grades = {s.grade for s in stds}
        if len(stds) != len(ids) or len(set(subjects_of.values())) != 1 or len(grades) != 1:
            raise Invalid("one_subject", "A check covers one subject and one grade")
        used = Counter({q: n for q, n in self.db.execute(
            select(FormItem.question_version_id, func.count())
            .group_by(FormItem.question_version_id))})
        taken: set[UUID] = set()
        pool: dict[UUID, list[UUID]] = {}
        short = []
        need = 2 * per_standard
        for s in stds:
            free = [q for q in self.standards.items_for_standard(
                s.id, scopes=place.scopes, use="check") if q not in taken]
            free.sort(key=lambda q: used[q])  # the least used first, so checks do not repeat
            if len(free) < need:
                short.append({"id": str(s.id), "code": s.code, "have": len(free), "need": need})
            pool[s.id] = free[:need]
            taken.update(pool[s.id])
        if short:
            raise Invalid("too_few", "Some standards need more questions kept for checks",
                          standards=short)
        subject, grade = next(iter(subjects_of.values())), next(iter(grades))
        set_key = f"{place.level.name.lower()}-{_digest(place.id, client_key)}"
        self.loop.build_forms(
            set_key, subject, grade, None, pool, {}, per_standard,
            Provenance.OFFICIAL if place.level is Level.NATION
            else Provenance.UNOFFICIAL_MAPPING)
        return subject, grade, set_key

    def drop_check(self, actor: Actor, level: Level, scope_id: UUID, window_id: UUID,
                   now: datetime) -> None:
        """Before it opens only, by the place that made it."""
        place = self.place(actor, level, scope_id)
        w = self.db.get(Window, window_id)
        if w is None or w.scope_id != place.id or not place.leads:
            raise NotFound
        if w.deleted_at is None:
            self.loop.delete_window(actor.person_id, window_id, level, scope_id, now)


def forms_of(set_key: str) -> Select[UUID]:
    return select(Form.id).where(Form.set_key == set_key)


def _digest(scope_id: UUID, client_key: str) -> str:
    return hashlib.sha256(f"{scope_id}|{client_key}".encode()).hexdigest()[:40]
