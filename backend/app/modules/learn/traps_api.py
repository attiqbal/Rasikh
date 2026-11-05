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
from app.modules.assessment.practice import PracticeService
from app.modules.assessment.service import has_active_mock
from app.modules.curriculum import videos
from app.modules.identity.service import IdentityService, NotFound
from app.modules.learn import spot_trap as st
from app.modules.learn import trap_profile, traps
from app.modules.question_bank import service as qb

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
    short = videos.trap_short(trap.code)
    return {**traps.page(trap), "video": videos.public(short, settings) if short else None}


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


def get_practice(db: Db, identity: Identity, settings: Cfg) -> PracticeService:
    return PracticeService(db, identity, settings, random.Random())  # noqa: S311


@router.get("/practice-sets/{set_id}/items/{position}/safety-card")
def safety_card(set_id: UUID, position: int, who: Me, settings: Cfg,
                practice: Annotated[PracticeService, Depends(get_practice)]) -> dict[str, Any]:
    """After a missed practice question: the trap the chosen option set, else the routine.

    Practice only, and none while a mock is open (no help of any kind during a mock). Before
    the answer is in, or after a correct answer, there is no card, so nothing about the options
    is revealed early.
    """
    try:
        found = practice.answered_item(who.user, set_id, position)
        pset = practice.owned_set(who.user, set_id)
    except NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    if found is None or found[2] or has_active_mock(practice.db, pset.student_profile_id):
        return {"kind": None, "card": None}
    qv, answer, _ = found
    code = qb.trap_codes(qv).get(answer)
    trap = traps.find(settings, code) if code else None
    if trap is not None and trap.kind == "trap":
        return {"kind": "trap", "card": traps.card(trap)}
    routine = traps.routine_for(settings, qb.section_of(practice.db, qv))
    return {"kind": "routine" if routine else None,
            "card": traps.card(routine) if routine else None}
