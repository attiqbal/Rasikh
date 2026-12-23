"""HTTP API of the wellbeing check-in: a pupil answers, a parent chooses, and the pupil's class
teachers and the welfare team read. Anything else answers 404 (invariant 7)."""

from collections.abc import Callable
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.learning_loop.api import Clock, IdemKey, SchoolsDep
from app.modules.wellbeing.ports import SchoolsWellbeingDirectory
from app.modules.wellbeing.service import NotFound, Refused, WellbeingService

router = APIRouter(prefix="/api/v1/wellbeing", tags=["wellbeing check-in"],
                   dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
Answer = Annotated[int | None, Field(ge=1, le=3)]


def get_wellbeing(db: Annotated[Session, Depends(get_db)], schools: SchoolsDep
                  ) -> WellbeingService:
    return WellbeingService(db, SchoolsWellbeingDirectory(schools), schools.store)


Svc = Annotated[WellbeingService, Depends(get_wellbeing)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except Refused as exc:
        raise HTTPException(409 if exc.code == "already" else 422,
                            {"error": exc.code, "message": str(exc)}) from exc


@router.get("/mine")
def mine(who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.mine(who.user.id, clock()))


class AnswersIn(BaseModel):
    belonging: Answer = None
    worry: Answer = None
    sleep: Answer = None
    wants_talk: bool = False


@router.post("/mine", status_code=201)
def answer(body: AnswersIn, who: Me, svc: Svc, clock: Clock, key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.answer(who.user.id, body.model_dump(exclude={"wants_talk"}),
                                    body.wants_talk, clock(), key))


@router.get("/children/{pupil_id}/choice")
def choice(pupil_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.choice(who.user.id, pupil_id))


class ChoiceIn(BaseModel):
    granted: bool


@router.put("/children/{pupil_id}/choice")
def choose(pupil_id: UUID, body: ChoiceIn, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.choose(who.user.id, pupil_id, body.granted, clock()))


@router.get("/reader")
def reader(who: Me, svc: Svc, class_id: UUID | None = None,
           org_id: UUID | None = None) -> dict[str, bool]:
    """Whether to show this person the link. Opens no answers, so it is not a logged view."""
    return {"can_read": bool((class_id and svc.reads_class(who.user.id, class_id))
                             or (org_id and svc.reads_school(who.user.id, org_id)))}


@router.get("/classes/{class_id}")
def class_view(class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.class_view(who.user.id, class_id))


@router.get("/schools/{org_id}")
def school_view(org_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.school_view(who.user.id, org_id))


@router.put("/checkins/{checkin_id}/followed-up", status_code=204)
def followed_up(checkin_id: UUID, who: Me, svc: Svc, clock: Clock) -> None:
    _call(lambda: svc.followed_up(who.user.id, checkin_id, clock()))
