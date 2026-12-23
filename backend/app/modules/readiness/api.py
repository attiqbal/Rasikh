"""HTTP API of Grade 12 readiness and STEM pathways (WS6). Guidance from supervised checks only:
which standards are secure and what to do next, never a predicted certificate result.

The catalogue is public. Everything else is a pupil's own view, their teacher's, or (only when
the education authority allows it) their parent's; anything not visible answers 404.
"""

from collections.abc import Callable, Iterable
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.learning_loop.api import Clock, SchoolsDep, get_loop
from app.modules.learning_loop.service import (
    Forbidden,
    LearningLoopService,
    NotFound,
    Refused,
)
from app.modules.readiness.pathways import STREAM_OF_TRACK, TRACK_OF_STREAM, catalogue
from app.modules.readiness.ports import SchoolsReadinessDirectory, SqlStandardsScope
from app.modules.readiness.service import ReadinessService
from app.modules.schools.service import Schools
from app.modules.standards.service import SqlStandardsService

router = APIRouter(prefix="/api/v1/readiness", tags=["readiness"],
                   dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]


def get_readiness(db: Db, schools: SchoolsDep,
                  lp: Annotated[LearningLoopService, Depends(get_loop)]) -> ReadinessService:
    return ReadinessService(db, SchoolsReadinessDirectory(schools), schools.store, lp,
                            SqlStandardsScope(SqlStandardsService(db)))


Svc = Annotated[ReadinessService, Depends(get_readiness)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (NotFound, Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except Refused as exc:
        raise HTTPException(422, str(exc)) from exc


def _pupil(who: Principal, schools: SchoolsDep) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


def _labels(db: Session, subjects: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return SqlStandardsService(db).labels(
        {UUID(step["standard_id"]) for s in subjects for step in s["next_steps"]})


@router.get("/pathways")
def pathways() -> dict[str, Any]:
    return catalogue().view(audience="public")


# ---- the pupil, and a parent where the authority allows it -------------------------------------

@router.get("/classes/{class_id}/mine")
def mine(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep, clock: Clock,
         db: Db) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    view = _call(lambda: svc.pupil_view(pupil, class_id, clock()))
    return view | {"labels": _labels(db, view["subjects"])}


@router.get("/classes/{class_id}/mine/stem")
def my_stem(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
            clock: Clock) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.stem_view(pupil, class_id, clock()))


class InterestsIn(BaseModel):
    pathway_ids: list[Annotated[str, Field(max_length=40)]] = Field(max_length=20)


@router.put("/classes/{class_id}/mine/interests")
def my_interests(class_id: UUID, body: InterestsIn, who: Me, svc: Svc, schools: SchoolsDep,
                 clock: Clock) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return {"pathway_ids": _call(lambda: svc.set_interests(pupil, class_id, body.pathway_ids,
                                                           clock()))}


@router.get("/children/{pupil_id}/classes/{class_id}")
def child(pupil_id: UUID, class_id: UUID, who: Me, svc: Svc, clock: Clock,
          db: Db) -> dict[str, Any]:
    view = _call(lambda: svc.parent_view(who.user.id, pupil_id, class_id, clock()))
    return view | {"labels": _labels(db, view["subjects"])}


# ---- teachers ----------------------------------------------------------------------------------

def _name(rows: list[dict[str, Any]], organisation_id: UUID, schools: Schools) -> None:
    """Add names and put the rows in name order: never sorted by how anyone is doing."""
    names = schools.pupil_names(organisation_id, [UUID(p["pupil_id"]) for p in rows])
    for p in rows:
        p["name"] = names.get(UUID(p["pupil_id"]), "")
    rows.sort(key=lambda p: (p["name"], p["pupil_id"]))


@router.get("/classes/{class_id}/tracks")
def class_tracks(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep
                 ) -> list[dict[str, Any]]:
    rows = _call(lambda: svc.tracks(who.user.id, class_id))
    c = svc.directory.school_class(class_id)
    if c is None:
        raise HTTPException(404, "Not found")
    _name(rows, c.organisation_id, schools)
    return rows


@router.get("/classes/{class_id}")
def class_view(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep, clock: Clock,
               db: Db) -> dict[str, Any]:
    view = _call(lambda: svc.class_view(who.user.id, class_id, clock()))
    c = svc.directory.school_class(class_id)
    if c is None:
        raise HTTPException(404, "Not found")
    _name(view["pupils"], c.organisation_id, schools)
    labels = SqlStandardsService(db).labels(
        {UUID(f["standard_id"]) for f in view["class_focus"]})
    return view | {"labels": labels | _labels(
        db, (s for p in view["pupils"] for s in p["subjects"]))}


class TrackIn(BaseModel):
    track: Literal["scientific", "humanities", "technological"]
    reason: str = Field(min_length=5, max_length=300)


@router.put("/classes/{class_id}/pupils/{pupil_id}/track")
def record_track(class_id: UUID, pupil_id: UUID, body: TrackIn, who: Me, svc: Svc,
                 clock: Clock) -> dict[str, str]:
    stream = _call(lambda: svc.record_stream(
        who.user.id, class_id, pupil_id, STREAM_OF_TRACK[body.track], body.reason, clock()))
    return {"track": TRACK_OF_STREAM[stream]}
