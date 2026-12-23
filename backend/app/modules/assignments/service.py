"""Assignments service (B3): the only way other modules and the API use assignments, rubrics,
submissions and next-step feedback.

Rules this service keeps (each has a test):
- Every assignment is tagged to one to five standards of one subject (design rule 1, MOE-1), and
  the tags go to B0's tag store when it is published.
- Rubrics are school-owned; published versions never change, an edit makes the next version.
  Code adds up rubric points (invariant 1, mark-v1); no AI marks anything here.
- Feedback is one to three next steps the pupil must act on (design rule 5). With
  `assignments.points_after_next_steps` on, the pupil sees points only after answering them.
- Homework is never due inside quiet hours, and a pupil's homework minutes due on one day stay
  within `assignments.homework_daily_minutes` (block or warn, a setting).
- Server time decides opening, due and lateness (invariant 5). Creating calls are idempotent
  (client keys, invariant 6). Staff see their classes, pupils their own work, parents their own
  child's released feedback (invariant 7).
- Released marks go to the gradebook and, as teacher evidence, to B0's evidence hand-off
  (supervised in-class work as supervised evidence). Nothing here is practice evidence.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.assignments import marking, workload
from app.modules.assignments.access import (
    Forbidden,
    NotFound,
    Refused,
    require_parent,
    require_pupil,
    require_school_staff,
    require_staff,
)
from app.modules.assignments.models import (
    COMMENT_MAX,
    INSTRUCTIONS_MAX,
    RESPONSE_MAX,
    STEP_MAX,
    TASK_TAGS,
    TEXT_MAX,
    TITLE_MAX,
    Assignment,
    Feedback,
    NextStepResponse,
    Rubric,
    Submission,
)
from app.modules.assignments.ports import READER, Directory, Standards
from app.modules.contracts import files as cfiles
from app.modules.contracts.ai_access import AiFeature, ai_allowed
from app.modules.contracts.evidence import EvidenceEvent, EvidenceSource, record_evidence
from app.modules.contracts.notify import Urgency, notifier
from app.modules.contracts.privacy import log_access
from app.modules.contracts.standards_tags import tag_object
from app.modules.gradebook.service import AssignmentInfo, GradebookService, Mark
from app.modules.learning_loop.service import LearningLoopService
from app.modules.policy.store import ScopeChain
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

KINDS = ("classwork", "homework")
RESPONSE_TYPES = ("text", "ink", "file")
# B12 owns the stroke format; B3 stores it as an opaque file of this type.
INK_TYPE = cfiles.INK_TYPE
INK_MAX_BYTES = 2 * 1024 * 1024
MAX_INK_PAGES = 10
MAX_FILES = 5
FILE_TYPES = ("image/jpeg", "image/png", "image/heic", "application/pdf",
              "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
              "audio/mpeg", "audio/mp4")
VOICE_TYPES = ("audio/mpeg", "audio/mp4", "audio/webm", "audio/ogg")
VOICE_MAX_BYTES = 5 * 1024 * 1024  # about five minutes of speech
READABLE_TYPES = ("image/jpeg", "image/png", "image/heic", "application/pdf")
TAG_KIND = "b3.assignment"
EVIDENCE_METHOD = "b3.mark-v1"


@dataclass(frozen=True)
class TaskText:
    """An assignment as B9's tutor sees it (read-only)."""

    assignment_id: UUID
    class_id: UUID
    organisation_id: UUID
    subject: str
    title: str
    instructions: str
    standard_ids: tuple[UUID, ...]
    supervised: bool
    open: bool
    hints: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class Published:
    assignment: Assignment
    over_limit: dict[UUID, int]  # pupil -> homework minutes on the due day (warn mode only)


# ---- JSON shapes ----------------------------------------------------------------------------

def rubric_json(r: Rubric) -> dict[str, Any]:
    return {"id": str(r.id), "family_id": str(r.family_id), "version": r.version,
            "title": r.title, "criteria": r.criteria, "max_points": r.max_points,
            "status": r.status, "method_version": marking.METHOD_VERSION,
            "published_at": r.published_at.isoformat() if r.published_at else None}


def assignment_json(a: Assignment) -> dict[str, Any]:
    return {"id": str(a.id), "class_id": str(a.class_id), "kind": a.kind, "subject": a.subject,
            "title": a.title, "instructions": a.instructions, "standard_ids": a.standard_ids,
            "task_tags": a.task_tags, "rubric_id": str(a.rubric_id) if a.rubric_id else None,
            "max_points": a.max_points, "response_types": a.response_types,
            "required_input": a.required_input,
            "estimated_minutes": a.estimated_minutes, "supervised": a.supervised,
            "opens_at": a.opens_at.isoformat(), "due_at": a.due_at.isoformat(),
            "late_until": a.late_until.isoformat() if a.late_until else None,
            "status": a.status}


def submission_json(s: Submission) -> dict[str, Any]:
    return {"id": str(s.id), "assignment_id": str(s.assignment_id), "pupil_id": str(s.pupil_id),
            "status": s.status, "round": s.round, "text": s.text, "file_ids": s.file_ids,
            "ink_ids": s.ink_ids, "late": s.late,
            "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None}


def feedback_json(f: Feedback, responses: Sequence[NextStepResponse], *,
                  show_points: bool) -> dict[str, Any]:
    answered = {r.step: r.response for r in responses}
    return {"id": str(f.id), "submission_id": str(f.submission_id), "round": f.round,
            "comment": f.comment, "has_voice": f.voice_file_id is not None,
            "has_ink": f.ink_file_id is not None,
            "next_steps": [{"step": i, **s, "response": answered.get(i)}
                           for i, s in enumerate(f.next_steps)],
            "levels": f.levels if show_points else None,
            "points": f.points if show_points else None,
            "max_points": f.max_points if show_points else None,
            "points_hidden": not show_points and f.points is not None,
            "method_version": f.method_version,
            "released_at": f.released_at.isoformat() if f.released_at else None}


def _info(a: Assignment) -> AssignmentInfo:
    return AssignmentInfo(
        id=a.id, class_id=a.class_id, organisation_id=a.organisation_id, title=a.title,
        kind=a.kind, subject=a.subject, standard_ids=tuple(UUID(s) for s in a.standard_ids),
        max_points=a.max_points, due_at=a.due_at, status=a.status, supervised=a.supervised,
        task_tags=tuple(a.task_tags))


def _text(value: str | None, field: str, limit: int, *, required: bool = True) -> str | None:
    if value is None or not value.strip():
        if required:
            raise Refused(f"{field} is needed")
        return None
    value = value.strip()
    if len(value) > limit:
        raise Refused(f"{field} is at most {limit} characters")
    return value


@dataclass
class AssignmentsService:
    db: Session
    directory: Directory
    standards: Standards
    loop: LearningLoopService
    gradebook: GradebookService

    # ---- settings --------------------------------------------------------------------------

    def _chain(self, class_id: UUID) -> ScopeChain:
        return self.directory.scope_chain(class_id)

    def _on(self, key: str, chain: ScopeChain) -> bool:
        return self.loop.setting(key, chain) is True

    def _int(self, key: str, chain: ScopeChain) -> int:
        v = self.loop.setting(key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    # ---- rubrics ---------------------------------------------------------------------------

    def _rubric(self, organisation_id: UUID, rubric_id: UUID) -> Rubric:
        r = self.db.scalar(scoped(select(Rubric).where(Rubric.id == rubric_id),
                                  Rubric.organisation_id, {organisation_id}))
        if r is None:
            raise NotFound("rubric")
        return r

    def _criteria(self, raw: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
        ids = set()
        for c in raw:
            if c.get("standard_id"):
                try:
                    ids.add(UUID(str(c["standard_id"])))
                except ValueError as exc:
                    raise Refused("unknown standard") from exc
        known = set(self.standards.subjects_of(list(ids))) if ids else set()
        try:
            return marking.check_criteria(raw, known)
        except marking.RubricError as exc:
            raise Refused(str(exc)) from exc

    def create_rubric(self, actor_id: UUID, organisation_id: UUID, *, title: str,
                      criteria: Sequence[dict[str, Any]], client_key: str) -> Rubric:
        require_school_staff(self.directory, actor_id, organisation_id)
        done = self.db.scalar(select(Rubric).where(Rubric.organisation_id == organisation_id,
                                                   Rubric.client_key == client_key))
        if done is not None:
            return done
        crit = self._criteria(criteria)
        r = Rubric(organisation_id=organisation_id, family_id=uuid4(), version=1,
                   title=_text(title, "title", TITLE_MAX), criteria=crit,
                   max_points=marking.max_points(crit), status="draft", client_key=client_key,
                   created_by=actor_id)
        self.db.add(r)
        self.db.flush()
        return r

    def revise_rubric(self, actor_id: UUID, organisation_id: UUID, rubric_id: UUID, *,
                      title: str, criteria: Sequence[dict[str, Any]], client_key: str) -> Rubric:
        """A draft is edited in place. A published rubric never changes: the edit becomes the
        next version in its family (invariant 4)."""
        require_school_staff(self.directory, actor_id, organisation_id)
        base = self._rubric(organisation_id, rubric_id)
        crit = self._criteria(criteria)
        if base.status == "draft":
            base.title = _text(title, "title", TITLE_MAX) or base.title
            base.criteria, base.max_points = crit, marking.max_points(crit)
            self.db.flush()
            return base
        done = self.db.scalar(select(Rubric).where(Rubric.organisation_id == organisation_id,
                                                   Rubric.client_key == client_key))
        if done is not None:
            return done
        latest = self.db.scalar(select(Rubric.version).where(Rubric.family_id == base.family_id)
                                .order_by(Rubric.version.desc()).limit(1)) or base.version
        r = Rubric(organisation_id=organisation_id, family_id=base.family_id,
                   version=latest + 1, title=_text(title, "title", TITLE_MAX), criteria=crit,
                   max_points=marking.max_points(crit), status="draft", client_key=client_key,
                   created_by=actor_id)
        self.db.add(r)
        self.db.flush()
        return r

    def publish_rubric(self, actor_id: UUID, organisation_id: UUID, rubric_id: UUID,
                       now: datetime) -> Rubric:
        require_school_staff(self.directory, actor_id, organisation_id)
        r = self._rubric(organisation_id, rubric_id)
        if r.status != "published":
            r.status, r.published_at = "published", now
            self.db.flush()
        return r

    def rubrics(self, actor_id: UUID, organisation_id: UUID) -> list[Rubric]:
        require_school_staff(self.directory, actor_id, organisation_id)
        return list(self.db.scalars(scoped(select(Rubric), Rubric.organisation_id,
                                           {organisation_id})
                                    .order_by(Rubric.title, Rubric.version)))

    # ---- assignments -----------------------------------------------------------------------

    def _assignment(self, assignment_id: UUID) -> Assignment:
        a = self.db.get(Assignment, assignment_id)
        if a is None:
            raise NotFound("assignment")
        return a

    def _staff_assignment(self, actor_id: UUID, assignment_id: UUID) -> Assignment:
        a = self._assignment(assignment_id)
        require_staff(self.directory, actor_id, a.class_id)
        return a

    def _pupil_assignment(self, pupil_id: UUID, assignment_id: UUID) -> Assignment:
        a = self._assignment(assignment_id)
        require_pupil(self.directory, pupil_id, a.class_id)
        if a.status == "draft":
            raise NotFound("assignment")
        return a

    def create(self, actor_id: UUID, class_id: UUID, *, kind: str, title: str,
               instructions: str, standard_ids: Sequence[UUID], opens_at: datetime,
               due_at: datetime, estimated_minutes: int, client_key: str,
               rubric_id: UUID | None = None, max_points: int | None = None,
               response_types: Sequence[str] = ("text",), late_until: datetime | None = None,
               supervised: bool = False, task_tags: Sequence[str] = (),
               required_input: str | None = None) -> Assignment:
        """A draft assignment. Nothing reaches pupils until it is published."""
        c = require_staff(self.directory, actor_id, class_id)
        done = self.db.scalar(select(Assignment).where(Assignment.class_id == class_id,
                                                       Assignment.client_key == client_key))
        if done is not None:
            if done.title != title.strip() or done.kind != kind:
                raise Refused("that key was used for a different assignment")
            return done
        if kind not in KINDS:
            raise Refused("an assignment is classwork or homework")
        if supervised and kind == "homework":
            raise Refused("supervised work happens in class, not as homework")
        stds = list(dict.fromkeys(standard_ids))
        if not 1 <= len(stds) <= 5:
            raise Refused("tag one to five standards")
        subjects = self.standards.subjects_of(stds)
        if len(subjects) != len(stds):
            raise Refused("unknown standards")
        if len(set(subjects.values())) != 1:
            raise Refused("choose standards from one subject at a time")
        if due_at <= opens_at:
            raise Refused("due before it opens")
        if late_until is not None and late_until < due_at:
            raise Refused("the late limit is before the due time")
        if not 1 <= estimated_minutes <= 240:
            raise Refused("estimated minutes are 1 to 240")
        types = list(dict.fromkeys(response_types))
        if any(t not in RESPONSE_TYPES for t in types):
            raise Refused("responses are text, ink or file")
        if required_input is not None and required_input not in types:
            raise Refused("the required input must be one of the ways pupils may answer")
        tags = list(dict.fromkeys(task_tags))
        if any(t not in TASK_TAGS for t in tags):
            raise Refused("unknown task tag")
        if rubric_id is not None:
            if max_points is not None:
                raise Refused("a rubric sets the points")
            r = self._rubric(c.organisation_id, rubric_id)
            if r.status != "published":
                raise Refused("publish the rubric first")
            outside = marking.rubric_standards(r.criteria) - set(stds)
            if outside:
                raise Refused("the rubric marks standards this assignment is not tagged to")
            max_points = r.max_points
        elif max_points is not None and not 1 <= max_points <= 1000:
            raise Refused("points are out of 1 to 1000")
        if kind == "homework":
            chain = self._chain(class_id)
            if workload.in_quiet_hours(due_at, self._int("wellbeing.quiet_hours_start", chain),
                                       self._int("wellbeing.quiet_hours_end", chain)):
                raise Refused("homework cannot be due in quiet hours; choose a school-day time")
        a = Assignment(organisation_id=c.organisation_id, class_id=class_id, kind=kind,
                       subject=next(iter(subjects.values())),
                       title=_text(title, "title", TITLE_MAX),
                       instructions=_text(instructions, "instructions", INSTRUCTIONS_MAX),
                       standard_ids=[str(s) for s in stds], task_tags=tags, rubric_id=rubric_id,
                       max_points=max_points, response_types=types,
                       required_input=required_input, estimated_minutes=estimated_minutes,
                       supervised=supervised,
                       opens_at=opens_at, due_at=due_at, late_until=late_until, status="draft",
                       client_key=client_key, created_by=actor_id)
        self.db.add(a)
        self.db.flush()
        return a

    def delete_draft(self, actor_id: UUID, assignment_id: UUID) -> None:
        a = self._staff_assignment(actor_id, assignment_id)
        if a.status != "draft":
            raise Refused("only drafts can be deleted; close a published assignment instead")
        self.db.delete(a)
        self.db.flush()

    def class_grade(self, actor_id: UUID, class_id: UUID) -> int:
        """The grade of a class its staff are setting work for (for the standards picker)."""
        return require_staff(self.directory, actor_id, class_id).grade

    def homework_load(self, a: Assignment) -> dict[UUID, int]:
        """Pupils of the class whose homework due on the same day would pass the daily cap."""
        due_on = workload.local_day(a.due_at)
        pupils = list(self.directory.pupils_in(a.class_id))
        class_ids: set[UUID] = set()
        for p in pupils:
            class_ids.update(c.id for c in self.directory.classes_of_pupil(p))
        others = list(self.db.scalars(scoped(
            select(Assignment).where(Assignment.class_id.in_(list(class_ids)),
                                     Assignment.kind == "homework",
                                     Assignment.status == "published",
                                     Assignment.id != a.id),
            Assignment.organisation_id, {a.organisation_id})))
        rosters = {cid: set(self.directory.pupils_in(cid)) for cid in class_ids}
        existing = [workload.DueHomework(p, workload.local_day(o.due_at), o.estimated_minutes)
                    for o in others for p in rosters.get(o.class_id, set())]
        cap = self._int("assignments.homework_daily_minutes", self._chain(a.class_id))
        return workload.over_cap(existing, pupils, due_on, a.estimated_minutes, cap)

    def publish(self, actor_id: UUID, assignment_id: UUID, now: datetime) -> Published:
        a = self._staff_assignment(actor_id, assignment_id)
        if a.status != "draft":
            return Published(a, {})
        if a.due_at <= now:
            raise Refused("the due time has passed; change it before publishing")
        over: dict[UUID, int] = {}
        if a.kind == "homework":
            over = self.homework_load(a)
            mode = self.loop.setting("assignments.homework_over_limit", self._chain(a.class_id))
            if over and mode == "block":
                raise Refused(f"{len(over)} pupils would have more homework due that day than "
                              "the school allows; choose another due day or shorten it")
        a.status, a.published_at = "published", now
        self.db.flush()
        tags = self.standards.tags_of([UUID(s) for s in a.standard_ids])
        tag_object(self.db, TAG_KIND, a.id, list(tags.values()),
                   organisation_id=a.organisation_id)
        users = self.directory.user_ids_of_pupils(self.directory.pupils_in(a.class_id))
        n = notifier(self.db)
        for pupil, user in sorted(users.items(), key=lambda kv: str(kv[0])):
            n.send(user, "b3.assignment_set",
                   {"assignment_id": str(a.id), "title": a.title, "kind": a.kind,
                    "due_at": a.due_at.isoformat()},
                   Urgency.ROUTINE, dedupe_key=f"b3.set.{a.id}.{pupil}",
                   organisation_id=a.organisation_id)
        return Published(a, over)

    def close(self, actor_id: UUID, assignment_id: UUID, now: datetime) -> Assignment:
        a = self._staff_assignment(actor_id, assignment_id)
        if a.status == "draft":
            raise Refused("a draft is not open")
        if a.status != "closed":
            a.status, a.closed_at = "closed", now
            self.db.flush()
        return a

    def class_assignments(self, actor_id: UUID, class_id: UUID) -> list[Assignment]:
        c = require_staff(self.directory, actor_id, class_id)
        return self._for_class(c.organisation_id, class_id)

    def to_mark(self, actor_id: UUID) -> list[dict[str, Any]]:
        """What waits for this teacher, for their Today screen: each piece of work in their own
        classes with answers handed in and no feedback given back. Counts only, no names."""
        mine = {m.scope_id: m.organisation_id for m in self.directory.memberships_for(actor_id)
                if m.role is Role.TEACHER and m.scope_level is Level.CLASS}
        if not mine:
            return []
        rows = self.db.execute(scoped(
            select(Assignment.id, Assignment.class_id, Assignment.title,
                   func.count(Submission.id), func.min(Submission.submitted_at))
            .join(Submission, Submission.assignment_id == Assignment.id)
            .where(Assignment.class_id.in_(mine), Submission.status == "submitted")
            .group_by(Assignment.id), Assignment.organisation_id, set(mine.values()))
            .order_by(func.min(Submission.submitted_at), Assignment.id))
        return [{"assignment_id": str(i), "class_id": str(c), "title": title, "waiting": n}
                for i, c, title, n, _ in rows]

    def _criteria_of(self, a: Assignment) -> list[dict[str, Any]] | None:
        """What the work is marked on, shown to the pupil before they start and to the teacher
        while marking. The version the assignment was set with, never a later one."""
        return self._rubric(a.organisation_id, a.rubric_id).criteria if a.rubric_id else None

    def _for_class(self, organisation_id: UUID, class_id: UUID) -> list[Assignment]:
        return list(self.db.scalars(scoped(select(Assignment).where(
            Assignment.class_id == class_id), Assignment.organisation_id, {organisation_id})
            .order_by(Assignment.due_at, Assignment.id)))

    def _accepting(self, a: Assignment, now: datetime) -> tuple[bool, bool]:
        """(accepting work now, late if handed in now), by server time."""
        if a.status != "published" or now < a.opens_at:
            return False, False
        if now <= a.due_at:
            return True, False
        if not self._on("assignments.accept_late", self._chain(a.class_id)):
            return False, True
        if a.late_until is not None and now > a.late_until:
            return False, True
        return True, True

    def my_assignments(self, pupil_id: UUID, class_id: UUID, now: datetime) -> list[dict[str, Any]]:
        c = require_pupil(self.directory, pupil_id, class_id)
        out = []
        for a in self._for_class(c.organisation_id, class_id):
            if a.status == "draft" or a.opens_at > now:
                continue
            s = self._submission(a.id, pupil_id)
            accepting, late = self._accepting(a, now)
            out.append({**assignment_json(a), "criteria": self._criteria_of(a),
                        "accepting": accepting, "late_now": late,
                        "submission": submission_json(s) if s else None})
        return out

    def assignment_class(self, assignment_id: UUID) -> UUID | None:
        """The class an assignment belongs to (for B9; no actor, the caller authorises)."""
        a = self.db.get(Assignment, assignment_id)
        return a.class_id if a is not None else None

    def task_for_pupil(self, assignment_id: UUID, pupil_id: UUID,
                       now: datetime) -> TaskText | None:
        """B9's read of a set task for the in-task tutor. None if the pupil cannot see it."""
        a = self.db.get(Assignment, assignment_id)
        if a is None or a.status == "draft":
            return None
        if pupil_id not in set(self.directory.pupils_in(a.class_id)):
            return None
        accepting, _ = self._accepting(a, now)
        return TaskText(assignment_id=a.id, class_id=a.class_id,
                        organisation_id=a.organisation_id, subject=a.subject, title=a.title,
                        instructions=a.instructions,
                        standard_ids=tuple(UUID(s) for s in a.standard_ids),
                        supervised=a.supervised, open=accepting)

    # ---- the catalogue the gradebook and retrieval read ------------------------------------

    def for_class(self, class_id: UUID) -> Sequence[AssignmentInfo]:
        c = self.directory.school_class(class_id)
        if c is None:
            return []
        return [_info(a) for a in self._for_class(c.organisation_id, class_id)]

    def for_organisation(self, organisation_id: UUID) -> Sequence[AssignmentInfo]:
        return [_info(a) for a in self.db.scalars(scoped(
            select(Assignment), Assignment.organisation_id, {organisation_id})
            .order_by(Assignment.due_at, Assignment.id))]

    def work_record(self, class_id: UUID, since: datetime, until: datetime
                    ) -> dict[UUID, tuple[int, int]]:
        """For early warning (B9): each pupil's (tasks due, tasks missed) in this class with a
        due time in [since, until). Counts published work pupils hand in (not work marked in
        class with nothing to hand in, nor supervised classwork). Handed in late still counts as
        handed in; work still not handed in after its due time counts as missed. No actor: the
        caller authorises."""
        c = self.directory.school_class(class_id)
        if c is None:
            return {}
        due = [a for a in self._for_class(c.organisation_id, class_id)
               if a.status in ("published", "closed") and a.response_types
               and not a.supervised and since <= a.due_at < until]
        roster = list(self.directory.pupils_in(class_id))
        out = {p: (0, 0) for p in roster}
        if not due or not roster:
            return out
        handed: set[tuple[UUID, UUID]] = {
            (s.assignment_id, s.pupil_id) for s in self.db.scalars(select(Submission).where(
                Submission.assignment_id.in_([a.id for a in due]),
                Submission.pupil_id.in_(roster)))
            if s.submitted_at is not None or s.round > 1}
        for p in roster:
            missed = sum(1 for a in due if (a.id, p) not in handed)
            out[p] = (len(due), missed)
        return out

    # ---- submissions -----------------------------------------------------------------------

    def _submission(self, assignment_id: UUID, pupil_id: UUID) -> Submission | None:
        return self.db.scalar(select(Submission).where(Submission.assignment_id == assignment_id,
                                                       Submission.pupil_id == pupil_id))

    def _open_submission(self, a: Assignment, pupil_id: UUID, now: datetime) -> Submission:
        accepting, _ = self._accepting(a, now)
        if not accepting:
            raise Refused("this assignment is not taking work now")
        s = self._submission(a.id, pupil_id)
        if s is None:
            s = Submission(organisation_id=a.organisation_id, assignment_id=a.id,
                           pupil_id=pupil_id, status="draft", round=1, file_ids=[],
                           updated_at=now)
            self.db.add(s)
            self.db.flush()
        elif s.status == "submitted":
            raise Refused("already handed in; wait for feedback")
        elif s.status == "returned":
            # Working again after feedback starts the next round.
            s.status, s.round, s.submitted_at = "draft", s.round + 1, None
        return s

    def save_draft(self, pupil_id: UUID, assignment_id: UUID, *, text: str | None,
                   now: datetime) -> Submission:
        a = self._pupil_assignment(pupil_id, assignment_id)
        if text is not None and "text" not in a.response_types:
            raise Refused("this assignment does not take a written answer")
        s = self._open_submission(a, pupil_id, now)
        s.text = _text(text, "answer", TEXT_MAX, required=False)
        s.updated_at = now
        self.db.flush()
        return s

    def attach_file(self, pupil_id: UUID, user_id: UUID, assignment_id: UUID, *,
                    filename: str, content_type: str, data: bytes,
                    now: datetime) -> Submission:
        a = self._pupil_assignment(pupil_id, assignment_id)
        if "file" not in a.response_types:
            raise Refused("this assignment does not take files")
        if not self._on("assignments.pupil_file_uploads", self._chain(a.class_id)):
            raise Refused("file uploads are switched off at this school")
        if content_type not in FILE_TYPES:
            raise Refused("send a photo, PDF, Word document or audio file")
        s = self._open_submission(a, pupil_id, now)
        if len(s.file_ids) >= MAX_FILES:
            raise Refused(f"at most {MAX_FILES} files")
        try:
            stored = cfiles.file_store(self.db).put(
                organisation_id=a.organisation_id, owner_id=user_id,
                filename=filename[:120] or "file", content_type=content_type, data=data,
                scope=cfiles.FileScope.PRIVATE, purpose="b3.submission", pupil_id=pupil_id)
        except cfiles.FileError as exc:
            raise Refused(str(exc)) from exc
        s.file_ids = [*s.file_ids, str(stored.id)]
        s.updated_at = now
        self.db.flush()
        return s

    def save_ink(self, pupil_id: UUID, user_id: UUID, assignment_id: UUID, *, data: bytes,
                 confirmed_text: str | None, replaces: UUID | None = None,
                 now: datetime) -> Submission:
        """A page of pen strokes (B12's canvas). Recognition runs on the device; the text the
        pupil confirmed is kept as their written answer. Recognition never marks anything."""
        a = self._pupil_assignment(pupil_id, assignment_id)
        if "ink" not in a.response_types:
            raise Refused("this assignment does not take handwriting")
        if len(data) > INK_MAX_BYTES:
            raise Refused("this page of ink is too large; start a new page")
        s = self._open_submission(a, pupil_id, now)
        if replaces is not None and str(replaces) not in s.ink_ids:
            raise NotFound("ink page")
        if replaces is None and len(s.ink_ids) >= MAX_INK_PAGES:
            raise Refused(f"at most {MAX_INK_PAGES} pages")
        try:
            stored = cfiles.file_store(self.db).put(
                organisation_id=a.organisation_id, owner_id=user_id, filename="ink",
                content_type=INK_TYPE, data=data, scope=cfiles.FileScope.PRIVATE,
                purpose="b3.ink", pupil_id=pupil_id, replaces=replaces)
        except cfiles.FileError as exc:
            raise Refused(str(exc)) from exc
        if replaces is not None:  # keep only the latest page; old strokes are not kept
            cfiles.file_store(self.db).delete(replaces, organisation_id=a.organisation_id,
                                              actor_id=None)
        s.ink_ids = ([str(stored.id) if i == str(replaces) else i for i in s.ink_ids]
                     if replaces is not None else [*s.ink_ids, str(stored.id)])
        if confirmed_text is not None:
            s.text = _text(confirmed_text, "answer", TEXT_MAX, required=False)
        s.updated_at = now
        self.db.flush()
        return s

    def remove_file(self, pupil_id: UUID, assignment_id: UUID, file_id: UUID,
                    now: datetime) -> Submission:
        """Remove an attached file or an ink page from the pupil's draft."""
        a = self._pupil_assignment(pupil_id, assignment_id)
        s = self._open_submission(a, pupil_id, now)
        fid = str(file_id)
        if fid not in s.file_ids and fid not in s.ink_ids:
            raise NotFound("file")
        cfiles.file_store(self.db).delete(file_id, organisation_id=a.organisation_id,
                                          actor_id=None)
        s.file_ids = [f for f in s.file_ids if f != fid]
        s.ink_ids = [f for f in s.ink_ids if f != fid]
        s.updated_at = now
        self.db.flush()
        return s

    def submit(self, pupil_id: UUID, assignment_id: UUID, now: datetime) -> Submission:
        """Hand in. Idempotent: handing in again before feedback returns the same row."""
        a = self._pupil_assignment(pupil_id, assignment_id)
        s = self._submission(a.id, pupil_id)
        if s is not None and s.status == "submitted":
            return s
        if not a.response_types:
            raise Refused("this work is marked in class; nothing to hand in")
        accepting, late = self._accepting(a, now)
        if not accepting:
            raise Refused("this assignment is not taking work now")
        s = self._open_submission(a, pupil_id, now)
        if not (s.text or s.file_ids or s.ink_ids):
            raise Refused("add your answer before handing in")
        need = a.required_input
        if need is not None and not {"text": s.text, "ink": s.ink_ids,
                                     "file": s.file_ids}[need]:
            raise Refused(f"this task asks for a {need} answer")
        s.status, s.submitted_at, s.late, s.updated_at = "submitted", now, late, now
        self.db.flush()
        return s

    def file_link(self, viewer_id: UUID, *, actor_is_pupil: UUID | None, assignment_id: UUID,
                  pupil_id: UUID, file_id: UUID) -> str:
        """A short-lived link to a submission file, for the pupil, their teacher or parent."""
        a = self._assignment(assignment_id)
        if actor_is_pupil is not None:
            if actor_is_pupil != pupil_id:
                raise Forbidden("not your work")
            require_pupil(self.directory, pupil_id, a.class_id)
        else:
            try:
                require_staff(self.directory, viewer_id, a.class_id)
                log_access(self.db, viewer_id=viewer_id, pupil_ids=[pupil_id],
                           what="b3.submission_file", organisation_id=a.organisation_id,
                           object_id=file_id)
            except Forbidden:
                require_parent(self.directory, viewer_id, pupil_id, a.class_id)
        s = self._submission(a.id, pupil_id)
        if s is None or (str(file_id) not in s.file_ids and str(file_id) not in s.ink_ids):
            raise NotFound("file")
        return cfiles.file_store(self.db).get_signed_url(file_id,
                                                         organisation_id=a.organisation_id)

    def submissions(self, actor_id: UUID, assignment_id: UUID) -> dict[str, Any]:
        """The teacher's view: every pupil on the roster with their submission (or none), the
        current feedback and which next steps they have answered."""
        a = self._staff_assignment(actor_id, assignment_id)
        rows = []
        for p in self.directory.pupils_in(a.class_id):
            s = self._submission(a.id, p)
            f = self._feedback(s.id, s.round) if s else None
            rows.append({"pupil_id": str(p),
                         "submission": ({**submission_json(s), "transcripts": s.transcripts}
                                        if s else None),
                         "feedback": (feedback_json(f, self._responses(f.id), show_points=True)
                                      if f else None)})
        log_access(self.db, viewer_id=actor_id, pupil_ids=list(self.directory.pupils_in(
            a.class_id)), what="b3.submissions", organisation_id=a.organisation_id,
            object_id=a.id)
        return {"assignment": {**assignment_json(a), "criteria": self._criteria_of(a)},
                "pupils": rows}

    def read_handwriting(self, actor_id: UUID, assignment_id: UUID, pupil_id: UUID,
                         file_id: UUID, now: datetime) -> dict[str, Any]:
        """A machine reading of a photographed or handwritten file, for the teacher. Only where
        AI may process this pupil's work (B0 ai_access; D4). Stored on the submission, labelled
        as a machine reading; never a mark, never shown to the pupil as a judgement."""
        a = self._staff_assignment(actor_id, assignment_id)
        s = self._submission(a.id, pupil_id)
        if s is None or str(file_id) not in s.file_ids:
            raise NotFound("file")
        if str(file_id) in s.transcripts:
            return {"file_id": str(file_id), **s.transcripts[str(file_id)]}
        decision = ai_allowed(self.db, a.class_id, pupil_id, AiFeature.HANDWRITING_READ)
        if not decision:
            raise Refused(f"reading handwriting is not allowed here ({decision.reason})")
        stored = cfiles.file_store(self.db).get(file_id, organisation_id=a.organisation_id)
        if stored.content_type not in READABLE_TYPES:
            raise Refused("only photos and PDFs can be read")
        got = READER.get().read(self.db, organisation_id=a.organisation_id, file_id=file_id,
                                content_type=stored.content_type, language_hint=None)
        if got is None:
            raise Refused("reading handwriting is not available yet")
        entry = {"text": got.text[:TEXT_MAX], "method": got.method, "at": now.isoformat(),
                 "label": "machine_reading"}
        s.transcripts = {**s.transcripts, str(file_id): entry}
        self.db.flush()
        return {"file_id": str(file_id), **entry}

    # ---- feedback --------------------------------------------------------------------------

    def attach_voice(self, actor_id: UUID, feedback_id: UUID, *, content_type: str,
                     data: bytes) -> Feedback:
        """Spoken feedback recorded by the teacher, before release. Replaces an earlier
        recording."""
        f = self.db.get(Feedback, feedback_id)
        if f is None:
            raise NotFound("feedback")
        a = self._staff_assignment(actor_id, f.assignment_id)
        if f.released_at is not None:
            raise Refused("feedback for this round is already released")
        if content_type not in VOICE_TYPES:
            raise Refused("send an audio recording")
        if len(data) > VOICE_MAX_BYTES:
            raise Refused("keep spoken feedback under five minutes")
        store = cfiles.file_store(self.db)
        try:
            stored = store.put(organisation_id=a.organisation_id, owner_id=actor_id,
                               filename="feedback-voice", content_type=content_type, data=data,
                               scope=cfiles.FileScope.PRIVATE, purpose="b3.voice_feedback",
                               pupil_id=f.pupil_id)
        except cfiles.FileError as exc:
            raise Refused(str(exc)) from exc
        if f.voice_file_id is not None:
            store.delete(f.voice_file_id, organisation_id=a.organisation_id, actor_id=actor_id)
        f.voice_file_id = stored.id
        self.db.flush()
        return f

    def attach_ink(self, actor_id: UUID, feedback_id: UUID, *, data: bytes) -> Feedback:
        """The teacher's pen marks over the pupil's work, before release. Replaces earlier
        marks."""
        f = self.db.get(Feedback, feedback_id)
        if f is None:
            raise NotFound("feedback")
        a = self._staff_assignment(actor_id, f.assignment_id)
        if f.released_at is not None:
            raise Refused("feedback for this round is already released")
        if len(data) > INK_MAX_BYTES:
            raise Refused("these pen marks are too large")
        store = cfiles.file_store(self.db)
        try:
            stored = store.put(organisation_id=a.organisation_id, owner_id=actor_id,
                               filename="feedback-ink", content_type=INK_TYPE, data=data,
                               scope=cfiles.FileScope.PRIVATE, purpose="b3.feedback_ink",
                               pupil_id=f.pupil_id)
        except cfiles.FileError as exc:
            raise Refused(str(exc)) from exc
        if f.ink_file_id is not None:
            store.delete(f.ink_file_id, organisation_id=a.organisation_id, actor_id=actor_id)
        f.ink_file_id = stored.id
        self.db.flush()
        return f

    def voice_link(self, viewer_id: UUID, feedback_id: UUID, *,
                   pupil_id: UUID | None, media: str = "voice") -> str:
        """A short-lived link to spoken feedback or the teacher's pen marks: for the pupil once
        released, their teacher, or their linked parent once released."""
        f = self.db.get(Feedback, feedback_id)
        target = f.voice_file_id if f is not None and media == "voice" else (
            f.ink_file_id if f is not None and media == "ink" else None)
        if f is None or target is None:
            raise NotFound("feedback")
        a = self._assignment(f.assignment_id)
        if pupil_id is not None:
            if pupil_id != f.pupil_id or f.released_at is None:
                raise NotFound("feedback")
            require_pupil(self.directory, pupil_id, a.class_id)
        else:
            try:
                require_staff(self.directory, viewer_id, a.class_id)
            except Forbidden:
                require_parent(self.directory, viewer_id, f.pupil_id, a.class_id)
                if f.released_at is None:
                    raise NotFound("feedback") from None
        return cfiles.file_store(self.db).get_signed_url(target,
                                                         organisation_id=a.organisation_id)

    def _feedback(self, submission_id: UUID, round_: int) -> Feedback | None:
        return self.db.scalar(select(Feedback).where(Feedback.submission_id == submission_id,
                                                     Feedback.round == round_))

    def _responses(self, feedback_id: UUID) -> list[NextStepResponse]:
        return list(self.db.scalars(select(NextStepResponse).where(
            NextStepResponse.feedback_id == feedback_id).order_by(NextStepResponse.step)))

    def _steps(self, a: Assignment, steps: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
        if not 1 <= len(steps) <= 3:
            raise Refused("give one to three next steps")
        out = []
        for st in steps:
            text = _text(st.get("text"), "next step", STEP_MAX)
            sid = st.get("standard_id")
            if sid is not None and str(sid) not in a.standard_ids:
                raise Refused("a next step's standard must be one this work is tagged to")
            out.append({"text": text, "standard_id": str(sid) if sid else None})
        return out

    def give_feedback(self, actor_id: UUID, assignment_id: UUID, pupil_id: UUID, *,
                      next_steps: Sequence[dict[str, Any]], comment: str | None = None,
                      levels: dict[str, int] | None = None, points: int | None = None,
                      release: bool = False, now: datetime) -> Feedback:
        """Feedback for the pupil's current round. Unreleased feedback may be rewritten; once
        released it is final (the pupil's next round gets new feedback). Work marked in class
        (no hand-in) gets a submission row here so feedback has somewhere to live."""
        a = self._staff_assignment(actor_id, assignment_id)
        if a.status == "draft":
            raise Refused("publish the assignment first")
        if pupil_id not in set(self.directory.pupils_in(a.class_id)):
            raise NotFound("pupil")
        s = self._submission(a.id, pupil_id)
        if s is None and not a.response_types:
            s = Submission(organisation_id=a.organisation_id, assignment_id=a.id,
                           pupil_id=pupil_id, status="submitted", round=1, file_ids=[],
                           submitted_at=None, updated_at=now)
            self.db.add(s)
            self.db.flush()
        elif s is None or s.status == "draft":
            raise Refused("the pupil has not handed this in yet; mark it missing in the "
                          "gradebook if it is overdue")
        steps = self._steps(a, next_steps)
        try:
            if a.rubric_id is not None:
                r = self._rubric(a.organisation_id, a.rubric_id)
                marked = marking.mark_with_rubric(r.criteria, levels or {})
            else:
                if levels:
                    raise Refused("this assignment has no rubric")
                marked = marking.mark_with_points(points, a.max_points)
        except marking.RubricError as exc:
            raise Refused(str(exc)) from exc
        f = self._feedback(s.id, s.round)
        if f is not None and f.released_at is not None:
            raise Refused("feedback for this round is already released")
        if f is None:
            f = Feedback(organisation_id=a.organisation_id, assignment_id=a.id,
                         submission_id=s.id, pupil_id=pupil_id, round=s.round,
                         created_by=actor_id)
            self.db.add(f)
        f.rubric_id, f.levels, f.points, f.max_points = (a.rubric_id, marked.levels,
                                                         marked.points, marked.max_points)
        f.comment = _text(comment, "comment", COMMENT_MAX, required=False)
        f.next_steps, f.method_version = steps, marked.method_version
        self.db.flush()
        if release:
            self._release(actor_id, a, s, f, marked, now)
        return f

    def release(self, actor_id: UUID, feedback_id: UUID, now: datetime) -> Feedback:
        f = self.db.get(Feedback, feedback_id)
        if f is None:
            raise NotFound("feedback")
        a = self._staff_assignment(actor_id, f.assignment_id)
        if f.released_at is not None:
            return f
        s = self.db.get(Submission, f.submission_id)
        if s is None:
            raise NotFound("submission")
        marked = marking.Marked(f.points, f.max_points,
                                self._by_standard(a, f), dict(f.levels), f.method_version)
        self._release(actor_id, a, s, f, marked, now)
        return f

    def release_all(self, actor_id: UUID, assignment_id: UUID, now: datetime) -> int:
        """Release every unreleased feedback on an assignment at once (the usual teacher
        path)."""
        a = self._staff_assignment(actor_id, assignment_id)
        pending = list(self.db.scalars(scoped(select(Feedback).where(
            Feedback.assignment_id == a.id, Feedback.released_at.is_(None)),
            Feedback.organisation_id, {a.organisation_id})))
        for f in pending:
            self.release(actor_id, f.id, now)
        return len(pending)

    def _by_standard(self, a: Assignment, f: Feedback) -> dict[str, list[int]]:
        if a.rubric_id is None or not f.levels:
            return {}
        r = self._rubric(a.organisation_id, a.rubric_id)
        return marking.mark_with_rubric(r.criteria, f.levels).by_standard

    def _release(self, actor_id: UUID, a: Assignment, s: Submission, f: Feedback,
                 marked: marking.Marked, now: datetime) -> None:
        f.released_at = now
        s.status, s.updated_at = "returned", now
        self.db.flush()
        info = _info(a)
        self.gradebook.record_mark(actor_id, info, s.pupil_id,
                                   Mark(marked.points, marked.max_points, marked.by_standard,
                                        marked.method_version),
                                   source="rubric" if a.rubric_id else "teacher", now=now)
        self._evidence(a, f, marked, now)
        users = self.directory.user_ids_of_pupils([s.pupil_id])
        if s.pupil_id in users:
            notifier(self.db).send(users[s.pupil_id], "b3.feedback_ready",
                                   {"assignment_id": str(a.id), "title": a.title},
                                   Urgency.ROUTINE, dedupe_key=f"b3.fb.{f.id}",
                                   organisation_id=a.organisation_id)

    def _evidence(self, a: Assignment, f: Feedback, marked: marking.Marked,
                  now: datetime) -> None:
        """Released marks as teacher evidence per standard (score 0..1). Supervised in-class
        work is supervised evidence. Never practice."""
        if marked.points is None or not marked.max_points:
            return
        scores: dict[UUID, float] = {}
        if marked.by_standard:
            for sid, (pts, mx) in marked.by_standard.items():
                scores[UUID(sid)] = pts / mx if mx else 0.0
        else:
            for sid in a.standard_ids:
                scores[UUID(sid)] = marked.points / marked.max_points
        tags = self.standards.tags_of(list(scores))
        source = EvidenceSource.SUPERVISED if a.supervised else EvidenceSource.TEACHER
        events = [EvidenceEvent(pupil_id=f.pupil_id, standard_code=tags[sid].standard_code,
                                source=source, score=round(score, 4), at=now,
                                framework_id=tags[sid].framework_id,
                                organisation_id=a.organisation_id, origin_kind="b3.mark",
                                origin_id=f.id, method=EVIDENCE_METHOD)
                  for sid, score in sorted(scores.items(), key=lambda kv: str(kv[0]))
                  if sid in tags]
        if events:
            record_evidence(self.db, events)

    # ---- the pupil's and parent's view of feedback -----------------------------------------

    def _released(self, a: Assignment, pupil_id: UUID) -> list[Feedback]:
        return list(self.db.scalars(scoped(select(Feedback).where(
            Feedback.assignment_id == a.id, Feedback.pupil_id == pupil_id,
            Feedback.released_at.is_not(None)), Feedback.organisation_id, {a.organisation_id})
            .order_by(Feedback.round)))

    def _show_points(self, a: Assignment, f: Feedback, responses: Sequence[NextStepResponse],
                     *, parent: bool) -> bool:
        chain = self._chain(a.class_id)
        key = "gradebook.parents_see_marks" if parent else "gradebook.pupils_see_marks"
        if not self._on(key, chain):
            return False
        if parent:
            return True
        if self._on("assignments.points_after_next_steps", chain):
            return len(responses) >= len(f.next_steps)
        return True

    def my_feedback(self, pupil_id: UUID, assignment_id: UUID) -> list[dict[str, Any]]:
        a = self._pupil_assignment(pupil_id, assignment_id)
        out = []
        for f in self._released(a, pupil_id):
            rs = self._responses(f.id)
            out.append(feedback_json(f, rs, show_points=self._show_points(a, f, rs,
                                                                          parent=False)))
        return out

    def child_feedback(self, parent_id: UUID, assignment_id: UUID,
                       pupil_id: UUID) -> list[dict[str, Any]]:
        a = self._assignment(assignment_id)
        require_parent(self.directory, parent_id, pupil_id, a.class_id)
        if a.status == "draft":
            raise NotFound("assignment")
        out = []
        for f in self._released(a, pupil_id):
            rs = self._responses(f.id)
            out.append(feedback_json(f, rs, show_points=self._show_points(a, f, rs,
                                                                          parent=True)))
        return out

    def child_class_feedback(self, parent_id: UUID, class_id: UUID,
                             pupil_id: UUID) -> list[dict[str, Any]]:
        """A parent's child's released feedback in one class, newest first, with the title of
        the work: what was said and what the child did next."""
        c = require_parent(self.directory, parent_id, pupil_id, class_id)
        out = []
        for a in self._for_class(c.organisation_id, class_id):
            if a.status == "draft":
                continue
            for f in self._released(a, pupil_id):
                rs = self._responses(f.id)
                out.append({**feedback_json(f, rs, show_points=self._show_points(
                    a, f, rs, parent=True)), "assignment_id": str(a.id), "title": a.title,
                    "subject": a.subject})
        return sorted(out, key=lambda f: str(f["released_at"]), reverse=True)

    def respond(self, pupil_id: UUID, feedback_id: UUID, step: int,
                response: str) -> NextStepResponse:
        """The pupil says what they did about one next step. One answer per step; answering
        again returns the first answer (idempotent)."""
        f = self.db.get(Feedback, feedback_id)
        if f is None or f.pupil_id != pupil_id or f.released_at is None:
            raise NotFound("feedback")
        a = self._pupil_assignment(pupil_id, f.assignment_id)
        if not 0 <= step < len(f.next_steps):
            raise Refused("no such next step")
        done = self.db.scalar(select(NextStepResponse).where(
            NextStepResponse.feedback_id == f.id, NextStepResponse.step == step))
        if done is not None:
            return done
        r = NextStepResponse(organisation_id=a.organisation_id, feedback_id=f.id,
                             pupil_id=pupil_id, step=step,
                             response=_text(response, "response", RESPONSE_MAX))
        self.db.add(r)
        self.db.flush()
        return r
