"""HTTP API of the study space (Rasikh's notebook).

- Class staff: notebooks for their class, sources (released lessons, text resources, standards,
  their own notes), chat while preparing, study tools (draft, edit, share, withdraw), pupils'
  questions and what pupils needed (insights).
- Pupils: notebooks their teacher shared, chat (guide mode unless the teacher chose explain and
  the school allows it), find in sources, shared study tools, flashcard review.
Anything the caller may not see answers 404 (invariant 7). The clock is the server's
(invariant 5). Creating calls take an Idempotency-Key (invariant 6).
"""

import base64
import binascii
from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.config import Settings, get_settings
from app.modules.ai_gateway.provider import AIProvider
from app.modules.copilot.api import get_provider  # importing it binds contracts.ai_access
from app.modules.copilot.ports import SqlStandardLines
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.lessons.api import get_lessons
from app.modules.lessons.service import LessonsService
from app.modules.library.api import Clock, IdemKey, Lib, SchoolsDep
from app.modules.schools.service import Schools
from app.modules.standards.service import SqlStandardsService
from app.modules.study_space.ports import B2Lessons, LibraryResources
from app.modules.study_space.service import (
    Forbidden,
    NotFound,
    Refused,
    StudyService,
    notebook_json,
    output_json,
    source_json,
)

router = APIRouter(prefix="/api/v1/study", tags=["study space"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
Lang = Annotated[Literal["ar", "en"], Query()]


def get_study(db: Db, schools: SchoolsDep, lib: Lib,
              settings: Annotated[Settings, Depends(get_settings)],
              provider: Annotated[AIProvider | None, Depends(get_provider)],
              lessons: Annotated[LessonsService, Depends(get_lessons)]) -> StudyService:
    return StudyService(db, SchoolsProfileDirectory(schools), schools.store, provider,
                        B2Lessons(lessons), LibraryResources(lib),
                        SqlStandardLines(SqlStandardsService(db)),
                        model_in_qatar=settings.ai_model_in_qatar)


Svc = Annotated[StudyService, Depends(get_study)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (NotFound, Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except Refused as exc:
        raise HTTPException(422, str(exc)) from exc


def _pupil(who: Principal, schools: Schools) -> UUID | None:
    """The caller's pupil id if they sign in as a pupil, else None (staff)."""
    p = schools.pupil_of(who.user.id)
    return p.id if p is not None else None


def _need_pupil(who: Principal, schools: Schools) -> UUID:
    p = _pupil(who, schools)
    if p is None:
        raise HTTPException(404, "Not found")
    return p


def _now(clock: Callable[[], datetime]) -> datetime:
    return clock()


# ---- notebooks -----------------------------------------------------------------------------

@router.get("/classes/{class_id}/notebooks")
def list_notebooks(class_id: UUID, who: Me, svc: Svc,
                   schools: SchoolsDep) -> list[dict[str, Any]]:
    return _call(lambda: svc.notebooks(who.user.id, _pupil(who, schools), class_id))


class NotebookIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    language: Literal["ar", "en"] = "ar"


@router.post("/classes/{class_id}/notebooks", status_code=201)
def create_notebook(class_id: UUID, body: NotebookIn, who: Me, svc: Svc, key: IdemKey,
                    clock: Clock) -> dict[str, Any]:
    return notebook_json(_call(lambda: svc.create_notebook(
        who.user.id, class_id, title=body.title, language=body.language, client_key=key,
        now=_now(clock))))


@router.get("/notebooks/{notebook_id}")
def get_notebook(notebook_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
                 lang: Lang = "ar") -> dict[str, Any]:
    return _call(lambda: svc.notebook(who.user.id, _pupil(who, schools), notebook_id, lang))


class NotebookPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    pupil_mode: Literal["guide", "explain"] | None = None
    shared: bool | None = None


@router.patch("/notebooks/{notebook_id}")
def update_notebook(notebook_id: UUID, body: NotebookPatch, who: Me, svc: Svc,
                    clock: Clock) -> dict[str, Any]:
    return notebook_json(_call(lambda: svc.update_notebook(
        who.user.id, notebook_id, now=_now(clock), title=body.title,
        pupil_mode=body.pupil_mode, shared=body.shared)))


@router.post("/notebooks/{notebook_id}/archive")
def archive_notebook(notebook_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return notebook_json(_call(lambda: svc.archive_notebook(who.user.id, notebook_id,
                                                            _now(clock))))


# ---- sources -------------------------------------------------------------------------------

class SourceIn(BaseModel):
    kind: Literal["lesson", "resource", "standard", "note", "pdf"]
    ref_id: UUID | None = None
    title: str | None = Field(default=None, max_length=200)
    body: str | None = Field(default=None, max_length=20000)
    standard_ids: list[UUID] = Field(default_factory=list, max_length=20)
    # A PDF (kind "pdf"), base64; at most 10 MB once decoded. Only its text is kept.
    pdf_base64: str | None = Field(default=None, max_length=14_000_000)


def _pdf(b64: str | None) -> bytes | None:
    if b64 is None:
        return None
    try:
        return base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(422, "pdf is not valid base64") from exc


@router.post("/notebooks/{notebook_id}/sources", status_code=201)
def add_source(notebook_id: UUID, body: SourceIn, who: Me, svc: Svc, key: IdemKey,
               clock: Clock) -> dict[str, Any]:
    return source_json(_call(lambda: svc.add_source(
        who.user.id, notebook_id, kind=body.kind, client_key=key, now=_now(clock),
        ref_id=body.ref_id, title=body.title, body=body.body, pdf=_pdf(body.pdf_base64),
        standard_ids=body.standard_ids)), staff=True)


class SourcePatch(BaseModel):
    enabled: bool


@router.patch("/notebooks/{notebook_id}/sources/{source_id}")
def set_source(notebook_id: UUID, source_id: UUID, body: SourcePatch, who: Me,
               svc: Svc) -> dict[str, Any]:
    return source_json(_call(lambda: svc.set_source_enabled(who.user.id, notebook_id,
                                                            source_id, body.enabled)),
                       staff=True)


@router.delete("/notebooks/{notebook_id}/sources/{source_id}")
def remove_source(notebook_id: UUID, source_id: UUID, who: Me, svc: Svc,
                  clock: Clock) -> dict[str, Any]:
    return source_json(_call(lambda: svc.remove_source(who.user.id, notebook_id, source_id,
                                                       _now(clock))), staff=True)


@router.get("/notebooks/{notebook_id}/sources/{source_id}")
def read_source(notebook_id: UUID, source_id: UUID, who: Me, svc: Svc,
                schools: SchoolsDep) -> dict[str, Any]:
    return _call(lambda: svc.source_passages(who.user.id, _pupil(who, schools), notebook_id,
                                             source_id))


@router.get("/notebooks/{notebook_id}/find")
def find(notebook_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
         q: Annotated[str, Query(min_length=1, max_length=300)]) -> list[dict[str, Any]]:
    return _call(lambda: svc.find(who.user.id, _pupil(who, schools), notebook_id, q))


# ---- chat ----------------------------------------------------------------------------------

class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    language: Literal["ar", "en"] = "ar"


@router.post("/notebooks/{notebook_id}/ask")
def ask(notebook_id: UUID, body: AskIn, who: Me, svc: Svc, schools: SchoolsDep, key: IdemKey,
        clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.ask(who.user.id, _pupil(who, schools), notebook_id,
                                 body.question, client_key=key, now=_now(clock),
                                 language=body.language))


@router.get("/notebooks/{notebook_id}/turns")
def my_turns(notebook_id: UUID, who: Me, svc: Svc,
             schools: SchoolsDep) -> list[dict[str, Any]]:
    return _call(lambda: svc.turns(who.user.id, _pupil(who, schools), notebook_id))


@router.get("/notebooks/{notebook_id}/questions")
def pupils_questions(notebook_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.questions(who.user.id, notebook_id))


@router.get("/notebooks/{notebook_id}/insights")
def insights(notebook_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.insights(who.user.id, notebook_id))


# ---- study tools ---------------------------------------------------------------------------

class OutputIn(BaseModel):
    kind: Literal["study_guide", "flashcards", "practice_questions", "mind_map", "listen"]
    language: Literal["ar", "en"] = "ar"
    focus: str = Field(default="", max_length=600)


def _full(svc: StudyService, who: Principal, output_id: UUID) -> dict[str, Any]:
    return svc.output(who.user.id, None, output_id)


@router.post("/notebooks/{notebook_id}/outputs", status_code=201)
def request_output(notebook_id: UUID, body: OutputIn, who: Me, svc: Svc, key: IdemKey,
                   clock: Clock) -> dict[str, Any]:
    o = _call(lambda: svc.request_output(who.user.id, notebook_id, body.kind, client_key=key,
                                         now=_now(clock), language=body.language,
                                         focus=body.focus))
    return _full(svc, who, o.id)


@router.get("/outputs/{output_id}")
def get_output(output_id: UUID, who: Me, svc: Svc, schools: SchoolsDep) -> dict[str, Any]:
    return _call(lambda: svc.output(who.user.id, _pupil(who, schools), output_id))


class OutputEdit(BaseModel):
    content: dict[str, Any]


@router.put("/outputs/{output_id}")
def edit_output(output_id: UUID, body: OutputEdit, who: Me, svc: Svc) -> dict[str, Any]:
    o = _call(lambda: svc.edit_output(who.user.id, output_id, body.content))
    return _full(svc, who, o.id)


@router.post("/outputs/{output_id}/share")
def share_output(output_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    o = _call(lambda: svc.share_output(who.user.id, output_id, _now(clock)))
    return output_json(o, {}, staff=True)


@router.post("/outputs/{output_id}/withdraw")
def withdraw_output(output_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    o = _call(lambda: svc.withdraw_output(who.user.id, output_id, _now(clock)))
    return output_json(o, {}, staff=True)


# ---- flashcard review (pupils) -------------------------------------------------------------

@router.get("/outputs/{output_id}/due")
def due_cards(output_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
              clock: Clock) -> dict[str, Any]:
    pupil = _need_pupil(who, schools)
    return _call(lambda: svc.due_cards(pupil, output_id, _now(clock)))


class ReviewIn(BaseModel):
    result: Literal["knew", "again"]


@router.post("/outputs/{output_id}/cards/{card_id}/review")
def review_card(output_id: UUID, card_id: str, body: ReviewIn, who: Me, svc: Svc,
                schools: SchoolsDep, key: IdemKey, clock: Clock) -> dict[str, Any]:
    pupil = _need_pupil(who, schools)
    return _call(lambda: svc.review_card(pupil, output_id, card_id[:8], body.result,
                                         client_key=key, now=_now(clock)))
