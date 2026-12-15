"""HTTP API of early-warning flags and the class pulse (B9). Class staff only; anything else
answers 404 (invariant 7). No pupil, parent or authority endpoint exists, by design."""

from collections.abc import Callable
from datetime import timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.early_warning.ports import NoSignals, SignalSource
from app.modules.early_warning.pulse import AnswerFeed, NoAnswers
from app.modules.early_warning.service import EarlyWarningService, NotFound, Refused
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.learning_loop.api import Clock, IdemKey, SchoolsDep

router = APIRouter(prefix="/api/v1/early-warning", tags=["early warning"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]


def get_signals() -> SignalSource:
    return NoSignals()  # B3 assignments + WS4 check-ins adapter once B3 merges


def get_answers() -> AnswerFeed:
    return NoAnswers()  # B3 check-everyone + WS4 practice answers once B3 merges


def get_service(db: Db, schools: SchoolsDep,
                signals: Annotated[SignalSource, Depends(get_signals)],
                answers: Annotated[AnswerFeed, Depends(get_answers)]) -> EarlyWarningService:
    return EarlyWarningService(db, SchoolsProfileDirectory(schools), schools.store, signals,
                               answers)


Svc = Annotated[EarlyWarningService, Depends(get_service)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except Refused as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/classes/{class_id}")
def flags(class_id: UUID, who: Me, svc: Svc,
          include_closed: bool = False) -> list[dict[str, Any]]:
    return _call(lambda: svc.flags(who.user.id, class_id, include_closed=include_closed))


@router.post("/classes/{class_id}/run")
def run(class_id: UUID, who: Me, svc: Svc, clock: Clock) -> list[dict[str, Any]]:
    return _call(lambda: svc.run(who.user.id, class_id, clock()))


class FollowUpIn(BaseModel):
    action: Literal["talked_with_pupil", "contacted_family", "adjusted_teaching",
                    "referred_welfare", "no_action_needed"]
    note: str | None = Field(default=None, max_length=300)


@router.post("/flags/{flag_id}/follow-ups", status_code=201)
def follow_up(flag_id: UUID, body: FollowUpIn, who: Me, svc: Svc, key: IdemKey,
              clock: Clock) -> dict[str, Any]:
    u = _call(lambda: svc.follow_up(who.user.id, flag_id, body.action, client_key=key,
                                    now=clock(), note=body.note))
    return {"action": u.action, "note": u.note, "at": u.at}


@router.get("/classes/{class_id}/pulse/{source_ref}")
def class_pulse(class_id: UUID, source_ref: UUID, who: Me, svc: Svc, clock: Clock,
                minutes: Annotated[int, Query(ge=5, le=240)] = 90,
                language: Literal["ar", "en"] = "ar") -> dict[str, Any]:
    return _call(lambda: svc.class_pulse(who.user.id, class_id, source_ref,
                                         clock() - timedelta(minutes=minutes), language))
