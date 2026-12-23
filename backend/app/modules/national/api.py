"""HTTP API of the national view (WS10).

- `/api/v1/national/demo/...`: the synthetic demo, open without signing in. It serves synthetic
  releases only (fictional schools, generated results), so it can be shown to the ministry
  before any real data exists.
- `/api/v1/national/...`: real releases for authority admins (nation or region) and the school
  benchmark for school leaders. Memberships, schools and settings come from the schools module.
"""

from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.national import gaps
from app.modules.national.ports import (
    NationalDirectory,
    SchoolsNationalDirectory,
    SettingsRecords,
)
from app.modules.national.service import Forbidden, NationalService, NotFound, Refused
from app.modules.schools.api import get_schools
from app.modules.schools.service import Schools

router = APIRouter(prefix="/api/v1/national", tags=["national"],
                   dependencies=[Depends(check_origin)])


SchoolsDep = Annotated[Schools, Depends(get_schools)]


def get_national_directory(schools: SchoolsDep) -> NationalDirectory:
    return SchoolsNationalDirectory(schools)


def get_national_settings(schools: SchoolsDep) -> SettingsRecords:
    return schools.store


def get_service(db: Annotated[Session, Depends(get_db)],
                directory: Annotated[NationalDirectory, Depends(get_national_directory)],
                store: Annotated[SettingsRecords, Depends(get_national_settings)]
                ) -> NationalService:
    return NationalService(db, directory, store)


Svc = Annotated[NationalService, Depends(get_service)]
Who = Annotated[Principal, Depends(current_principal)]
Grade = Annotated[int, Query(ge=0, le=12)]


def _call(fn: Any, *args: Any, **kwargs: Any) -> Any:
    try:
        return fn(*args, **kwargs)
    except NotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found") from exc
    except Forbidden as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except Refused as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


def _synthetic_only(svc: NationalService, release_id: UUID) -> None:
    rel = _call(svc.release, release_id)
    if rel.data_kind != "synthetic":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")


@router.get("/levers")
def levers() -> dict[str, Any]:
    return {"levers": gaps.levers()}


@router.get("/demo/releases")
def demo_releases(svc: Svc) -> dict[str, Any]:
    return {"releases": svc.releases(None, data_kind="synthetic")}


@router.get("/demo/releases/{release_id}")
def demo_overview(release_id: UUID, svc: Svc, grade: Grade = 0) -> dict[str, Any]:
    _synthetic_only(svc, release_id)
    out: dict[str, Any] = _call(svc.overview, None, release_id, grade=grade)
    return out


@router.get("/demo/releases/{release_id}/regions/{region_id}")
def demo_region(release_id: UUID, region_id: UUID, svc: Svc, grade: Grade = 0
                ) -> dict[str, Any]:
    _synthetic_only(svc, release_id)
    out: dict[str, Any] = _call(svc.region_view, None, release_id, region_id, grade=grade)
    return out


@router.get("/releases")
def releases(who: Who, svc: Svc) -> dict[str, Any]:
    return {"releases": svc.releases(who.user.id, data_kind="real")}


class TakeRelease(BaseModel):
    nation_id: UUID
    subject: str = Field(max_length=24)
    school_year: int = Field(ge=2020, le=2100)
    period_seq: int = Field(ge=1, le=6)
    client_key: str = Field(min_length=8, max_length=64)


@router.post("/releases", status_code=status.HTTP_201_CREATED)
def take_release(body: TakeRelease, who: Who, svc: Svc) -> dict[str, Any]:
    rel = _call(svc.take_release, who.user.id, body.nation_id, subject=body.subject,
                school_year=body.school_year, period_seq=body.period_seq,
                client_key=body.client_key, now=datetime.now(UTC))
    return {"id": str(rel.id), "version": rel.version}


@router.get("/releases/{release_id}")
def overview(release_id: UUID, who: Who, svc: Svc, grade: Grade = 0) -> dict[str, Any]:
    out: dict[str, Any] = _call(svc.overview, who.user.id, release_id, grade=grade)
    return out


@router.get("/releases/{release_id}/regions/{region_id}")
def region(release_id: UUID, region_id: UUID, who: Who, svc: Svc, grade: Grade = 0
           ) -> dict[str, Any]:
    out: dict[str, Any] = _call(svc.region_view, who.user.id, release_id, region_id,
                                grade=grade)
    return out


@router.get("/benchmark/{organisation_id}")
def benchmark(organisation_id: UUID, who: Who, svc: Svc,
              subject: Annotated[str, Query(max_length=24)],
              school_year: Annotated[int, Query(ge=2020, le=2100)],
              period_seq: Annotated[int, Query(ge=1, le=6)]) -> dict[str, Any]:
    out: dict[str, Any] = _call(svc.school_benchmark, who.user.id, organisation_id,
                                subject=subject, school_year=school_year,
                                period_seq=period_seq)
    return out
