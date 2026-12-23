"""HTTP API of reports (Rasikh WS5): period-end snapshots, class reports and evidence packs,
leader views, the self-review pack, support plans, the welfare view and parent reports.

Staff and parents are identity users with WS3 memberships and parent links; pupils are WS3 pupil
rows. Anything the caller may not see answers 404, so ids cannot be probed (invariant 7). The clock
is the server's (invariant 5). Creating calls take an Idempotency-Key, used as the client key
(invariant 6). Placeholder previews are never exported and never reach parents.
"""

from collections.abc import Callable
from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.learning_loop.api import Clock, SchoolsDep
from app.modules.reports import exports
from app.modules.reports import service as rep
from app.modules.reports.models import Exclusion, Snapshot, SupportPlan
from app.modules.reports.ports import SchoolsReportsDirectory, SqlStandards
from app.modules.standards.provenance import PlaceholderInEvidence
from app.modules.standards.service import SqlStandardsService
from app.modules.standards.subjects import LoopSubject

router = APIRouter(prefix="/api/v1/reports", tags=["reports"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]
Subject = Annotated[LoopSubject, Query()]
SchoolYear = Annotated[int, Query(ge=2020, le=2100)]


def get_reports(db: Db, schools: SchoolsDep) -> rep.ReportsService:
    return rep.ReportsService(db, SchoolsReportsDirectory(schools), schools.store,
                              SqlStandards(SqlStandardsService(db)))


Svc = Annotated[rep.ReportsService, Depends(get_reports)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (rep.NotFound, rep.Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except rep.Refused as exc:
        raise HTTPException(422, str(exc)) from exc
    except PlaceholderInEvidence as exc:
        raise HTTPException(
            422, "This report uses sample data, so it cannot be printed or exported.") from exc


def _snapshot(s: Snapshot) -> dict[str, Any]:
    return {"id": str(s.id), "subject": s.subject, "school_year": s.school_year,
            "period": {"seq": s.period_seq, "name_en": s.period_name_en,
                       "name_ar": s.period_name_ar, "starts_on": s.starts_on.isoformat(),
                       "ends_on": s.ends_on.isoformat()},
            "version": s.version, "evidence": s.evidence, "method_version": s.method_version,
            "locally_configured": list(s.locally_configured),
            "taken_at": s.created_at.isoformat()}


def _plan(p: SupportPlan) -> dict[str, Any]:
    return {"plan_id": str(p.id), "pupil_id": str(p.pupil_id), "class_id": str(p.class_id),
            "subject": p.subject, "level": p.level, "status": p.status,
            "standards": list(p.standard_ids), "actions": p.actions,
            "review_on": p.review_on.isoformat(),
            "parent_agreed_on": p.parent_agreed_on.isoformat() if p.parent_agreed_on else None}


def _exclusion(e: Exclusion) -> dict[str, Any]:
    return {"id": str(e.id), "sitting_id": str(e.sitting_id), "reason": e.reason,
            "withdrawn": e.withdrawn_at is not None}


# ---- snapshots -----------------------------------------------------------------------------

class SnapshotIn(BaseModel):
    subject: LoopSubject = "arabic"
    school_year: int = Field(ge=2020, le=2100)
    period_seq: int = Field(ge=1, le=6)
    preview: bool = False


@router.post("/orgs/{org_id}/snapshots", status_code=201)
def take_snapshot(org_id: UUID, body: SnapshotIn, who: Me, svc: Svc, key: IdemKey,
                  clock: Clock) -> dict[str, Any]:
    return _snapshot(_call(lambda: svc.take_snapshot(
        who.user.id, org_id, subject=body.subject, school_year=body.school_year,
        period_seq=body.period_seq, client_key=key, now=clock(), preview=body.preview)))


class PeriodIn(BaseModel):
    school_year: int = Field(ge=2020, le=2100)
    period_seq: int = Field(ge=1, le=6)
    preview: bool = False


@router.post("/orgs/{org_id}/period-snapshots", status_code=201)
def take_period(org_id: UUID, body: PeriodIn, who: Me, svc: Svc, key: IdemKey,
                clock: Clock) -> list[dict[str, Any]]:
    """Close a period in one step: a snapshot for every subject that had a check in it."""
    return [_snapshot(s) for s in _call(lambda: svc.take_period(
        who.user.id, org_id, school_year=body.school_year, period_seq=body.period_seq,
        client_key=key, now=clock(), preview=body.preview))]


@router.get("/orgs/{org_id}/snapshots")
def snapshots(org_id: UUID, who: Me, svc: Svc, subject: Subject = "arabic",
              school_year: Annotated[int | None, Query(ge=2020, le=2100)] = None,
              include_preview: bool = False) -> list[dict[str, Any]]:
    return [_snapshot(s) for s in _call(lambda: svc.snapshots(
        who.user.id, org_id, subject, school_year, include_preview=include_preview))]


class ExclusionIn(BaseModel):
    reason: Literal["absent_or_ill", "accommodation_not_given", "technical_problem",
                    "new_arrival", "other"]


@router.get("/orgs/{org_id}/periods/{period_seq}/sittings")
def period_sittings(org_id: UUID, period_seq: Annotated[int, Path(ge=1, le=6)],
                    school_year: SchoolYear, who: Me, svc: Svc, clock: Clock,
                    subject: Subject = "arabic") -> dict[str, Any]:
    return _call(lambda: svc.period_sittings(who.user.id, org_id, subject, school_year,
                                             period_seq, clock()))


@router.put("/sittings/{sitting_id}/exclusion")
def exclude(sitting_id: UUID, body: ExclusionIn, who: Me, svc: Svc,
            clock: Clock) -> dict[str, Any]:
    return _exclusion(_call(lambda: svc.exclude(who.user.id, sitting_id, body.reason, clock())))


@router.delete("/exclusions/{exclusion_id}")
def withdraw_exclusion(exclusion_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _exclusion(_call(lambda: svc.withdraw_exclusion(who.user.id, exclusion_id, clock())))


# ---- teachers: class report and evidence pack ---------------------------------------------

@router.get("/classes/{class_id}/snapshots/{snapshot_id}")
def class_report(class_id: UUID, snapshot_id: UUID, who: Me, svc: Svc,
                 clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.class_report(who.user.id, class_id, snapshot_id, clock()))


@router.get("/classes/{class_id}/snapshots/{snapshot_id}/pack")
def evidence_pack(class_id: UUID, snapshot_id: UUID, who: Me, svc: Svc, clock: Clock,
                  format: Literal["json", "csv", "html"] = "json") -> Any:
    pack = _call(lambda: svc.evidence_pack(who.user.id, class_id, snapshot_id, clock()))
    if format == "json":
        return pack
    if format == "html":
        return Response(exports.pack_html(pack), media_type="text/html; charset=utf-8")
    rows = _call(lambda: svc.evidence_pack_rows(who.user.id, class_id, snapshot_id, clock()))
    return Response(exports.pack_csv(rows, pack), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="evidence-pack.csv"'})


# ---- leaders --------------------------------------------------------------------------------

@router.get("/orgs/{org_id}/summary")
def leader_summary(org_id: UUID, school_year: SchoolYear, who: Me, svc: Svc,
                   subject: Subject = "arabic", include_preview: bool = False) -> dict[str, Any]:
    return _call(lambda: svc.leader_summary(who.user.id, org_id, subject, school_year,
                                            include_preview=include_preview))


@router.get("/orgs/{org_id}/readiness")
def readiness(org_id: UUID, school_year: SchoolYear, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.readiness_view(who.user.id, org_id, school_year))


@router.get("/orgs/{org_id}/snapshots/{snapshot_id}/teachers")
def teacher_results(org_id: UUID, snapshot_id: UUID, who: Me, svc: Svc,
                    clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.teacher_results(who.user.id, org_id, snapshot_id, clock()))


@router.get("/orgs/{org_id}/self-review")
def self_review(org_id: UUID, school_year: SchoolYear, who: Me, svc: Svc,
                subject: Subject = "arabic") -> dict[str, Any]:
    return _call(lambda: svc.self_review_pack(who.user.id, org_id, school_year, subject))


class SelfReviewIn(BaseModel):
    school_year: int = Field(ge=2020, le=2100)
    judgement: str = Field(max_length=4000)
    actions: str = Field(max_length=4000)
    revision: int = Field(ge=0, le=100_000)


@router.put("/orgs/{org_id}/self-review/{criterion}")
def save_self_review(org_id: UUID, criterion: str, body: SelfReviewIn, who: Me, svc: Svc,
                     clock: Clock) -> dict[str, Any]:
    note = _call(lambda: svc.save_self_review(
        who.user.id, org_id, body.school_year, criterion, judgement=body.judgement,
        actions=body.actions, revision=body.revision, now=clock()))
    return {"criterion": note.criterion, "revision": note.revision,
            "judgement": note.judgement, "actions": note.actions}


@router.get("/orgs/{org_id}/welfare")
def welfare(org_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.welfare_view(who.user.id, org_id, clock()))


# ---- support plans --------------------------------------------------------------------------

class PlanIn(BaseModel):
    pupil_id: UUID
    subject: LoopSubject = "arabic"
    level: int = Field(ge=1, le=3)
    standard_ids: list[UUID] = Field(default_factory=list, max_length=20)
    actions: str = Field(min_length=1, max_length=500)
    review_on: date


@router.get("/classes/{class_id}/plans")
def class_plans(class_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.plans_for_class(who.user.id, class_id))


@router.post("/classes/{class_id}/plans", status_code=201)
def open_plan(class_id: UUID, body: PlanIn, who: Me, svc: Svc, key: IdemKey,
              clock: Clock) -> dict[str, Any]:
    return _plan(_call(lambda: svc.open_plan(
        who.user.id, class_id, body.pupil_id, subject=body.subject, level=body.level,
        standard_ids=body.standard_ids, actions=body.actions, review_on=body.review_on,
        client_key=key, now=clock())))


class LevelIn(BaseModel):
    level: int = Field(ge=1, le=3)


@router.put("/plans/{plan_id}/level")
def change_level(plan_id: UUID, body: LevelIn, who: Me, svc: Svc,
                 clock: Clock) -> dict[str, Any]:
    return _plan(_call(lambda: svc.change_level(who.user.id, plan_id, body.level, clock())))


class ReviewIn(BaseModel):
    actions: str = Field(min_length=1, max_length=500)
    review_on: date


@router.put("/plans/{plan_id}/review")
def review_plan(plan_id: UUID, body: ReviewIn, who: Me, svc: Svc,
                clock: Clock) -> dict[str, Any]:
    return _plan(_call(lambda: svc.review_plan(who.user.id, plan_id, actions=body.actions,
                                               review_on=body.review_on, now=clock())))


class AgreementIn(BaseModel):
    agreed_on: date


@router.put("/plans/{plan_id}/parent-agreement")
def parent_agreement(plan_id: UUID, body: AgreementIn, who: Me, svc: Svc,
                     clock: Clock) -> dict[str, Any]:
    return _plan(_call(lambda: svc.record_parent_agreement(who.user.id, plan_id,
                                                           body.agreed_on, clock())))


class CloseIn(BaseModel):
    reason: Literal["met", "moved_school", "escalated", "other"]


@router.put("/plans/{plan_id}/closed")
def close_plan(plan_id: UUID, body: CloseIn, who: Me, svc: Svc,
               clock: Clock) -> dict[str, Any]:
    return _plan(_call(lambda: svc.close_plan(who.user.id, plan_id, body.reason, clock())))


@router.get("/plans/{plan_id}/history")
def plan_history(plan_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.plan_history(who.user.id, plan_id))


# ---- parents --------------------------------------------------------------------------------

@router.get("/children/{pupil_id}")
def parent_reports(pupil_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.parent_reports(who.user.id, pupil_id))


@router.get("/children/{pupil_id}/snapshots/{snapshot_id}")
def parent_report(pupil_id: UUID, snapshot_id: UUID, who: Me, svc: Svc,
                  format: Literal["json", "html"] = "json") -> Any:
    report = _call(lambda: svc.parent_report(who.user.id, pupil_id, snapshot_id))
    if format == "html":
        return Response(exports.parent_html(report), media_type="text/html; charset=utf-8")
    return report

