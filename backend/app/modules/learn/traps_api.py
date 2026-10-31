"""HTTP API of the trap section: the library, Spot the trap rounds and "traps that catch me"."""

import random
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.config import Settings, get_settings
from app.core import idempotency
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn import spot_trap as st
from app.modules.learn import trap_profile, traps

router = APIRouter(prefix="/api/v1", tags=["traps"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
Cfg = Annotated[Settings, Depends(get_settings)]
Db = Annotated[Session, Depends(get_db)]
Identity = Annotated[IdentityService, Depends(get_identity)]


def get_spot(db: Db, identity: Identity, settings: Cfg) -> st.SpotTrapService:
    return st.SpotTrapService(db, identity, settings, random.Random())  # noqa: S311


Spot = Annotated[st.SpotTrapService, Depends(get_spot)]


@router.get("/traps")
def list_traps(who: Me, settings: Cfg) -> dict[str, Any]:
    return {"traps": [traps.summary(t) for t in traps.visible(settings)]}


@router.get("/traps/{code}")
def get_trap(code: str, who: Me, settings: Cfg) -> dict[str, Any]:
    trap = traps.find(settings, code)
    if trap is None:
        raise HTTPException(404, "Not found")
    return traps.page(trap)


@router.get("/students/{student_id}/traps")
def my_traps(student_id: UUID, who: Me, db: Db, identity: Identity, settings: Cfg,
             spot: Spot) -> dict[str, Any]:
    try:
        profile = identity.owned_profile(who.user, student_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    return trap_profile.profile(trap_profile.counts(db, profile.id), spot.stats(profile.id),
                                traps.visible(settings))


def _errors(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFound):
        return HTTPException(404, "Not found")
    if isinstance(exc, st.ConsentRequired):
        return HTTPException(403, "A guardian must confirm consent before practice.")
    if isinstance(exc, st.MockOpen):
        return HTTPException(409, "Finish your mock exam first.")
    if isinstance(exc, st.NoRounds):
        return HTTPException(404, "Spot the trap is not available yet.")
    if isinstance(exc, st.AlreadyDone):
        return HTTPException(409, "This step already has a final answer.")
    if isinstance(exc, st.BadInput):
        return HTTPException(422, str(exc))
    raise exc


@router.post("/students/{student_id}/spot-trap", status_code=status.HTTP_201_CREATED)
def start_round(
    student_id: UUID, response: Response, who: Me, spot: Spot, db: Db,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> dict[str, Any]:
    def action() -> tuple[int, dict[str, Any]]:
        return 201, spot.view(spot.start(who.user, student_id))

    try:
        code, payload = idempotency.run_once(db, who.user.id, idempotency_key, "POST",
                                             f"/students/{student_id}/spot-trap", {}, action)
    except idempotency.IdempotencyConflict as exc:
        raise HTTPException(409, "This Idempotency-Key was used for a different request.") from exc
    except (NotFound, st.ConsentRequired, st.MockOpen, st.NoRounds) as exc:
        raise _errors(exc) from exc
    response.status_code = code
    return payload


@router.get("/spot-trap/{round_id}")
def get_round(round_id: UUID, who: Me, spot: Spot) -> dict[str, Any]:
    try:
        return spot.view(spot.owned(who.user, round_id))
    except NotFound as exc:
        raise _errors(exc) from exc


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=2)


class TrapsIn(BaseModel):
    traps: dict[str, str] = Field(max_length=4)


@router.put("/spot-trap/{round_id}/answer")
def answer_round(round_id: UUID, body: AnswerIn, who: Me, spot: Spot) -> dict[str, Any]:
    try:
        return spot.view(spot.answer(who.user, round_id, body.answer))
    except (NotFound, st.AlreadyDone, st.BadInput) as exc:
        raise _errors(exc) from exc


@router.put("/spot-trap/{round_id}/traps")
def name_traps(round_id: UUID, body: TrapsIn, who: Me, spot: Spot) -> dict[str, Any]:
    try:
        return spot.view(spot.name_traps(who.user, round_id, body.traps))
    except (NotFound, st.AlreadyDone, st.BadInput) as exc:
        raise _errors(exc) from exc
