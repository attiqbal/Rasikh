"""HTTP API of qualifying-exam preparation (Rasikh 2031, B10, D3).

Staff enrol pupils; pupils see their courses and use the exam engine's own endpoints with the
study profile id returned here. Anything a caller may not see answers 404 (invariant 7).
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.modules.exam_prep import service as ep
from app.modules.identity.service import IdentityService
from app.modules.schools import service as schools_service
from app.modules.schools.service import Schools

router = APIRouter(prefix="/api/v1/exam-prep", tags=["exam prep"],
                   dependencies=[Depends(check_origin)])
Db = Annotated[Session, Depends(get_db)]
Me = Annotated[Principal, Depends(current_principal)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]


def get_exam_prep(db: Db, identity: Annotated[IdentityService, Depends(get_identity)]
                  ) -> ep.ExamPrepService:
    return ep.ExamPrepService(db, Schools(db, identity), identity)


Svc = Annotated[ep.ExamPrepService, Depends(get_exam_prep)]


def _fail(exc: Exception) -> HTTPException:
    if isinstance(exc, ep.Refused):
        return HTTPException(422, str(exc))
    return HTTPException(404, "Not found")


NOT_FOUND = (ep.NotFound, schools_service.NotFound)


@router.get("/exams")
def exams() -> dict[str, Any]:
    return {"exams": ep.catalogue(), "guidance_ar": ep.GUIDANCE_AR,
            "guidance_en": ep.GUIDANCE_EN}


class EnrolIn(BaseModel):
    pupil_id: UUID
    exam_code: str = Field(min_length=1, max_length=16)


@router.post("/enrolments", status_code=201)
def enrol(body: EnrolIn, who: Me, svc: Svc, _key: IdemKey) -> dict[str, Any]:
    try:
        row = svc.enrol(svc.schools.actor(who.user), body.pupil_id, body.exam_code)
    except (*NOT_FOUND, ep.Refused) as exc:
        raise _fail(exc) from exc
    return {"id": str(row.id), "exam_code": row.exam_code,
            "enrolled_at": row.enrolled_at.isoformat()}


@router.post("/enrolments/{enrolment_id}/end")
def end(enrolment_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    try:
        row = svc.end(svc.schools.actor(who.user), enrolment_id)
    except NOT_FOUND as exc:
        raise _fail(exc) from exc
    return {"id": str(row.id), "ended_at": row.ended_at.isoformat() if row.ended_at else None}


@router.get("/me")
def mine(who: Me, svc: Svc) -> dict[str, Any]:
    try:
        return svc.mine(who.user)
    except NOT_FOUND as exc:
        raise _fail(exc) from exc


@router.get("/classes/{class_id}")
def class_view(class_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    try:
        rows = svc.class_enrolments(svc.schools.actor(who.user), class_id)
    except NOT_FOUND as exc:
        raise _fail(exc) from exc
    return {"pupils": rows, "guidance_en": ep.GUIDANCE_EN, "guidance_ar": ep.GUIDANCE_AR}
