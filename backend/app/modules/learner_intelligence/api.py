"""HTTP API of the learner profile (Rasikh WS9): the teacher's class view (growth, focus with
reasons, study-band heatmap, suggestions), the pupil's own profile and a parent's view of their
own child.

Everything here is a study aid, never reported evidence (the views say so). Pupils are WS3 pupil
rows; the signed-in pupil is mapped to their row on every request. Anything the caller may not see
answers 404 (invariant 7); the profile service raises the learning loop's errors. The clock is
the server's (invariant 5). Decisions are idempotent:
deciding the same way twice changes nothing (invariant 6).
"""

from collections.abc import Callable
from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.evidence_pack.ports import (
    SchoolsEvidenceDirectory,
    SchoolsPupilConsent,
    SqlStandardsLookup,
)
from app.modules.evidence_pack.service import EvidenceService
from app.modules.learner_intelligence import service as prof
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory, SqlStandardsInfo
from app.modules.learning_loop import service as loop
from app.modules.learning_loop.api import Clock, SchoolsDep, get_loop
from app.modules.schools.service import Schools
from app.modules.standards.service import SqlStandardsService
from app.modules.standards.subjects import LoopSubject

router = APIRouter(prefix="/api/v1/profile", tags=["learner profile"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
LoopDep = Annotated[loop.LearningLoopService, Depends(get_loop)]


def get_profile(db: Db, schools: SchoolsDep, lp: LoopDep) -> prof.LearnerProfileService:
    # B7: supervised and oral evidence (and other streams' reported evidence) in the profile.
    teacher_evidence = EvidenceService(
        db, SchoolsEvidenceDirectory(schools), schools.store, SchoolsPupilConsent(db),
        SqlStandardsLookup(SqlStandardsService(db)))
    return prof.LearnerProfileService(db, SchoolsProfileDirectory(schools), schools.store, lp,
                                      SqlStandardsInfo(SqlStandardsService(db)),
                                      teacher_evidence=teacher_evidence)


Svc = Annotated[prof.LearnerProfileService, Depends(get_profile)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (loop.NotFound, loop.Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except loop.Refused as exc:
        raise HTTPException(422, str(exc)) from exc


def _standard_ids(view: dict[str, Any]) -> set[str]:
    out = {s["standard_id"] for s in view.get("standards", [])}
    out |= {f["standard_id"] for f in view.get("focus", [])}
    for p in view.get("pupils", []):
        out |= {f["standard_id"] for f in p["focus"]}
    out |= set(view.get("heatmap", {}))
    out |= {s["standard_id"] for s in view.get("suggestions", [])}
    return out


def _with_labels(db: Session, view: dict[str, Any]) -> dict[str, Any]:
    return view | {"labels": SqlStandardsService(db).labels(UUID(i) for i in _standard_ids(view))}


def _pupil(who: Principal, schools: Schools) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


# ---- teachers --------------------------------------------------------------------------------

@router.get("/classes/{class_id}")
def class_view(class_id: UUID, who: Me, svc: Svc, db: Db, schools: SchoolsDep,
               clock: Clock, subject: LoopSubject = "arabic") -> dict[str, Any]:
    view = _call(lambda: svc.class_view(who.user.id, class_id, clock(), subject))
    org = schools.scope_chain(class_id).school
    names = schools.pupil_names(org, (UUID(p["pupil_id"]) for p in view["pupils"])) \
        if org else {}
    for p in view["pupils"]:
        p["name"] = names.get(UUID(p["pupil_id"]), "")
    return _with_labels(db, view)


@router.post("/classes/{class_id}/refresh")
def refresh(class_id: UUID, who: Me, svc: Svc, clock: Clock,
            subject: LoopSubject = "arabic") -> dict[str, Any]:
    """Recompute this week's study bands, focus suggestions and class suggestions. Running it
    again in the same week changes nothing (the draws are keyed by week)."""
    _call(lambda: svc.refresh_class(who.user.id, class_id, clock(), subject))
    return {"ok": True}


class FocusDecisionIn(BaseModel):
    week: date
    approve: bool
    subject: LoopSubject = "arabic"


@router.put("/classes/{class_id}/pupils/{pupil_id}/focus-decision")
def decide_focus(class_id: UUID, pupil_id: UUID, body: FocusDecisionIn, who: Me, svc: Svc,
                 clock: Clock) -> dict[str, Any]:
    d = _call(lambda: svc.decide_focus(who.user.id, class_id, pupil_id, body.week,
                                       body.approve, clock(), body.subject))
    return {"pupil_id": str(d.pupil_id), "week_start": d.week_start.isoformat(),
            "status": d.status}


class SuggestionIn(BaseModel):
    status: Literal["approved", "edited", "dismissed"]
    pupils: list[UUID] | None = Field(default=None, max_length=60)


@router.put("/suggestions/{suggestion_id}")
def decide_suggestion(suggestion_id: UUID, body: SuggestionIn, who: Me, svc: Svc,
                      clock: Clock) -> dict[str, Any]:
    s = _call(lambda: svc.decide_suggestion(who.user.id, suggestion_id, body.status, clock(),
                                            body.pupils))
    return {"id": str(s.id), "status": s.status, "pupils": s.pupils}


# ---- pupils and parents ---------------------------------------------------------------------

@router.get("/classes/{class_id}/mine")
def my_profile(class_id: UUID, who: Me, svc: Svc, db: Db, schools: SchoolsDep,
               clock: Clock, subject: LoopSubject = "arabic") -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _with_labels(db, _call(lambda: svc.pupil_view(pupil, class_id, clock(), subject)))


@router.get("/children/{pupil_id}/classes/{class_id}")
def child_profile(pupil_id: UUID, class_id: UUID, who: Me, svc: Svc, db: Db,
                  clock: Clock, subject: LoopSubject = "arabic") -> dict[str, Any]:
    return _with_labels(db, _call(lambda: svc.parent_view(who.user.id, pupil_id, class_id,
                                                          clock(), subject)))
