"""HTTP API of the AI lab's prompt studio (B11). Pupils (Grade 8 and up, with B9's permission)
and class staff run prompts in their class; staff read their class's pupil runs. Anything the
caller may not see answers 404 (invariant 7). The clock is the server's (invariant 5). A run
takes an Idempotency-Key (invariant 6)."""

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
from app.modules.ai_lab.service import NotFound, PromptStudio, Refused
from app.modules.copilot.api import get_provider  # importing it binds contracts.ai_access
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.library.api import Clock, IdemKey, SchoolsDep
from app.modules.schools.service import Schools

router = APIRouter(prefix="/api/v1/ai-lab", tags=["ai lab"], dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
Lang = Annotated[Literal["ar", "en"], Query()]


def get_studio(db: Db, schools: SchoolsDep,
               settings: Annotated[Settings, Depends(get_settings)],
               provider: Annotated[AIProvider | None, Depends(get_provider)]) -> PromptStudio:
    return PromptStudio(db, SchoolsProfileDirectory(schools), schools.store, provider,
                        model_in_qatar=settings.ai_model_in_qatar)


Svc = Annotated[PromptStudio, Depends(get_studio)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except Refused as exc:
        raise HTTPException(422, str(exc)) from exc


def _pupil(who: Principal, schools: Schools) -> UUID | None:
    p = schools.pupil_of(who.user.id)
    return p.id if p is not None else None


def _now(clock: Callable[[], datetime]) -> datetime:
    return clock()


@router.get("/classes/{class_id}/prompt-studio")
def studio(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
           lang: Lang = "ar") -> dict[str, Any]:
    return _call(lambda: svc.studio(who.user.id, _pupil(who, schools), class_id, lang))


class RunIn(BaseModel):
    challenge: str = Field(max_length=24)
    prompt: str = Field(min_length=1, max_length=1200)
    language: Literal["ar", "en"]


@router.post("/classes/{class_id}/prompt-studio/runs", status_code=201)
def run(class_id: UUID, body: RunIn, who: Me, svc: Svc, schools: SchoolsDep, key: IdemKey,
        clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.run(who.user.id, _pupil(who, schools), class_id,
                                 challenge=body.challenge, prompt=body.prompt,
                                 language=body.language, client_key=key, now=_now(clock)))


@router.get("/classes/{class_id}/prompt-studio/runs")
def mine(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
         clock: Clock) -> list[dict[str, Any]]:
    return _call(lambda: svc.mine(who.user.id, _pupil(who, schools), class_id, _now(clock)))


@router.get("/classes/{class_id}/prompt-studio/pupil-runs")
def pupil_runs(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
               clock: Clock) -> list[dict[str, Any]]:
    if _pupil(who, schools) is not None:
        raise HTTPException(404, "Not found")
    return _call(lambda: svc.class_runs(who.user.id, class_id, _now(clock)))
