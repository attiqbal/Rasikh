"""Feedback service: the only way other modules (and the API) use written work and feedback.

The loop is Singapore's: the pupil writes, the teacher gives feedback (optionally starting from an
AI draft), the pupil revises. Rules kept by code, each with a test:
- A pupil or parent sees feedback only after a teacher releases it. Drafts are staff-only.
- AI is optional and teacher-led: off unless the authority permits it and the school or class
  switches it on, and then only when a teacher asks for a draft on one piece of work.
- Children's data: by default a parent must have said yes for that pupil, and writing goes to a
  model outside Qatar only once the authority records it holds the PDPPL transfer permission.
- What is sent to the model is the minimum (see `ai_gateway.feedback_drafts`); every request,
  refusal included, is logged with what kinds of data went and how much, never the text.
- Writing that may disclose harm is never sent to an AI and is shown to the teacher first.
- No marks: nothing here is attainment, and attainment modules may not import this one.

Every call names the acting person and is authorised by memberships and rosters (invariant 7).
State changes carry a client key and are idempotent (invariant 6). `now` comes from the server
(invariant 5).
"""

import difflib
import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.modules.ai_gateway import feedback_drafts as fd
from app.modules.ai_gateway.provider import AIProvider
from app.modules.feedback import settings as fs
from app.modules.feedback.models import AIConsent, AIRequest, Feedback, Submission, WritingTask
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Membership, Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
SUBJECTS = ("arabic", "english", "islamic_education", "qatari_history", "social_studies",
            "science", "maths")
MAX_DRAFTS = 3
MAX_CRITERIA = fd.MAX_CRITERIA
MAX_TEXT = fd.MAX_WORK_CHARS
LIGHT_EDIT = 0.2  # a release that changed less than a fifth of the AI draft counts as light
DOHA = timezone(timedelta(hours=3))
# Kinds of data a draft request sends, recorded on every request (nothing else is ever sent).
FIELDS_SENT = ("language", "grade", "subject", "task_instructions", "success_criteria",
               "pupil_writing_masked")
CALLED = ("served", "failed", "rejected")  # outcomes where the provider was called


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


class Directory(Protocol):
    """Implemented by WS3's schools service (tests use an in-memory fake)."""

    def memberships_for(self, person_id: UUID) -> Sequence[Membership]: ...
    def school_class(self, class_id: UUID) -> SchoolClass | None: ...
    def scope_chain(self, class_id: UUID) -> ScopeChain: ...
    def pupils_in(self, class_id: UUID) -> Sequence[UUID]: ...
    def is_parent_of(self, parent_id: UUID, pupil_id: UUID) -> bool: ...


@dataclass(frozen=True)
class DraftResult:
    """The outcome of asking for an AI draft. `feedback` holds the draft when served."""

    outcome: str  # served, failed, rejected, refused, capped
    reason: str | None
    feedback: Feedback | None
    request_id: UUID


@dataclass
class FeedbackService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    provider: AIProvider | None  # None when no AI is configured for this deployment
    # True only when the configured model is hosted in Qatar (deployment config, not a school
    # setting). Otherwise drafts need the authority's recorded transfer permission.
    model_in_qatar: bool = False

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

    def _task(self, task_id: UUID, orgs: Sequence[UUID] | None = None) -> WritingTask:
        stmt = select(WritingTask).where(WritingTask.id == task_id)
        if orgs is not None:
            stmt = scoped(stmt, WritingTask.organisation_id, orgs)
        t = self.db.scalar(stmt)
        if t is None:
            raise NotFound("task")
        return t

    def _staff_submission(self, actor_id: UUID, submission_id: UUID
                          ) -> tuple[Submission, WritingTask, SchoolClass]:
        orgs = [m.organisation_id for m in self.directory.memberships_for(actor_id)
                if m.role in STAFF]
        s = self.db.scalar(scoped(select(Submission).where(Submission.id == submission_id),
                                  Submission.organisation_id, orgs))
        if s is None:
            raise NotFound("submission")
        t = self._task(s.task_id)
        try:
            c = self._require_staff(actor_id, t.class_id)
        except Forbidden as exc:  # staff of the school but not this class: do not reveal it
            raise NotFound("submission") from exc
        return s, t, c

    # ---- settings --------------------------------------------------------------------------

    def setting(self, key: str, chain: ScopeChain) -> Value:
        loader.load()
        d = REGISTRY.get(key)
        others = ({d.requires: self.settings_store.records(d.requires, chain)}
                  if d.requires else None)
        return resolve(key, self.settings_store.records(key, chain), others=others).value

    def _ai_on(self, chain: ScopeChain) -> bool:
        return (self.setting(fs.AI_PERMITTED.key, chain) is True
                and self.setting(fs.AI_DRAFTS.key, chain) is True)

    def _cap(self, chain: ScopeChain) -> int:
        v = self.setting(fs.DAILY_CAP.key, chain)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{fs.DAILY_CAP.key} is not a whole number")
        return v

    def _used_today(self, org: UUID, class_id: UUID, now: datetime) -> int:
        local = now.astimezone(DOHA)
        start = local.replace(hour=0, minute=0, second=0, microsecond=0)
        n = self.db.scalar(select(func.count()).select_from(AIRequest).where(
            AIRequest.organisation_id == org, AIRequest.class_id == class_id,
            AIRequest.created_at >= start, AIRequest.outcome.in_(CALLED)))
        return int(n or 0)

    def ai_status(self, actor_id: UUID, class_id: UUID, now: datetime) -> dict[str, Any]:
        """What the teacher's screen shows next to the "Draft with AI" button."""
        c = self._require_staff(actor_id, class_id)
        chain = self.directory.scope_chain(class_id)
        reason = None
        if self.setting(fs.AI_PERMITTED.key, chain) is not True:
            reason = "not_permitted"
        elif self.setting(fs.AI_DRAFTS.key, chain) is not True:
            reason = "not_enabled"
        elif self.provider is None:
            reason = "no_provider"
        elif not self._transfer_ok(chain):
            reason = "no_transfer_permission"
        used, cap = self._used_today(c.organisation_id, class_id, now), self._cap(chain)
        if reason is None and used >= cap:
            reason = "daily_cap"
        return {"available": reason is None, "reason": reason, "used_today": used, "cap": cap,
                "fields_sent": list(FIELDS_SENT),
                "parent_consent_needed": self.setting(fs.PARENT_CONSENT.key, chain) is True}

    def _transfer_ok(self, chain: ScopeChain) -> bool:
        return self.model_in_qatar or self.setting(fs.TRANSFER_PERMITTED.key, chain) is True

    # ---- parent consent --------------------------------------------------------------------

    def _consent(self, org: UUID, pupil_id: UUID) -> AIConsent | None:
        return self.db.scalar(scoped(select(AIConsent).where(AIConsent.pupil_id == pupil_id),
                                     AIConsent.organisation_id, [org])
                              .order_by(AIConsent.decided_at.desc(), AIConsent.id.desc())
                              .limit(1))

    def set_ai_consent(self, parent_id: UUID, pupil_id: UUID, class_id: UUID, granted: bool,
                       now: datetime) -> AIConsent:
        """A parent says yes or no to AI drafts on their child's writing at this school.
        Saying the same thing twice records nothing new."""
        c = self._class(class_id)
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise Forbidden("not this pupil's parent")
        self._require_pupil(pupil_id, class_id)
        last = self._consent(c.organisation_id, pupil_id)
        if last is not None and last.granted is granted:
            return last
        row = AIConsent(organisation_id=c.organisation_id, pupil_id=pupil_id,
                        parent_id=parent_id, granted=granted, decided_at=now)
        self.db.add(row)
        self.db.flush()
        return row

    def ai_consent(self, person_id: UUID, pupil_id: UUID, class_id: UUID) -> bool | None:
        """The current decision (None if no parent has answered), for the pupil's parent or the
        class's staff."""
        c = self._class(class_id)
        if not self.directory.is_parent_of(person_id, pupil_id):
            self._require_staff(person_id, class_id)
        last = self._consent(c.organisation_id, pupil_id)
        return None if last is None else last.granted

    # ---- tasks -----------------------------------------------------------------------------

    def set_task(self, actor_id: UUID, class_id: UUID, *, client_key: str, subject: str,
                 language: str, title: str, instructions: str, criteria: Sequence[str],
                 standard_id: UUID | None = None, due_at: datetime | None = None
                 ) -> WritingTask:
        c = self._require_staff(actor_id, class_id)
        existing = self.db.scalar(select(WritingTask).where(
            WritingTask.class_id == class_id, WritingTask.client_key == client_key))
        if existing is not None:
            return existing
        crit = [x.strip() for x in criteria if x.strip()]
        if subject not in SUBJECTS:
            raise Refused(f"subject must be one of {SUBJECTS}")
        if language not in fd.LANGUAGES:
            raise Refused("language must be ar or en")
        if not 1 <= len(crit) <= MAX_CRITERIA:
            raise Refused(f"give 1 to {MAX_CRITERIA} success criteria")
        if not title.strip() or not instructions.strip():
            raise Refused("a task needs a title and instructions")
        t = WritingTask(organisation_id=c.organisation_id, class_id=class_id, set_by=actor_id,
                        client_key=client_key, subject=subject, language=language,
                        title=title.strip()[:200], instructions=instructions.strip()[:2000],
                        criteria=[x[:300] for x in crit], standard_id=standard_id,
                        due_at=due_at)
        self.db.add(t)
        self.db.flush()
        return t

    def tasks_for_class(self, person_id: UUID, class_id: UUID) -> list[WritingTask]:
        """For staff of the class or pupils in it."""
        c = self._class(class_id)
        if person_id not in set(self.directory.pupils_in(class_id)):
            self._require_staff(person_id, class_id)
        return list(self.db.scalars(scoped(
            select(WritingTask).where(WritingTask.class_id == class_id)
            .order_by(WritingTask.created_at), WritingTask.organisation_id,
            [c.organisation_id])))

    # ---- pupil writing ---------------------------------------------------------------------

    def _drafts(self, task_id: UUID, pupil_id: UUID) -> list[Submission]:
        return list(self.db.scalars(select(Submission).where(
            Submission.task_id == task_id, Submission.pupil_id == pupil_id)
            .order_by(Submission.draft_no)))

    def _feedback_for(self, submission_id: UUID) -> Feedback | None:
        return self.db.scalar(select(Feedback).where(Feedback.submission_id == submission_id))

    def submit(self, pupil_id: UUID, task_id: UUID, text: str, *, client_key: str,
               now: datetime) -> Submission:
        """Send a draft. Before the teacher starts on it, the pupil may replace the text; once
        feedback is released, the pupil may send a new draft (up to `MAX_DRAFTS`)."""
        t = self._task(task_id)
        self._require_pupil(pupil_id, t.class_id)
        text = text.strip()
        if not text:
            raise Refused("empty")
        if len(text) > MAX_TEXT:
            raise Refused(f"writing is limited to {MAX_TEXT} characters")
        drafts = self._drafts(task_id, pupil_id)
        for d in drafts:
            if d.client_key == client_key:
                return d
        flag = fd.mentions_harm(text)
        if drafts:
            last = drafts[-1]
            fb = self._feedback_for(last.id)
            if fb is None:  # the teacher has not started: replace the text
                last.text, last.submitted_at, last.client_key = text, now, client_key
                last.safeguarding_flag = flag
                self.db.flush()
                return last
            if fb.status != "released":
                raise Refused("your teacher is reading this draft")
            if len(drafts) >= MAX_DRAFTS:
                raise Refused(f"at most {MAX_DRAFTS} drafts")
        s = Submission(organisation_id=t.organisation_id, task_id=task_id, pupil_id=pupil_id,
                       draft_no=len(drafts) + 1, client_key=client_key, text=text,
                       safeguarding_flag=flag, submitted_at=now)
        self.db.add(s)
        self.db.flush()
        return s

    # ---- AI drafts (teacher only) ----------------------------------------------------------

    def _brief(self, s: Submission, t: WritingTask, c: SchoolClass) -> tuple[fd.FeedbackBrief,
                                                                             int]:
        work, masked = fd.mask_work(s.text)
        return fd.FeedbackBrief(language=t.language, grade=c.grade, subject=t.subject,
                                task=t.instructions, criteria=tuple(t.criteria),
                                work=work), masked

    def ai_payload_preview(self, actor_id: UUID, submission_id: UUID) -> dict[str, Any]:
        """Exactly what would be sent to the model, so a teacher (or a school's data protection
        lead) can check it. Nothing is sent."""
        s, t, c = self._staff_submission(actor_id, submission_id)
        brief, masked = self._brief(s, t, c)
        req = fd.build_request(brief)
        return {"system": req.system, "user": req.user, "masked_count": masked,
                "fields_sent": list(FIELDS_SENT), "prompt_version": fd.PROMPT_VERSION,
                "will_send": not s.safeguarding_flag}

    def _log(self, s: Submission, t: WritingTask, actor_id: UUID, outcome: str,
             reason: str | None, now: datetime, *, model: str = "none", chars: int = 0,
             masked: int = 0, tin: int = 0, tout: int = 0) -> AIRequest:
        r = AIRequest(organisation_id=s.organisation_id, class_id=t.class_id,
                      submission_id=s.id, requested_by=actor_id,
                      prompt_version=fd.PROMPT_VERSION, model=model[:48], outcome=outcome,
                      reason=reason, fields_sent=list(FIELDS_SENT) if chars else [],
                      chars_sent=chars, masked_count=masked, tokens_in=tin, tokens_out=tout,
                      created_at=now)
        self.db.add(r)
        self.db.flush()
        return r

    def request_ai_draft(self, actor_id: UUID, submission_id: UUID, now: datetime, *,
                         fresh: bool = False) -> DraftResult:
        """A teacher asks for an AI draft on one piece of work. Returns the existing draft
        unless `fresh`. Every outcome, refusals included, is logged."""
        s, t, c = self._staff_submission(actor_id, submission_id)
        fb = self._feedback_for(s.id)
        if fb is not None and fb.status == "released":
            raise Refused("feedback already released")
        if fb is not None and fb.ai_request_id is not None and not fresh:
            return DraftResult("served", None, fb, fb.ai_request_id)
        chain = self.directory.scope_chain(t.class_id)

        def refuse(outcome: str, reason: str) -> DraftResult:
            return DraftResult(outcome, reason, None, self._log(s, t, actor_id, outcome,
                                                                 reason, now).id)

        if self.setting(fs.AI_PERMITTED.key, chain) is not True:
            return refuse("refused", "not_permitted")
        if self.setting(fs.AI_DRAFTS.key, chain) is not True:
            return refuse("refused", "not_enabled")
        if self.provider is None:
            return refuse("refused", "no_provider")
        if not self._transfer_ok(chain):
            return refuse("refused", "no_transfer_permission")
        if self.setting(fs.PARENT_CONSENT.key, chain) is True:
            consent = self._consent(s.organisation_id, s.pupil_id)
            if consent is None or not consent.granted:
                return refuse("refused", "no_parent_consent")
        if s.safeguarding_flag:
            return refuse("refused", "safeguarding")
        if self._used_today(c.organisation_id, t.class_id, now) >= self._cap(chain):
            return refuse("capped", "daily_cap")
        brief, masked = self._brief(s, t, c)
        out = fd.draft_feedback(self.provider, brief)
        r = self._log(s, t, actor_id, out.outcome, out.reason, now, model=out.model,
                      chars=out.chars_sent, masked=masked, tin=out.tokens_in,
                      tout=out.tokens_out)
        if out.draft is None:
            return DraftResult(out.outcome, out.reason, None, r.id)
        if fb is None:
            fb = Feedback(organisation_id=s.organisation_id, submission_id=s.id,
                          status="ai_draft", origin="teacher", previous=[])
            self.db.add(fb)
        fb.ai_draft = out.draft.as_json()
        fb.ai_draft_text = out.draft.as_text(t.language)
        fb.ai_request_id = r.id
        self.db.flush()
        return DraftResult("served", None, fb, r.id)

    # ---- release (teacher only) ------------------------------------------------------------

    def release(self, actor_id: UUID, submission_id: UUID, body: str, *, client_key: str,
                now: datetime) -> Feedback:
        """The teacher releases feedback (their own words, or an AI draft they have read and
        possibly edited). Releasing again replaces the text and keeps the old one."""
        s, _t, _c = self._staff_submission(actor_id, submission_id)
        body = body.strip()
        if not body:
            raise Refused("empty")
        fb = self._feedback_for(s.id)
        if fb is not None and fb.release_key == client_key:
            return fb
        if fb is None:
            fb = Feedback(organisation_id=s.organisation_id, submission_id=s.id,
                          status="released", origin="teacher", previous=[])
            self.db.add(fb)
        elif fb.status == "released":
            fb.previous = [*fb.previous, {"body": fb.body, "released_by": str(fb.released_by),
                                          "released_at": fb.released_at.isoformat()
                                          if fb.released_at else None}]
        if fb.ai_draft_text:
            share = 1 - difflib.SequenceMatcher(None, fb.ai_draft_text, body,
                                                autojunk=False).ratio()
            fb.edit_share = round(share, 3)
            fb.origin = "ai_unchanged" if body == fb.ai_draft_text.strip() else "ai_edited"
        else:
            fb.edit_share, fb.origin = None, "teacher"
        fb.status, fb.body, fb.release_key = "released", body, client_key
        fb.released_by, fb.released_at, fb.version = actor_id, now, (fb.version or 0) + 1
        self.db.flush()
        return fb

    # ---- views -----------------------------------------------------------------------------

    def class_queue(self, actor_id: UUID, task_id: UUID) -> list[dict[str, Any]]:
        """The teacher's list for one task: writing that may need a safeguarding conversation
        first, then work waiting for feedback, then drafts, then released."""
        orgs = [m.organisation_id for m in self.directory.memberships_for(actor_id)]
        t = self._task(task_id, orgs)
        self._require_staff(actor_id, t.class_id)
        subs = list(self.db.scalars(scoped(select(Submission).where(
            Submission.task_id == task_id), Submission.organisation_id, [t.organisation_id])))
        fbs = {f.submission_id: f for f in self.db.scalars(select(Feedback).where(
            Feedback.submission_id.in_([s.id for s in subs])))} if subs else {}
        order = {"waiting": 1, "ai_draft": 2, "released": 3}
        rows: list[dict[str, Any]] = []
        for s in subs:
            f = fbs.get(s.id)
            state = "waiting" if f is None else f.status
            rows.append({"submission_id": s.id, "pupil_id": s.pupil_id, "draft_no": s.draft_no,
                         "text": s.text, "submitted_at": s.submitted_at, "state": state,
                         "safeguarding_flag": s.safeguarding_flag,
                         "ai_draft": f.ai_draft_text if f else None,
                         "body": f.body if f else None})
        rows.sort(key=lambda r: (not r["safeguarding_flag"], order[r["state"]],
                                 r["submitted_at"]))
        return rows

    def _own(self, task: WritingTask, pupil_id: UUID, now: datetime | None) -> list[dict[str,
                                                                                    Any]]:
        out = []
        for s in self._drafts(task.id, pupil_id):
            f = self._feedback_for(s.id)
            released = f is not None and f.status == "released"
            if released and now is not None and f is not None and f.seen_at is None:
                f.seen_at = now
            out.append({"draft_no": s.draft_no, "text": s.text, "submitted_at": s.submitted_at,
                        # Drafts are never shown to pupils or parents; only released words.
                        "feedback": f.body if released and f else None,
                        "released_at": f.released_at if released and f else None,
                        "ai_assisted": bool(released and f and f.origin != "teacher")})
        self.db.flush()
        return out

    def pupil_view(self, pupil_id: UUID, task_id: UUID, now: datetime) -> dict[str, Any]:
        t = self._task(task_id)
        self._require_pupil(pupil_id, t.class_id)
        return {"task": {"title": t.title, "instructions": t.instructions,
                         "criteria": t.criteria, "language": t.language, "due_at": t.due_at},
                "drafts": self._own(t, pupil_id, now), "max_drafts": MAX_DRAFTS}

    def parent_view(self, parent_id: UUID, pupil_id: UUID, task_id: UUID) -> dict[str, Any]:
        t = self._task(task_id)
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise Forbidden("not this pupil's parent")
        self._require_pupil(pupil_id, t.class_id)
        return {"task": {"title": t.title, "criteria": t.criteria},
                "drafts": self._own(t, pupil_id, None)}

    def class_summary(self, actor_id: UUID, class_id: UUID) -> dict[str, Any]:
        """How AI drafts are working in this class, for the teacher and school leaders: the
        Phase 3 learning gate is "teachers approve most AI drafts with light edits". Counts
        only; no pupil is named."""
        c = self._require_staff(actor_id, class_id)
        task_ids = [t.id for t in self.db.scalars(scoped(select(WritingTask).where(
            WritingTask.class_id == class_id), WritingTask.organisation_id,
            [c.organisation_id]))]
        reqs = list(self.db.scalars(scoped(select(AIRequest).where(
            AIRequest.class_id == class_id), AIRequest.organisation_id, [c.organisation_id])))
        outcomes: dict[str, int] = {}
        for r in reqs:
            outcomes[r.outcome] = outcomes.get(r.outcome, 0) + 1
        released: list[tuple[Feedback, Submission]] = [
            (f, s) for f, s in self.db.execute(
                select(Feedback, Submission)
                .join(Submission, Feedback.submission_id == Submission.id)
                .where(Submission.task_id.in_(task_ids), Feedback.status == "released"))
        ] if task_ids else []
        shares = [f.edit_share for f, _ in released if f.edit_share is not None]
        hours = [(f.released_at - s.submitted_at).total_seconds() / 3600
                 for f, s in released if f.released_at]
        return {
            "ai_requests": outcomes,
            "released": len(released),
            "released_from_ai": len(shares),
            "unchanged": sum(1 for f, _ in released if f.origin == "ai_unchanged"),
            "light_edits": sum(1 for x in shares if 0 < x < LIGHT_EDIT),
            "heavy_edits": sum(1 for x in shares if x >= LIGHT_EDIT),
            "teacher_only": sum(1 for f, _ in released if f.origin == "teacher"),
            "median_edit_share": round(statistics.median(shares), 3) if shares else None,
            "median_hours_to_feedback": round(statistics.median(hours), 1) if hours else None,
            "light_edit_threshold": LIGHT_EDIT,
        }


def erase_pupil(db: Session, pupil_id: UUID) -> None:
    """Delete a pupil's writing, feedback and AI request log (right to erasure)."""
    db.execute(delete(AIConsent).where(AIConsent.pupil_id == pupil_id))
    ids = list(db.scalars(select(Submission.id).where(Submission.pupil_id == pupil_id)))
    if not ids:
        db.flush()
        return
    db.execute(delete(Feedback).where(Feedback.submission_id.in_(ids)))
    db.execute(delete(AIRequest).where(AIRequest.submission_id.in_(ids)))
    db.execute(delete(Submission).where(Submission.id.in_(ids)))
    db.flush()
