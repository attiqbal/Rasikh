"""HTTP API of the gradebook (B3). Staff see their classes; pupils their own released marks and
knowledge map; parents their own child's, behind settings. 404 for anything not visible."""

from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import check_origin
from app.modules.assignments.api import B3, B3Dep, Me, call, pupil_of
from app.modules.gradebook.models import REASON_MAX
from app.modules.gradebook.service import AssignmentInfo, entry_json, group_json
from app.modules.learning_loop.api import Clock, IdemKey, SchoolsDep

router = APIRouter(prefix="/api/v1/gradebook", tags=["gradebook"],
                   dependencies=[Depends(check_origin)])


def _info(b3: B3, class_id: UUID, assignment_id: UUID) -> AssignmentInfo:
    for a in b3.assignments.for_class(class_id):
        if a.id == assignment_id and a.status != "draft":
            return a
    raise HTTPException(404, "Not found")


@router.get("/classes/{class_id}")
def grid(class_id: UUID, who: Me, b3: B3Dep) -> dict[str, Any]:
    return call(lambda: b3.gradebook.grid(who.user.id, class_id, b3.assignments))


class StatusIn(BaseModel):
    status: Literal["missing", "excused"]
    reason: str | None = Field(default=None, max_length=REASON_MAX)


@router.put("/classes/{class_id}/assignments/{assignment_id}/pupils/{pupil_id}/status")
def set_status(class_id: UUID, assignment_id: UUID, pupil_id: UUID, body: StatusIn, who: Me,
               b3: B3Dep, clock: Clock) -> dict[str, Any]:
    a = call(lambda: _info(b3, class_id, assignment_id))
    return entry_json(call(lambda: b3.gradebook.set_status(
        who.user.id, a, pupil_id, body.status, reason=body.reason, now=clock())))


class PointsIn(BaseModel):
    points: int = Field(ge=0, le=1000)
    reason: str = Field(min_length=1, max_length=REASON_MAX)


@router.put("/classes/{class_id}/assignments/{assignment_id}/pupils/{pupil_id}/points")
def change_points(class_id: UUID, assignment_id: UUID, pupil_id: UUID, body: PointsIn, who: Me,
                  b3: B3Dep, clock: Clock) -> dict[str, Any]:
    a = call(lambda: _info(b3, class_id, assignment_id))
    return entry_json(call(lambda: b3.gradebook.change_points(
        who.user.id, a, pupil_id, body.points, reason=body.reason, now=clock())))


@router.get("/classes/{class_id}/entries/{entry_id}/history")
def history(class_id: UUID, entry_id: UUID, who: Me, b3: B3Dep) -> list[dict[str, Any]]:
    return call(lambda: b3.gradebook.history(who.user.id, class_id, entry_id))


@router.get("/classes/{class_id}/groups/suggested")
def suggest_groups(class_id: UUID, who: Me, b3: B3Dep) -> dict[str, Any]:
    return call(lambda: b3.gradebook.suggest_groups(who.user.id, class_id, b3.assignments))


@router.get("/classes/{class_id}/groups")
def groups(class_id: UUID, who: Me, b3: B3Dep) -> list[dict[str, Any]]:
    return [group_json(g) for g in call(lambda: b3.gradebook.groups(who.user.id, class_id))]


class GroupIn(BaseModel):
    kind: Literal["catch_up", "enrichment"]
    standard_id: UUID
    pupil_ids: list[UUID] = Field(min_length=1, max_length=60)


@router.post("/classes/{class_id}/groups", status_code=201)
def create_group(class_id: UUID, body: GroupIn, who: Me, b3: B3Dep,
                 key: IdemKey) -> dict[str, Any]:
    return group_json(call(lambda: b3.gradebook.create_group(
        who.user.id, class_id, kind=body.kind, standard_id=body.standard_id,
        pupil_ids=body.pupil_ids, client_key=key)))


@router.post("/classes/{class_id}/groups/{group_id}/done")
def close_group(class_id: UUID, group_id: UUID, who: Me, b3: B3Dep,
                clock: Clock) -> dict[str, Any]:
    return group_json(call(lambda: b3.gradebook.close_group(who.user.id, class_id, group_id,
                                                            clock())))


@router.get("/classes/{class_id}/competencies")
def competencies(class_id: UUID, who: Me, b3: B3Dep) -> dict[str, Any]:
    return call(lambda: b3.gradebook.competency_progress(who.user.id, class_id, b3.assignments))


@router.get("/classes/{class_id}/me")
def my_marks(class_id: UUID, who: Me, b3: B3Dep, schools: SchoolsDep) -> list[dict[str, Any]]:
    pupil = pupil_of(who, schools)
    return call(lambda: b3.gradebook.my_marks(pupil, class_id, b3.assignments))


@router.get("/classes/{class_id}/me/map")
def my_map(class_id: UUID, who: Me, b3: B3Dep, schools: SchoolsDep) -> dict[str, Any]:
    pupil = pupil_of(who, schools)
    return call(lambda: b3.gradebook.my_map(pupil, class_id, b3.assignments))


@router.get("/classes/{class_id}/pupils/{pupil_id}")
def child_marks(class_id: UUID, pupil_id: UUID, who: Me, b3: B3Dep) -> list[dict[str, Any]]:
    return call(lambda: b3.gradebook.child_marks(who.user.id, class_id, pupil_id,
                                                 b3.assignments))


@router.get("/classes/{class_id}/pupils/{pupil_id}/map")
def child_map(class_id: UUID, pupil_id: UUID, who: Me, b3: B3Dep) -> dict[str, Any]:
    return call(lambda: b3.gradebook.child_map(who.user.id, class_id, pupil_id, b3.assignments))



