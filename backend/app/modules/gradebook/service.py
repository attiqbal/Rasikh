"""Gradebook service (B3): the only way other modules and the API use the gradebook.

Rules this service keeps (each has a test):
- Marks enter the gradebook only when a teacher releases feedback (assignments service) or sets a
  status (missing, excused). Every create and change writes an audit row with who, when, before,
  after and, for a change, the reason. Audit rows are never updated.
- Staff see their own classes; a pupil sees only their own released marks; a linked parent sees
  only their own child's, each behind a setting. Nobody sees a rank, and pupils and parents never
  see a class average.
- mastery-v1 is deterministic: a pupil's share of the points available on a standard across the
  marked work tagged to it. The teacher-set mastery bar (`gradebook.mastery_bar_percent`) splits
  pupils into "secure" and "not yet"; code suggests remedial (catch-up) and enrichment groups and
  the teacher confirms them (MOE-8). Groups are teaching plans, never labels shown to children.
- Term results (LIC-1 criterion 3.2) leave this module as aggregates only.
"""

from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.assignments.access import (
    Forbidden,
    NotFound,
    Refused,
    require_parent,
    require_pupil,
    require_staff,
)
from app.modules.assignments.ports import Directory, Standards
from app.modules.contracts.privacy import log_access
from app.modules.gradebook.models import REASON_MAX, AuditRow, Entry, Group
from app.modules.learning_loop.service import LearningLoopService
from app.modules.learning_loop.wellbeing import SCHOOL_TZ
from app.modules.policy.store import ScopeChain
from app.modules.tenancy.query import scoped

MASTERY_VERSION = "mastery-v1"
GROUP_KINDS = ("catch_up", "enrichment")
MIN_TERM_PUPILS = 5  # term aggregates with fewer pupils show counts only


@dataclass(frozen=True)
class AssignmentInfo:
    """What the gradebook needs to know about an assignment (the assignments service builds
    these; the gradebook never reads assignment tables)."""

    id: UUID
    class_id: UUID
    organisation_id: UUID
    title: str
    kind: str
    subject: str
    standard_ids: tuple[UUID, ...]
    max_points: int | None
    due_at: datetime
    status: str
    supervised: bool = False
    task_tags: tuple[str, ...] = ()


class AssignmentCatalog(Protocol):
    def for_class(self, class_id: UUID) -> Sequence[AssignmentInfo]: ...
    def for_organisation(self, organisation_id: UUID) -> Sequence[AssignmentInfo]: ...


@dataclass(frozen=True)
class Mark:
    points: int | None
    max_points: int | None
    by_standard: dict[str, list[int]]
    method_version: str


def _snapshot(e: Entry) -> dict[str, Any]:
    return {"status": e.status, "points": e.points, "max_points": e.max_points,
            "by_standard": e.by_standard, "source": e.source,
            "method_version": e.method_version}


def entry_json(e: Entry) -> dict[str, Any]:
    return {"id": str(e.id), "assignment_id": str(e.assignment_id), "pupil_id": str(e.pupil_id),
            "status": e.status, "points": e.points, "max_points": e.max_points,
            "percent": _pct(e.points, e.max_points), "source": e.source,
            "method_version": e.method_version, "updated_at": e.updated_at.isoformat()}


def group_json(g: Group) -> dict[str, Any]:
    return {"id": str(g.id), "kind": g.kind, "standard_id": str(g.standard_id),
            "bar_percent": g.bar_percent, "pupil_ids": list(g.pupil_ids), "status": g.status,
            "method_version": g.method_version, "created_at": g.created_at.isoformat(),
            "done_at": g.done_at.isoformat() if g.done_at else None}


def _pct(points: int | None, max_points: int | None) -> int | None:
    if points is None or not max_points:
        return None
    return round(100 * points / max_points)


def mastery(entries: Iterable[Entry],
            assignments: dict[UUID, AssignmentInfo]) -> dict[UUID, dict[UUID, tuple[int, int]]]:
    """mastery-v1: pupil -> standard -> (points, available) over marked entries. Criteria tied
    to standards count for those standards; a mark with no criterion standards counts for every
    standard the assignment is tagged to. Missing and excused work is left out."""
    out: dict[UUID, dict[UUID, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for e in entries:
        if e.status != "marked" or e.points is None:
            continue
        a = assignments.get(e.assignment_id)
        if a is None:
            continue
        if e.by_standard:
            for key, (pts, mx) in e.by_standard.items():
                cell = out[e.pupil_id][UUID(key)]
                cell[0] += pts
                cell[1] += mx
        else:
            for sid in a.standard_ids:
                cell = out[e.pupil_id][sid]
                cell[0] += e.points
                cell[1] += e.max_points
    return {p: {s: (v[0], v[1]) for s, v in by.items()} for p, by in out.items()}


@dataclass
class GradebookService:
    db: Session
    directory: Directory
    loop: LearningLoopService
    standards: Standards

    # ---- settings --------------------------------------------------------------------------

    def _chain(self, class_id: UUID) -> ScopeChain:
        return self.directory.scope_chain(class_id)

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self.loop.setting(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def bar(self, class_id: UUID) -> int:
        return self._int("gradebook.mastery_bar_percent", self._chain(class_id))

    def enrichment_bar(self, class_id: UUID) -> int:
        return max(self.bar(class_id),
                   self._int("gradebook.enrichment_bar_percent", self._chain(class_id)))

    # ---- writing marks ---------------------------------------------------------------------

    def _entry(self, organisation_id: UUID, assignment_id: UUID, pupil_id: UUID) -> Entry | None:
        return self.db.scalar(scoped(
            select(Entry).where(Entry.assignment_id == assignment_id, Entry.pupil_id == pupil_id),
            Entry.organisation_id, {organisation_id}))

    def _audit(self, e: Entry, action: str, before: dict[str, Any] | None, actor_id: UUID,
               reason: str | None) -> None:
        self.db.add(AuditRow(organisation_id=e.organisation_id, entry_id=e.id, action=action,
                             before=before, after=_snapshot(e), reason=reason,
                             actor_id=actor_id))

    def record_mark(self, actor_id: UUID, a: AssignmentInfo, pupil_id: UUID, mark: Mark, *,
                    source: str, now: datetime) -> Entry | None:
        """Write a released mark. Called by the assignments service after it has authorised the
        teacher; an assignment without points writes nothing."""
        if mark.points is None or mark.max_points is None:
            return None
        e = self._entry(a.organisation_id, a.id, pupil_id)
        before = _snapshot(e) if e is not None else None
        if e is None:
            e = Entry(organisation_id=a.organisation_id, class_id=a.class_id,
                      assignment_id=a.id, pupil_id=pupil_id)
            self.db.add(e)
        e.status, e.points, e.max_points = "marked", mark.points, mark.max_points
        e.by_standard, e.source, e.method_version = mark.by_standard, source, mark.method_version
        e.updated_by, e.updated_at = actor_id, now
        self.db.flush()
        self._audit(e, "create" if before is None else "change", before, actor_id,
                    None if before is None else "feedback released")
        self.db.flush()
        return e

    def _reason(self, reason: str | None) -> str:
        if reason is None or not reason.strip():
            raise Refused("give a reason for the change")
        reason = reason.strip()
        if len(reason) > REASON_MAX:
            raise Refused(f"a reason is at most {REASON_MAX} characters")
        return reason

    def set_status(self, actor_id: UUID, a: AssignmentInfo, pupil_id: UUID, status: str, *,
                   reason: str | None, now: datetime) -> Entry:
        """Mark work as missing or excused (or back to its last mark). A reason is required
        whenever an existing entry changes."""
        require_staff(self.directory, actor_id, a.class_id)
        if pupil_id not in set(self.directory.pupils_in(a.class_id)):
            raise NotFound("pupil")
        if status not in ("missing", "excused"):
            raise Refused("status is missing or excused")
        if a.max_points is None:
            raise Refused("this assignment is not marked with points")
        e = self._entry(a.organisation_id, a.id, pupil_id)
        before = _snapshot(e) if e is not None else None
        if e is not None and e.status == status:
            return e
        why = self._reason(reason) if e is not None else (reason.strip() if reason else None)
        if e is None:
            e = Entry(organisation_id=a.organisation_id, class_id=a.class_id, assignment_id=a.id,
                      pupil_id=pupil_id, max_points=a.max_points, source="teacher",
                      method_version=MASTERY_VERSION)
            self.db.add(e)
        e.status, e.points, e.by_standard = status, None, {}
        e.updated_by, e.updated_at = actor_id, now
        self.db.flush()
        self._audit(e, "create" if before is None else "change", before, actor_id, why)
        self.db.flush()
        return e

    def change_points(self, actor_id: UUID, a: AssignmentInfo, pupil_id: UUID, points: int, *,
                      reason: str | None, now: datetime) -> Entry:
        """A teacher's correction of a released mark. Always audited with a reason. Rubric
        breakdowns are cleared: the corrected total counts for every tagged standard."""
        require_staff(self.directory, actor_id, a.class_id)
        e = self._entry(a.organisation_id, a.id, pupil_id)
        if e is None:
            raise NotFound("mark")
        why = self._reason(reason)
        if type(points) is not int or not 0 <= points <= e.max_points:
            raise Refused(f"points must be a whole number from 0 to {e.max_points}")
        before = _snapshot(e)
        if e.status == "marked" and e.points == points:
            return e
        e.status, e.points, e.by_standard, e.source = "marked", points, {}, "teacher"
        e.updated_by, e.updated_at = actor_id, now
        self.db.flush()
        self._audit(e, "change", before, actor_id, why)
        self.db.flush()
        return e

    # ---- reading ---------------------------------------------------------------------------

    def _entries(self, organisation_id: UUID, class_id: UUID,
                 pupil_ids: Sequence[UUID] | None = None) -> list[Entry]:
        stmt = select(Entry).where(Entry.class_id == class_id)
        if pupil_ids is not None:
            stmt = stmt.where(Entry.pupil_id.in_(list(pupil_ids)))
        return list(self.db.scalars(scoped(stmt, Entry.organisation_id, {organisation_id})
                                    .order_by(Entry.updated_at, Entry.id)))

    def grid(self, actor_id: UUID, class_id: UUID,
             catalog: AssignmentCatalog) -> dict[str, Any]:
        """The class gradebook for staff: one row per pupil, one column per published assignment
        with points, the pupil's share on each standard, and whether they are below the bar.
        Column summaries are for the teacher only. No ranks."""
        c = require_staff(self.directory, actor_id, class_id)
        cols = [a for a in catalog.for_class(class_id) if a.status != "draft"]
        by_id = {a.id: a for a in cols}
        entries = [e for e in self._entries(c.organisation_id, class_id)
                   if e.assignment_id in by_id]
        bar = self.bar(class_id)
        pupils = list(self.directory.pupils_in(class_id))
        m = mastery(entries, by_id)
        cells: dict[UUID, dict[str, Any]] = defaultdict(dict)
        for e in entries:
            cells[e.pupil_id][str(e.assignment_id)] = entry_json(e)
        rows = []
        for p in pupils:
            std = {str(s): {"points": v[0], "available": v[1], "percent": _pct(*v),
                            "below_bar": (_pct(*v) or 0) < bar}
                   for s, v in sorted(m.get(p, {}).items(), key=lambda kv: str(kv[0]))}
            rows.append({"pupil_id": str(p), "marks": cells.get(p, {}), "standards": std})
        summary = {}
        for a in cols:
            marked = [e for e in entries if e.assignment_id == a.id and e.status == "marked"]
            summary[str(a.id)] = {
                "marked": len(marked),
                "missing": sum(1 for e in entries
                               if e.assignment_id == a.id and e.status == "missing"),
                "mean_percent": (round(sum(_pct(e.points, e.max_points) or 0 for e in marked)
                                       / len(marked)) if marked else None)}
        log_access(self.db, viewer_id=actor_id, pupil_ids=pupils, what="b3.gradebook",
                   organisation_id=c.organisation_id, object_id=class_id)
        return {"class_id": str(class_id), "bar_percent": bar,
                "method_version": MASTERY_VERSION,
                "assignments": [{"id": str(a.id), "title": a.title, "kind": a.kind,
                                 "subject": a.subject, "max_points": a.max_points,
                                 "due_at": a.due_at.isoformat(), "status": a.status,
                                 "standard_ids": [str(s) for s in a.standard_ids],
                                 "task_tags": list(a.task_tags)} for a in cols],
                "summary": summary, "rows": rows}

    def history(self, actor_id: UUID, class_id: UUID, entry_id: UUID) -> list[dict[str, Any]]:
        c = require_staff(self.directory, actor_id, class_id)
        e = self.db.scalar(scoped(select(Entry).where(Entry.id == entry_id,
                                                      Entry.class_id == class_id),
                                  Entry.organisation_id, {c.organisation_id}))
        if e is None:
            raise NotFound("mark")
        log_access(self.db, viewer_id=actor_id, pupil_ids=[e.pupil_id], what="b3.mark_history",
                   organisation_id=c.organisation_id, object_id=entry_id)
        rows = self.db.scalars(scoped(select(AuditRow).where(AuditRow.entry_id == entry_id),
                                      AuditRow.organisation_id, {c.organisation_id})
                               .order_by(AuditRow.at, AuditRow.id))
        return [{"action": r.action, "before": r.before, "after": r.after, "reason": r.reason,
                 "actor_id": str(r.actor_id), "at": r.at.isoformat()} for r in rows]

    def _own_marks(self, organisation_id: UUID, class_id: UUID, pupil_id: UUID,
                   catalog: AssignmentCatalog) -> list[dict[str, Any]]:
        by_id = {a.id: a for a in catalog.for_class(class_id)}
        out = []
        for e in self._entries(organisation_id, class_id, [pupil_id]):
            a = by_id.get(e.assignment_id)
            if a is None:
                continue
            out.append({"assignment_id": str(a.id), "title": a.title, "subject": a.subject,
                        "status": e.status, "points": e.points, "max_points": e.max_points,
                        "percent": _pct(e.points, e.max_points)})
        return out

    def my_marks(self, pupil_id: UUID, class_id: UUID,
                 catalog: AssignmentCatalog) -> list[dict[str, Any]]:
        c = require_pupil(self.directory, pupil_id, class_id)
        if self.loop.setting("gradebook.pupils_see_marks", self._chain(class_id)) is not True:
            raise Forbidden("marks are not shown to pupils in this class")
        return self._own_marks(c.organisation_id, class_id, pupil_id, catalog)

    def child_marks(self, parent_id: UUID, class_id: UUID, pupil_id: UUID,
                    catalog: AssignmentCatalog) -> list[dict[str, Any]]:
        c = require_parent(self.directory, parent_id, pupil_id, class_id)
        if self.loop.setting("gradebook.parents_see_marks", self._chain(class_id)) is not True:
            raise Forbidden("marks are not shown to parents at this school")
        return self._own_marks(c.organisation_id, class_id, pupil_id, catalog)

    def _map(self, organisation_id: UUID, class_id: UUID, pupil_id: UUID,
             catalog: AssignmentCatalog) -> dict[str, Any]:
        infos = [a for a in catalog.for_class(class_id) if a.status != "draft"]
        by_id = {a.id: a for a in infos}
        mine = mastery(self._entries(organisation_id, class_id, [pupil_id]), by_id).get(
            pupil_id, {})
        bar = self.bar(class_id)
        taught: dict[UUID, str] = {}
        for a in infos:
            for sid in a.standard_ids:
                taught.setdefault(sid, a.subject)
        nodes = []
        for sid, subject in sorted(taught.items(), key=lambda kv: (kv[1], str(kv[0]))):
            v = mine.get(sid)
            state = ("not_yet" if v is None
                     else "secure" if (_pct(*v) or 0) >= bar else "growing")
            nodes.append({"standard_id": str(sid), "subject": subject, "state": state})
        return {"method_version": MASTERY_VERSION, "standards": nodes,
                "secure": sum(1 for n in nodes if n["state"] == "secure")}

    def my_map(self, pupil_id: UUID, class_id: UUID,
               catalog: AssignmentCatalog) -> dict[str, Any]:
        """The pupil's knowledge map: every standard the class has worked on, as not yet,
        growing or secure, from their own marked work. A map of their own growth: no numbers,
        no other pupils, never a ranking."""
        c = require_pupil(self.directory, pupil_id, class_id)
        return self._map(c.organisation_id, class_id, pupil_id, catalog)

    def child_map(self, parent_id: UUID, class_id: UUID, pupil_id: UUID,
                  catalog: AssignmentCatalog) -> dict[str, Any]:
        c = require_parent(self.directory, parent_id, pupil_id, class_id)
        if self.loop.setting("gradebook.parents_see_marks", self._chain(class_id)) is not True:
            raise Forbidden("marks are not shown to parents at this school")
        return self._map(c.organisation_id, class_id, pupil_id, catalog)

    # ---- mastery, groups and competencies --------------------------------------------------

    def suggest_groups(self, actor_id: UUID, class_id: UUID,
                       catalog: AssignmentCatalog) -> dict[str, Any]:
        """Per standard: pupils below the mastery bar (remedial, catch-up) and pupils at or
        above the enrichment bar, from marked work only. Suggestions are not stored."""
        c = require_staff(self.directory, actor_id, class_id)
        by_id = {a.id: a for a in catalog.for_class(class_id)}
        m = mastery(self._entries(c.organisation_id, class_id), by_id)
        bar, high = self.bar(class_id), self.enrichment_bar(class_id)
        per_std: dict[UUID, dict[str, list[str]]] = defaultdict(
            lambda: {"catch_up": [], "enrichment": []})
        for pupil, by in m.items():
            for sid, v in by.items():
                pct = _pct(*v) or 0
                if pct < bar:
                    per_std[sid]["catch_up"].append(str(pupil))
                elif pct >= high:
                    per_std[sid]["enrichment"].append(str(pupil))
        out = [{"standard_id": str(s), "catch_up": sorted(g["catch_up"]),
                "enrichment": sorted(g["enrichment"])}
               for s, g in sorted(per_std.items(), key=lambda kv: str(kv[0]))
               if g["catch_up"] or g["enrichment"]]
        return {"bar_percent": bar, "enrichment_bar_percent": high,
                "method_version": MASTERY_VERSION, "standards": out}

    def create_group(self, actor_id: UUID, class_id: UUID, *, kind: str, standard_id: UUID,
                     pupil_ids: Sequence[UUID], client_key: str) -> Group:
        c = require_staff(self.directory, actor_id, class_id)
        done = self.db.scalar(select(Group).where(Group.class_id == class_id,
                                                  Group.client_key == client_key))
        if done is not None:
            if done.kind != kind or done.standard_id != standard_id:
                raise Refused("that key was used for a different group")
            return done
        if kind not in GROUP_KINDS:
            raise Refused("a group is catch_up or enrichment")
        roster = set(self.directory.pupils_in(class_id))
        members = sorted({p for p in pupil_ids}, key=str)
        if not members:
            raise Refused("a group needs at least one pupil")
        if any(p not in roster for p in members):
            raise Refused("every pupil must be in this class")
        if not self.standards.subjects_of([standard_id]):
            raise Refused("unknown standard")
        bar = self.bar(class_id) if kind == "catch_up" else self.enrichment_bar(class_id)
        g = Group(organisation_id=c.organisation_id, class_id=class_id, kind=kind,
                  standard_id=standard_id, bar_percent=bar, pupil_ids=[str(p) for p in members],
                  status="open", method_version=MASTERY_VERSION, client_key=client_key,
                  created_by=actor_id)
        self.db.add(g)
        self.db.flush()
        return g

    def close_group(self, actor_id: UUID, class_id: UUID, group_id: UUID, now: datetime) -> Group:
        c = require_staff(self.directory, actor_id, class_id)
        g = self.db.scalar(scoped(select(Group).where(Group.id == group_id,
                                                      Group.class_id == class_id),
                                  Group.organisation_id, {c.organisation_id}))
        if g is None:
            raise NotFound("group")
        if g.status != "done":
            g.status, g.done_at = "done", now
            self.db.flush()
        return g

    def groups(self, actor_id: UUID, class_id: UUID) -> list[Group]:
        c = require_staff(self.directory, actor_id, class_id)
        return list(self.db.scalars(scoped(select(Group).where(Group.class_id == class_id),
                                           Group.organisation_id, {c.organisation_id})
                                    .order_by(Group.created_at, Group.id)))

    def weak_shares(self, class_id: UUID, catalog: AssignmentCatalog) -> dict[UUID, float]:
        """Standard -> share of pupils with marks on it who are below the bar. Internal (for
        retrieval's choice of what to bring back); no names leave this method."""
        c = self.directory.school_class(class_id)
        if c is None:
            return {}
        by_id = {a.id: a for a in catalog.for_class(class_id)}
        m = mastery(self._entries(c.organisation_id, class_id), by_id)
        bar = self.bar(class_id)
        counts: dict[UUID, list[int]] = defaultdict(lambda: [0, 0])
        for by in m.values():
            for sid, v in by.items():
                counts[sid][1] += 1
                counts[sid][0] += int((_pct(*v) or 0) < bar)
        return {sid: below / n for sid, (below, n) in counts.items() if n}

    def competency_progress(self, actor_id: UUID, class_id: UUID,
                            catalog: AssignmentCatalog) -> dict[str, Any]:
        """QNCF competency progress for the class (NDS-1): for each competency linked to the
        standards marked so far, the number of pupils with evidence and how many are at or above
        the bar. Counts only; never a predicted PISA or certificate score."""
        c = require_staff(self.directory, actor_id, class_id)
        by_id = {a.id: a for a in catalog.for_class(class_id)}
        m = mastery(self._entries(c.organisation_id, class_id), by_id)
        bar = self.bar(class_id)
        comps: dict[UUID, Sequence[str]] = {}
        acc: dict[str, dict[UUID, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
        for pupil, by in m.items():
            for sid, (pts, avail) in by.items():
                if sid not in comps:
                    comps[sid] = self.standards.competencies(sid)
                for code in comps[sid]:
                    cell = acc[code][pupil]
                    cell[0] += pts
                    cell[1] += avail
        titles = self.standards.competency_names()
        pisa = sum(1 for a in by_id.values() if "pisa_style" in a.task_tags
                   and a.status != "draft")
        return {"bar_percent": bar, "method_version": MASTERY_VERSION,
                "pisa_style_tasks": pisa,
                "competencies": [{"code": code, "name_en": titles.get(code, (code, code))[0],
                                  "name_ar": titles.get(code, (code, code))[1],
                                  "pupils_with_evidence": len(pp),
                                  "at_or_above_bar": sum(1 for v in pp.values()
                                                         if (_pct(*v) or 0) >= bar)}
                                 for code, pp in sorted(acc.items())]}

    def term_results(self, organisation_id: UUID, catalog: AssignmentCatalog,
                     term_of: Callable[[date], str | None]) -> list[dict[str, Any]]:
        """Results by term, class and subject for the school evidence pack (LIC-1 3.2):
        aggregates only. Below MIN_TERM_PUPILS pupils, only the count is given. Internal: the
        evidence pack authorises its caller."""
        infos = {a.id: a for a in catalog.for_organisation(organisation_id)
                 if a.status != "draft"}
        entries = list(self.db.scalars(scoped(select(Entry).where(Entry.status == "marked"),
                                              Entry.organisation_id, {organisation_id})))
        groups: dict[tuple[str, UUID, str], dict[UUID, list[int]]] = defaultdict(
            lambda: defaultdict(lambda: [0, 0]))
        for e in entries:
            a = infos.get(e.assignment_id)
            if a is None or e.points is None:
                continue
            term = term_of(a.due_at.astimezone(SCHOOL_TZ).date())
            if term is None:
                continue
            cell = groups[(term, a.class_id, a.subject)][e.pupil_id]
            cell[0] += e.points
            cell[1] += e.max_points
        out = []
        for (term, class_id, subject), pupils in sorted(groups.items(),
                                                        key=lambda kv: (kv[0][0], str(kv[0][1]),
                                                                        kv[0][2])):
            n = len(pupils)
            row: dict[str, Any] = {"term": term, "class_id": str(class_id), "subject": subject,
                                   "pupils": n, "mean_percent": None,
                                   "at_or_above_bar": None, "bar_percent": None}
            if n >= MIN_TERM_PUPILS:
                bar = self.bar(class_id)
                pcts = [_pct(*v) or 0 for v in pupils.values()]
                row.update(mean_percent=round(sum(pcts) / n),
                           at_or_above_bar=sum(1 for p in pcts if p >= bar), bar_percent=bar)
            out.append(row)
        return out
