import logging
from collections.abc import Awaitable, Callable
from typing import Any

import redis
from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from psycopg.errors import UniqueViolation
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_engine
from app.api.privacy import router as privacy_router
from app.api.tutor import router as tutor_router
from app.config import get_settings
from app.modules.assessment.api import router as practice_router
from app.modules.assessment.exam_api import router as exam_router
from app.modules.assessment.exam_help_api import router as exam_help_router
from app.modules.attendance.api import router as attendance_router  # B1
from app.modules.billing.api import router as billing_router
from app.modules.billing.payments_api import router as payments_router
from app.modules.billing.payments_api import webhook_router as stripe_webhook_router
from app.modules.comms.api import router as family_router  # B5
from app.modules.continuity.api import router as continuity_router
from app.modules.files.api import router as files_router
from app.modules.identity import national_id  # b2031/B4
from app.modules.identity.api import router as identity_router
from app.modules.identity.class_sign_in_api import router as class_sign_in_router  # b2031/B4
from app.modules.identity.sso_api import router as sso_router  # b2031/B4
from app.modules.learn.api import router as learn_router
from app.modules.learn.deck_api import router as decks_router
from app.modules.learn.traps_api import router as traps_router
from app.modules.learner_intelligence.api import router as profile_router
from app.modules.learning_loop.api import router as loop_router
from app.modules.meetings.api import router as meetings_router
from app.modules.national.api import router as national_router
from app.modules.privacy.api import router as privacy_b0_router
from app.modules.readiness.api import router as readiness_router
from app.modules.reports.api import router as reports_router
from app.modules.roster_import.api import router as roster_import_router  # b2031/B4
from app.modules.safeguarding.api import router as safeguarding_router  # B6
from app.modules.school_questions.api import router as school_questions_router
from app.modules.schools.api import router as schools_router
from app.modules.standards.api import router as standards_router
from app.modules.study_planner.api import router as study_plan_router
from app.modules.thinking_skills.api import router as thinking_router
from app.modules.timetable.api import router as timetable_router  # B1

# --- b2031 B3 ---
# isort: split
from app.modules.assignments.api import router as assignments_router
from app.modules.gradebook.api import router as gradebook_router
from app.modules.pathways.api import router as pathways_router
from app.modules.reading_fluency.api import router as reading_router  # P5
from app.modules.retrieval.api import router as retrieval_router

# --- end B3 ---


def _bind_b9_tasks() -> None:
    """The in-task tutor reads B3's set tasks. Bound here because the AI layer may not import
    B3 (it reaches the learning loop and scoring)."""
    from app.modules.assignments.api import get_b3
    from app.modules.copilot.ports import B3Tasks, bind_tasks
    from app.modules.learning_loop.api import get_loop

    bind_tasks(lambda db, schools: B3Tasks(get_b3(db, schools, get_loop(db, schools)).assignments))


_bind_b9_tasks()


def _bind_retrieval_lessons() -> None:
    """Weekly retrieval also reads lessons planned for the class (B2). Bound here so B3 and B2
    do not import each other."""
    from app.modules.lessons.api import get_lessons
    from app.modules.library.api import get_library
    from app.modules.retrieval.service import LessonsTaught, bind_source

    bind_source(lambda db, schools: LessonsTaught(
        get_lessons(db, schools, get_library(db, schools))))


_bind_retrieval_lessons()


def _bind_early_warning() -> None:
    """Early warning reads B3's handed-in work and the learning loop's bands, practice days and
    live answers. Bound here so the deterministic flags module imports neither."""
    from app.modules.assignments.api import get_b3
    from app.modules.early_warning import sources
    from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
    from app.modules.learning_loop.api import get_loop

    def signals(db: Any, schools: Any) -> sources.LearningSignals:
        loop = get_loop(db, schools)
        return sources.LearningSignals(SchoolsProfileDirectory(schools),
                                       get_b3(db, schools, loop).assignments, loop)

    def answers(db: Any, schools: Any) -> sources.LoopAnswers:
        return sources.LoopAnswers(get_loop(db, schools))

    sources.bind(signals, answers, answers)


_bind_early_warning()

def _register_evidence_sections() -> None:
    """What B2, B3 and B5 add to the school evidence pack. Registered here so the pack imports
    none of them and none of them imports the pack."""
    from app.modules.assignments.evidence_section import GradebookSection
    from app.modules.comms.evidence_section import ParentMessagesSection
    from app.modules.evidence_pack import sections
    from app.modules.lessons.evidence_section import LessonsSection

    for section in (LessonsSection(), GradebookSection(), ParentMessagesSection()):
        sections.register(section)


_register_evidence_sections()

log = logging.getLogger(__name__)
_dev = get_settings().env == "development"
# The interactive docs list every admin and billing endpoint: only in development.
app = FastAPI(title="Rasikh API", version="0.1.0",
              docs_url="/api/v1/docs" if _dev else None,
              redoc_url=None,
              openapi_url="/api/v1/openapi.json" if _dev else None)


ALREADY_SAVED = "This was already saved. Refresh the page to see it."


@app.exception_handler(IntegrityError)
async def saved_twice(request: Request, exc: IntegrityError) -> Response:
    """Two requests saved the same thing at the same moment (a double click, two tabs). The first
    one stands, the second is rolled back, and the person is told so. Anything else is a fault."""
    if isinstance(exc.orig, UniqueViolation):
        log.warning("saved twice: %s %s", request.method, exc.orig.diag.constraint_name)
        return JSONResponse({"detail": ALREADY_SAVED}, status_code=409)
    raise exc


@app.middleware("http")
async def api_security_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Never let a shared cache store an API answer; stop content sniffing."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    if request.url.path.startswith("/api/v1/") and request.url.path != "/api/v1/health":
        response.headers.setdefault("Cache-Control", "no-store")
    return response

app.include_router(identity_router)
app.include_router(practice_router)
app.include_router(exam_router)
app.include_router(exam_help_router)
app.include_router(learn_router)
app.include_router(traps_router)
app.include_router(decks_router)
app.include_router(tutor_router)
app.include_router(privacy_router)
app.include_router(study_plan_router)
app.include_router(standards_router)
app.include_router(readiness_router)
app.include_router(national_router)
app.include_router(billing_router)
app.include_router(payments_router)
app.include_router(stripe_webhook_router)
app.include_router(schools_router)
app.include_router(loop_router)
app.include_router(reports_router)
app.include_router(profile_router)
app.include_router(thinking_router)
# ---- B0 (Rasikh 2031): begin ----
app.include_router(files_router)
app.include_router(privacy_b0_router)
# ---- B0 (Rasikh 2031): end ----
# ---- Rasikh 2031 stream routers (append only) ----
app.include_router(timetable_router)  # B1
app.include_router(attendance_router)  # B1
# --- b2031/B4 ---
app.include_router(sso_router)
app.include_router(roster_import_router)
app.include_router(class_sign_in_router)
national_id.bind_from_settings(get_settings())
# --- end B4 ---


# --- B2 lessons and library (begin) ---
def _include_b2() -> None:
    """B2 routers, kept in one block so parallel streams append without conflicts."""
    from app.modules.lessons.api import router as lessons_router
    from app.modules.library.api import exemptions_router
    from app.modules.library.api import router as library_router

    app.include_router(library_router)
    app.include_router(exemptions_router)
    app.include_router(lessons_router)


_include_b2()
# --- B2 lessons and library (end) ---
# --- b2031 B3 ---
app.include_router(assignments_router)
app.include_router(gradebook_router)
app.include_router(retrieval_router)
app.include_router(pathways_router)
app.include_router(reading_router)
app.include_router(school_questions_router)
# --- end B3 ---

# --- B6 safeguarding (Rasikh 2031) ---
app.include_router(safeguarding_router)
# --- end B6 ---
# --- B5 families and messages (Rasikh 2031) ---
app.include_router(family_router)
# --- end B5 ---
# --- B7 (evidence pack) ---
from app.modules.evidence_pack.api import router as evidence_router  # noqa: E402

app.include_router(evidence_router)
# --- end B7 ---
# ---- B8 (Rasikh 2031) routers: begin ----
app.include_router(meetings_router)
app.include_router(continuity_router)
# ---- B8 (Rasikh 2031) routers: end ----

# ---- Wellbeing check-in ----
from app.modules.wellbeing.api import router as wellbeing_router  # noqa: E402

app.include_router(wellbeing_router)
# ---- end wellbeing check-in ----

# ---- B9 (Rasikh 2031 AI layer) ----
from app.modules.copilot.api import router as copilot_router  # noqa: E402
from app.modules.early_warning.api import router as early_warning_router  # noqa: E402

app.include_router(copilot_router)
app.include_router(early_warning_router)
# ---- end B9 ----

# ---- B10 (Rasikh 2031) open standards and exam prep: begin ----
from app.modules.exam_prep.api import router as exam_prep_router  # noqa: E402
from app.modules.interop.api import agent_router as interop_agent_router  # noqa: E402
from app.modules.interop.api import public_router as interop_public_router  # noqa: E402
from app.modules.interop.api import router as interop_router  # noqa: E402

app.include_router(interop_router)
app.include_router(interop_public_router)
app.include_router(interop_agent_router)
app.include_router(exam_prep_router)
# ---- B10 (Rasikh 2031) open standards and exam prep: end ----

# ---- Study space (notebook) ----
from app.modules.ai_lab.api import router as ai_lab_router  # noqa: E402
from app.modules.study_space.api import router as study_space_router  # noqa: E402

app.include_router(study_space_router)
app.include_router(ai_lab_router)
# ---- end study space ----


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Liveness probe. Contains no secrets or environment values."""
    return {"status": "ok", "env": get_settings().env}


@app.get("/api/v1/health/ready")
def ready(engine: Engine = Depends(get_engine)) -> JSONResponse:  # noqa: B008
    """Readiness probe for the uptime monitor (docs/operations/DEPLOYMENT.md): can the API
    reach its database, and the rate-limit store when one is in use? Answers 503 when it
    cannot, so a server that is up but cannot serve a lesson still raises the alarm. Says which
    part failed and nothing else: no addresses, names or error text."""
    parts = {"database": _reaches_database(engine), "rate_limits": _reaches_rate_limits()}
    ok = all(parts.values())
    body = {"status": "ok" if ok else "unavailable",
            **{name: "ok" if up else "unavailable" for name, up in parts.items()}}
    return JSONResponse(body, status_code=200 if ok else 503)


def _reaches_database(engine: Engine) -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("select 1"))
        return True
    except Exception:
        log.warning("readiness: the database did not answer")
        return False


def _reaches_rate_limits() -> bool:
    settings = get_settings()
    if settings.rate_limit_backend != "redis":
        return True
    try:
        client = redis.Redis.from_url(settings.redis_url, socket_timeout=2,
                                      socket_connect_timeout=2)
        try:
            return bool(client.ping())
        finally:
            client.close()
    except Exception:
        log.warning("readiness: the rate-limit store did not answer")
        return False
