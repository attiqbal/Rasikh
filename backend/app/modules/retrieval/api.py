"""HTTP API of weekly retrieval (B3). Staff of the class only; pupils take published quizzes
through the learning loop's practice screens."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import check_origin
from app.modules.assignments.api import B3Dep, Me, call
from app.modules.learning_loop.api import Clock
from app.modules.retrieval.service import set_json

router = APIRouter(prefix="/api/v1/retrieval", tags=["retrieval"],
                   dependencies=[Depends(check_origin)])


@router.get("/classes/{class_id}/week")
def week(class_id: UUID, who: Me, b3: B3Dep, clock: Clock) -> dict[str, Any]:
    return call(lambda: b3.retrieval.week(who.user.id, class_id, clock()))


@router.post("/sets/{set_id}/publish")
def publish(set_id: UUID, who: Me, b3: B3Dep, clock: Clock) -> dict[str, Any]:
    return set_json(call(lambda: b3.retrieval.publish(who.user.id, set_id, clock())))


@router.post("/sets/{set_id}/skip")
def skip(set_id: UUID, who: Me, b3: B3Dep, clock: Clock) -> dict[str, Any]:
    return set_json(call(lambda: b3.retrieval.skip(who.user.id, set_id, clock())))
