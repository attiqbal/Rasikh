"""HTTP API of the teacher-controlled AI layer (Rasikh 2031, B9).

- Teachers: the class AI panel (status, allow/restrict per feature, history), per-task tutor
  settings, hint logs, pupils' lesson questions, copilot drafts and jobs, usage.
- Pupils: hints on their set tasks (one level at a time), questions about a released lesson.
- Parents: yes or no to AI help for their child.
- Anyone signed in: the public register of AI features (owner, data sent, checks, notice).
Anything the caller may not see answers 404 (invariant 7). The clock is the server's
(invariant 5). Creating calls take an Idempotency-Key (invariant 6).

Importing this module binds `contracts.ai_access` to B9's implementation.
"""

from collections.abc import Callable
from datetime import timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_mailer
from app.config import Settings, get_settings
from app.modules.ai_gateway.provider import AIProvider, build_provider
from app.modules.contracts import ai_access
from app.modules.copilot import features
from app.modules.copilot.access import SqlAiAccess
from app.modules.copilot.ports import (
    Directory,
    LessonSource,
    SqlStandardLines,
    TaskSource,
    tasks_for,
)
from app.modules.copilot.service import (
    CopilotService,
    Forbidden,
    NotFound,
    Refused,
    draft_json,
    job_json,
)
from app.modules.identity.service import IdentityService
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.learning_loop.api import Clock, IdemKey, SchoolsDep
from app.modules.lessons import api as lessons_api
from app.modules.lessons.service import LessonsService
from app.modules.policy.store import SettingStore
from app.modules.schools.service import Schools
from app.modules.schools.store import DbSettingStore
from app.modules.standards.service import SqlStandardsService


def _context(db: Session) -> tuple[Directory, SettingStore]:
    schools = Schools(db, IdentityService(db, get_mailer(), get_settings()))
    return SchoolsProfileDirectory(schools), DbSettingStore(db)


ai_access.ACCESS.bind(SqlAiAccess(_context))

router = APIRouter(prefix="/api/v1/ai", tags=["teacher-controlled AI"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
Lang = Annotated[Literal["ar", "en"], Query()]


def get_provider(settings: Annotated[Settings, Depends(get_settings)]) -> AIProvider | None:
    if settings.ai_provider == "stub" and settings.env != "development":
        return None  # the canned test provider is never shown to pupils as an "AI"
    return build_provider(settings.ai_provider, settings.ai_api_key, settings.ai_model,
                          settings.ai_timeout_s)


def get_lessons(lessons: Annotated[LessonsService, Depends(lessons_api.get_lessons)]
                ) -> LessonSource:
    from app.modules.study_space.ports import B2Lessons  # study_space imports this module

    return B2Lessons(lessons)


def get_tasks(db: Db, schools: SchoolsDep) -> TaskSource:
    return tasks_for(db, schools)  # B3's assignments, bound in app.main


def get_copilot(db: Db, schools: SchoolsDep,
                settings: Annotated[Settings, Depends(get_settings)],
                provider: Annotated[AIProvider | None, Depends(get_provider)],
                lessons: Annotated[LessonSource, Depends(get_lessons)],
                tasks: Annotated[TaskSource, Depends(get_tasks)]) -> CopilotService:
    return CopilotService(db, SchoolsProfileDirectory(schools), schools.store, provider,
                          lessons, tasks, SqlStandardLines(SqlStandardsService(db)),
                          model_in_qatar=settings.ai_model_in_qatar)


Svc = Annotated[CopilotService, Depends(get_copilot)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (NotFound, Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except Refused as exc:
        raise HTTPException(422, str(exc)) from exc


def _pupil(who: Principal, schools: Schools) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


# ---- the public register (MCIT transparency) --------------------------------------------------

@router.get("/features")
def ai_features(who: Me) -> list[dict[str, object]]:
    return features.public_register()


# ---- teacher: class AI panel (D4) -------------------------------------------------------------

@router.get("/classes/{class_id}")
def class_status(class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.status(who.user.id, class_id))


class ControlIn(BaseModel):
    feature: Literal["task_tutor", "ask_lesson", "handwriting_read", "ai_subject_genai",
                     "study_space", "oral_transcribe"]
    allowed: bool
    reason: str | None = Field(default=None, max_length=300)


@router.post("/classes/{class_id}/controls", status_code=201)
def set_control(class_id: UUID, body: ControlIn, who: Me, svc: Svc, key: IdemKey,
                clock: Clock) -> dict[str, Any]:
    row = _call(lambda: svc.set_class_control(who.user.id, class_id, body.feature, body.allowed,
                                              client_key=key, now=clock(), reason=body.reason))
    return {"feature": row.feature, "allowed": row.allowed, "set_at": row.set_at}


@router.get("/classes/{class_id}/controls")
def control_history(class_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.control_history(who.user.id, class_id))


class TaskAiIn(BaseModel):
    mode: Literal["off", "hints"]
    hints: list[str] = Field(default_factory=list, max_length=3)
    withheld: list[str] = Field(default_factory=list, max_length=10)


@router.put("/tasks/{assignment_id}")
def set_task_ai(assignment_id: UUID, body: TaskAiIn, who: Me, svc: Svc,
                clock: Clock) -> dict[str, Any]:
    _call(lambda: svc.set_task_ai(who.user.id, assignment_id, mode=body.mode, hints=body.hints,
                                  withheld=body.withheld, now=clock()))
    return _call(lambda: svc.task_ai(who.user.id, assignment_id))


@router.get("/tasks/{assignment_id}")
def task_ai(assignment_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.task_ai(who.user.id, assignment_id))


@router.get("/classes/{class_id}/hints")
def tutor_log(class_id: UUID, who: Me, svc: Svc,
              assignment_id: UUID | None = None) -> dict[str, Any]:
    return _call(lambda: svc.tutor_log(who.user.id, class_id, assignment_id))


@router.get("/classes/{class_id}/lesson-questions")
def lesson_questions(class_id: UUID, who: Me, svc: Svc,
                     lesson_id: UUID | None = None) -> list[dict[str, Any]]:
    return _call(lambda: svc.lesson_questions(who.user.id, class_id, lesson_id))


@router.get("/classes/{class_id}/usage")
def usage(class_id: UUID, who: Me, svc: Svc, clock: Clock,
          days: Annotated[int, Query(ge=1, le=366)] = 30) -> dict[str, Any]:
    return _call(lambda: svc.usage(who.user.id, class_id, clock() - timedelta(days=days)))


# ---- pupil: hints inside a set task, questions about a lesson ---------------------------------

class HintIn(BaseModel):
    level: int = Field(ge=1, le=3)
    note: str = Field(default="", max_length=300)


@router.get("/me/classes/{class_id}/features")
def my_features(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep) -> dict[str, bool]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.my_features(pupil, class_id))


@router.get("/me/tasks/{assignment_id}/hints")
def my_hints(assignment_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
             clock: Clock) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.my_hints(pupil, assignment_id, clock()))


@router.post("/me/tasks/{assignment_id}/hints", status_code=201)
def ask_hint(assignment_id: UUID, body: HintIn, who: Me, svc: Svc, schools: SchoolsDep,
             key: IdemKey, clock: Clock, language: Lang = "ar") -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.ask_hint(pupil, assignment_id, body.level, client_key=key,
                                      now=clock(), language=language, note=body.note))


class QuestionIn(BaseModel):
    question: str = Field(min_length=1, max_length=400)


@router.post("/classes/{class_id}/lessons/{lesson_id}/questions", status_code=201)
def ask_lesson(class_id: UUID, lesson_id: UUID, body: QuestionIn, who: Me, svc: Svc,
               schools: SchoolsDep, key: IdemKey, clock: Clock,
               language: Lang = "ar") -> dict[str, Any]:
    p = schools.pupil_of(who.user.id)
    pupil = p.id if p is not None else None  # staff preview when not a pupil
    return _call(lambda: svc.ask_lesson(who.user.id, pupil, class_id, lesson_id, body.question,
                                        client_key=key, now=clock(), language=language))


# ---- parent: consent --------------------------------------------------------------------------

class ConsentIn(BaseModel):
    granted: bool


@router.put("/classes/{class_id}/pupils/{pupil_id}/consent")
def set_consent(class_id: UUID, pupil_id: UUID, body: ConsentIn, who: Me, svc: Svc,
                clock: Clock) -> dict[str, Any]:
    row = _call(lambda: svc.set_consent(who.user.id, pupil_id, class_id, body.granted,
                                        clock()))
    return {"granted": row.granted, "decided_at": row.decided_at}


@router.get("/classes/{class_id}/pupils/{pupil_id}/consent")
def consent(class_id: UUID, pupil_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return {"granted": _call(lambda: svc.consent(who.user.id, pupil_id, class_id))}


# ---- teacher copilot --------------------------------------------------------------------------

class DraftIn(BaseModel):
    kind: Literal["lesson_plan", "differentiated_task", "parent_message", "lesson_recap"]
    language: Literal["ar", "en"]
    subject: str = Field(min_length=2, max_length=32)
    standard_ids: list[UUID] = Field(default_factory=list, max_length=8)
    notes: str = Field(default="", max_length=2000)


@router.post("/classes/{class_id}/drafts", status_code=201)
def request_draft(class_id: UUID, body: DraftIn, who: Me, svc: Svc, key: IdemKey,
                  clock: Clock) -> dict[str, Any]:
    return draft_json(_call(lambda: svc.request_draft(
        who.user.id, class_id, body.kind, client_key=key, now=clock(), language=body.language,
        subject=body.subject, standard_ids=body.standard_ids, notes=body.notes)))


@router.get("/classes/{class_id}/drafts")
def my_drafts(class_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.my_drafts(who.user.id, class_id))


class UseIn(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


@router.post("/drafts/{draft_id}/use")
def use_draft(draft_id: UUID, body: UseIn, who: Me, svc: Svc,
              clock: Clock) -> dict[str, Any]:
    return draft_json(_call(lambda: svc.use_draft(who.user.id, draft_id, body.text, clock())))


@router.post("/drafts/{draft_id}/discard")
def discard_draft(draft_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return draft_json(_call(lambda: svc.discard_draft(who.user.id, draft_id, clock())))


class JobIn(BaseModel):
    template: Literal["lesson_and_task", "week_pack", "parent_week"]
    language: Literal["ar", "en"]
    subject: str = Field(min_length=2, max_length=32)
    standard_ids: list[UUID] = Field(default_factory=list, max_length=8)
    notes: str = Field(default="", max_length=2000)


@router.post("/classes/{class_id}/jobs", status_code=201)
def propose_job(class_id: UUID, body: JobIn, who: Me, svc: Svc, key: IdemKey,
                clock: Clock) -> dict[str, Any]:
    return job_json(_call(lambda: svc.propose_job(
        who.user.id, class_id, body.template, client_key=key, now=clock(),
        language=body.language, subject=body.subject, standard_ids=body.standard_ids,
        notes=body.notes)))


@router.get("/classes/{class_id}/jobs")
def my_jobs(class_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.my_jobs(who.user.id, class_id))


@router.post("/jobs/{job_id}/sign-off")
def sign_off_job(job_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return job_json(_call(lambda: svc.sign_off_job(who.user.id, job_id, clock())))


@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return job_json(_call(lambda: svc.cancel_job(who.user.id, job_id)))
