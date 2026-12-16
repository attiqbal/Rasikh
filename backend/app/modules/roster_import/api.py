"""HTTP API of roster_import (B4). School admins only; anything else answers 404.

    POST /api/v1/schools/orgs/{org}/roster-imports?school=<sourcedId>&year=2026-2027
         body: the OneRoster CSV zip (Content-Type: application/zip)
         -> the preview: counts, problems (file, row, code), and the run id
            (or, for a file with several schools and no ?school=, the list to choose from)
    GET  /api/v1/schools/orgs/{org}/roster-imports/{run}
    POST /api/v1/schools/orgs/{org}/roster-imports/{run}/apply
         -> what was created, with new pupils' sign-in slips (shown only in this answer)
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool

from app.api.deps import (
    Principal,
    check_origin,
    client_key,
    current_principal,
    get_identity,
    get_limiter,
    limit,
)
from app.config import Settings, get_settings
from app.core.ratelimit import RateLimiter
from app.modules.identity.service import IdentityService
from app.modules.roster_import import oneroster
from app.modules.roster_import.models import ImportRun
from app.modules.roster_import.service import Invalid, NotFound, RosterImport

router = APIRouter(prefix="/api/v1/schools/orgs/{org_id}/roster-imports",
                   tags=["roster-import"], dependencies=[Depends(check_origin)])
Me = Annotated[Principal, Depends(current_principal)]


def get_roster_import(identity: Annotated[IdentityService, Depends(get_identity)],
                      settings: Annotated[Settings, Depends(get_settings)]) -> RosterImport:
    return RosterImport(identity.db, identity, settings)


Svc = Annotated[RosterImport, Depends(get_roster_import)]


def _run(r: ImportRun) -> dict[str, Any]:
    return {"id": str(r.id), "status": r.status, "school_sourced_id": r.school_sourced_id,
            "academic_year": r.default_year, "counts": r.counts, "issues": r.issues,
            "result": r.result, "created_at": r.created_at.isoformat(),
            "applied_at": r.applied_at.isoformat() if r.applied_at else None}


def _errors(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFound):
        return HTTPException(404, "Not found")
    if isinstance(exc, Invalid):
        return HTTPException(422, str(exc))
    raise exc


@router.post("")
async def preview(org_id: UUID, request: Request, who: Me, svc: Svc,
                  limiter: Annotated[RateLimiter, Depends(get_limiter)],
                  year: Annotated[str, Query(pattern=r"^\d{4}-\d{4}$")],
                  school: Annotated[str | None, Query(max_length=255)] = None
                  ) -> dict[str, Any]:
    """`year` is used for classes whose term the file does not date."""
    limit(request, limiter, "roster-import", client_key(request), 20, 3600)
    if int(request.headers.get("content-length") or 0) > oneroster.MAX_ZIP_BYTES:
        raise HTTPException(413, "The file is larger than 10 MB.")
    data = await request.body()
    try:
        p = await run_in_threadpool(svc.preview, who.user, org_id, data, school, year)
    except (NotFound, Invalid) as exc:
        raise _errors(exc) from exc
    schools = [{"sourced_id": s.sourced_id, "name": s.name} for s in p.schools]
    if p.run is None:
        return {"choose_school": schools}
    return _run(p.run) | {"schools_in_file": schools}


@router.get("/{run_id}")
def get_run(org_id: UUID, run_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    try:
        return _run(svc.run(who.user, org_id, run_id))
    except (NotFound, Invalid) as exc:
        raise _errors(exc) from exc


@router.post("/{run_id}/apply")
def apply(org_id: UUID, run_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    """Idempotent by the run: a second apply is refused with 409 and changes nothing."""
    try:
        return svc.apply(who.user, org_id, run_id)
    except NotFound as exc:
        raise _errors(exc) from exc
    except Invalid as exc:
        raise HTTPException(409, str(exc)) from exc
