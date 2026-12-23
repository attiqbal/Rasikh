"""HTTP API of the resource library (B2) and of compulsory-subject exemptions.

Staff see folders by the library's rules; pupils see only resources made visible to their class.
Anything the caller may not see answers 404 (invariant 7). Creating calls take an
Idempotency-Key (invariant 6). Files are sent as the raw request body (Content-Type and an
X-File-Name header), so no form parser is needed; bytes go only to B0's file store.
"""

from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Annotated, Any, Literal
from urllib.parse import unquote
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db, get_identity
from app.modules.contracts.files import MAX_BYTES, FileNotFound
from app.modules.exemptions.service import ExemptionsService, exemption_json, school_year_of
from app.modules.identity.service import IdentityService
from app.modules.library import cross_tags
from app.modules.library.access import Forbidden, NotFound, Refused
from app.modules.library.models import DESCRIPTION_MAX, NAME_MAX, NOTE_MAX, TITLE_MAX
from app.modules.library.ports import SchoolsLibraryDirectory
from app.modules.library.service import (
    LibraryService,
    Upload,
    folder_json,
    pupil_resource_json,
    resource_json,
    version_json,
)
from app.modules.schools.service import Schools
from app.modules.standards.service import SqlStandardsService

router = APIRouter(prefix="/api/v1/library", tags=["library"],
                   dependencies=[Depends(check_origin)])
exemptions_router = APIRouter(prefix="/api/v1/exemptions", tags=["exemptions"],
                              dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
# B2's own copies of the loop's dependencies, so B2 never imports the loop (and its scoring).
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]


def get_clock() -> Callable[[], datetime]:
    """Server time (invariant 5). Tests override this dependency; clients never set the clock."""
    return lambda: datetime.now(UTC)


Clock = Annotated[Callable[[], datetime], Depends(get_clock)]


def get_schools(db: Db, identity: Annotated[IdentityService, Depends(get_identity)]) -> Schools:
    return Schools(db, identity)


SchoolsDep = Annotated[Schools, Depends(get_schools)]


def get_library(db: Db, schools: SchoolsDep) -> LibraryService:
    return LibraryService(db, SchoolsLibraryDirectory(schools), SqlStandardsService(db))


def get_exemptions(db: Db, schools: SchoolsDep) -> ExemptionsService:
    return ExemptionsService(db, SchoolsLibraryDirectory(schools))


Lib = Annotated[LibraryService, Depends(get_library)]
Ex = Annotated[ExemptionsService, Depends(get_exemptions)]


def call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (NotFound, Forbidden, FileNotFound) as exc:
        raise HTTPException(404, "Not found") from exc
    except Refused as exc:
        raise HTTPException(422, {"error": exc.code, "message": str(exc)} if exc.code
                            else str(exc)) from exc


def pupil_id_of(who: Principal, schools: Schools) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


async def read_upload(request: Request, name: str | None) -> Upload:
    data = await request.body()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "files are up to 50 MB")
    ctype = (request.headers.get("content-type") or "").split(";")[0].strip()
    return Upload(unquote(name or "file")[:255], ctype, data)


def _resource_out(lib: LibraryService, r: Any) -> dict[str, Any]:
    ids = lib.standard_ids([r.id])[r.id]
    return resource_json(r, ids, labels=lib.standards.labels(ids))


# ---- tags -----------------------------------------------------------------------------------

@router.get("/cross-tags")
def cross_tag_catalogue(who: Me) -> dict[str, Any]:
    return cross_tags.catalogue()


# ---- folders --------------------------------------------------------------------------------

@router.get("/schools/{org_id}/folders")
def folders(org_id: UUID, who: Me, lib: Lib,
            class_id: UUID | None = None) -> list[dict[str, Any]]:
    rows = call(lambda: lib.folders(who.user.id, org_id, class_id))
    return [folder_json(f) | {"mine": f.owner_id == who.user.id} for f in rows]


class FolderIn(BaseModel):
    scope: Literal["school", "class", "personal"]
    name: str = Field(min_length=1, max_length=NAME_MAX)
    class_id: UUID | None = None
    parent_id: UUID | None = None


@router.post("/schools/{org_id}/folders", status_code=201)
def create_folder(org_id: UUID, body: FolderIn, who: Me, lib: Lib,
                  key: IdemKey) -> dict[str, Any]:
    f = call(lambda: lib.create_folder(who.user.id, org_id, scope=body.scope, name=body.name,
                                       client_key=key, class_id=body.class_id,
                                       parent_id=body.parent_id))
    return folder_json(f)


class RenameIn(BaseModel):
    name: str = Field(min_length=1, max_length=NAME_MAX)


@router.put("/folders/{folder_id}/name")
def rename_folder(folder_id: UUID, body: RenameIn, who: Me, lib: Lib) -> dict[str, Any]:
    return folder_json(call(lambda: lib.rename_folder(who.user.id, folder_id, body.name)))


@router.post("/folders/{folder_id}/archive")
def archive_folder(folder_id: UUID, who: Me, lib: Lib, clock: Clock) -> dict[str, Any]:
    return folder_json(call(lambda: lib.archive_folder(who.user.id, folder_id, clock())))


# ---- resources ------------------------------------------------------------------------------

@router.get("/schools/{org_id}/resources")
def search(org_id: UUID, who: Me, lib: Lib,
           q: Annotated[str, Query(max_length=200)] = "", folder_id: UUID | None = None,
           subject: str | None = None, grade: Annotated[int | None, Query(ge=0, le=12)] = None,
           standard_id: UUID | None = None, language: Literal["ar", "en"] | None = None,
           kind: Literal["file", "link", "text"] | None = None, cross_tag: str | None = None,
           limit: Annotated[int, Query(ge=1, le=100)] = 30,
           offset: Annotated[int, Query(ge=0)] = 0) -> list[dict[str, Any]]:
    rows = call(lambda: lib.search(who.user.id, org_id, q, folder_id=folder_id,
                                   subject=subject, grade=grade, standard_id=standard_id,
                                   language=language, kind=kind, cross_tag=cross_tag,
                                   limit=limit, offset=offset))
    return [_resource_out(lib, r) for r in rows]


class DetailsIn(BaseModel):
    title: str = Field(min_length=1, max_length=TITLE_MAX)
    language: Literal["ar", "en", "both"]
    description: str | None = Field(default=None, max_length=DESCRIPTION_MAX)
    subject: str | None = Field(default=None, max_length=24)
    grade_min: int | None = Field(default=None, ge=0, le=12)
    grade_max: int | None = Field(default=None, ge=0, le=12)
    standard_ids: list[UUID] = Field(default_factory=list, max_length=20)
    cross_tags: list[str] = Field(default_factory=list, max_length=10)
    pupil_visible: bool = False


class ResourceIn(DetailsIn):
    kind: Literal["link", "text"]
    url: str | None = Field(default=None, max_length=2000)
    body: str | None = Field(default=None, max_length=20000)


@router.post("/folders/{folder_id}/resources", status_code=201)
def add_resource(folder_id: UUID, body: ResourceIn, who: Me, lib: Lib, key: IdemKey,
                 clock: Clock) -> dict[str, Any]:
    r = call(lambda: lib.add_resource(
        who.user.id, folder_id, kind=body.kind, title=body.title, language=body.language,
        client_key=key, now=clock(), description=body.description, subject=body.subject,
        grade_min=body.grade_min, grade_max=body.grade_max, standard_ids=body.standard_ids,
        cross_tag_codes=body.cross_tags, pupil_visible=body.pupil_visible, url=body.url,
        body=body.body))
    return _resource_out(lib, r)


@router.post("/folders/{folder_id}/files", status_code=201)
async def add_file(folder_id: UUID, request: Request, who: Me, lib: Lib, key: IdemKey,
                   clock: Clock, title: Annotated[str, Query(min_length=1, max_length=200)],
                   language: Literal["ar", "en", "both"],
                   x_file_name: Annotated[str | None, Header()] = None,
                   pupil_visible: bool = False) -> dict[str, Any]:
    """Upload a file as the raw body; describe it (tags, grades) afterwards with PUT details."""
    up = await read_upload(request, x_file_name)
    r = call(lambda: lib.add_resource(who.user.id, folder_id, kind="file", title=title,
                                      language=language, client_key=key, now=clock(),
                                      pupil_visible=pupil_visible, file=up))
    return _resource_out(lib, r)


@router.get("/resources/{resource_id}")
def resource(resource_id: UUID, who: Me, lib: Lib) -> dict[str, Any]:
    r = call(lambda: lib.readable(who.user.id, resource_id))
    return _resource_out(lib, r) | {"versions": [version_json(v) for v in lib.versions(r.id)]}


@router.put("/resources/{resource_id}/details")
def update_details(resource_id: UUID, body: DetailsIn, who: Me, lib: Lib,
                   clock: Clock) -> dict[str, Any]:
    r = call(lambda: lib.update_details(
        who.user.id, resource_id, title=body.title, language=body.language, now=clock(),
        description=body.description, subject=body.subject, grade_min=body.grade_min,
        grade_max=body.grade_max, standard_ids=body.standard_ids,
        cross_tag_codes=body.cross_tags, pupil_visible=body.pupil_visible))
    return _resource_out(lib, r)


class VersionIn(BaseModel):
    url: str | None = Field(default=None, max_length=2000)
    body: str | None = Field(default=None, max_length=20000)
    note: str | None = Field(default=None, max_length=NOTE_MAX)


@router.post("/resources/{resource_id}/versions", status_code=201)
def add_version(resource_id: UUID, body: VersionIn, who: Me, lib: Lib, key: IdemKey,
                clock: Clock) -> dict[str, Any]:
    v = call(lambda: lib.add_version(who.user.id, resource_id, client_key=key, now=clock(),
                                     note=body.note, url=body.url, body=body.body))
    return version_json(v)


@router.post("/resources/{resource_id}/file-versions", status_code=201)
async def add_file_version(resource_id: UUID, request: Request, who: Me, lib: Lib,
                           key: IdemKey, clock: Clock,
                           x_file_name: Annotated[str | None, Header()] = None,
                           note: Annotated[str | None, Query(max_length=NOTE_MAX)] = None
                           ) -> dict[str, Any]:
    up = await read_upload(request, x_file_name)
    v = call(lambda: lib.add_version(who.user.id, resource_id, client_key=key, now=clock(),
                                     note=note, file=up))
    return version_json(v)


@router.get("/resources/{resource_id}/content")
def open_resource(resource_id: UUID, who: Me, lib: Lib,
                  version: Annotated[int | None, Query(ge=1)] = None) -> dict[str, Any]:
    return call(lambda: lib.open(who.user.id, resource_id, version))


class MoveIn(BaseModel):
    folder_id: UUID


@router.post("/resources/{resource_id}/move")
def move(resource_id: UUID, body: MoveIn, who: Me, lib: Lib, clock: Clock) -> dict[str, Any]:
    return _resource_out(lib, call(lambda: lib.move(who.user.id, resource_id, body.folder_id,
                                                    clock())))


@router.post("/resources/{resource_id}/archive")
def archive(resource_id: UUID, who: Me, lib: Lib, clock: Clock) -> dict[str, Any]:
    return _resource_out(lib, call(lambda: lib.archive(who.user.id, resource_id, clock())))


# ---- pupils ---------------------------------------------------------------------------------

@router.get("/classes/{class_id}/me/resources")
def my_resources(class_id: UUID, who: Me, lib: Lib,
                 schools: SchoolsDep) -> list[dict[str, Any]]:
    pupil = pupil_id_of(who, schools)
    return [pupil_resource_json(r)
            for r in call(lambda: lib.class_resources_for_pupil(pupil, class_id))]


@router.get("/classes/{class_id}/me/resources/{resource_id}/content")
def my_resource(class_id: UUID, resource_id: UUID, who: Me, lib: Lib,
                schools: SchoolsDep) -> dict[str, Any]:
    pupil = pupil_id_of(who, schools)
    return call(lambda: lib.open_for_pupil(pupil, class_id, resource_id))


# ---- exemptions (MOE-3) ---------------------------------------------------------------------

class ExemptionIn(BaseModel):
    """No reason field, on purpose (PDPPL Article 16)."""

    model_config = {"extra": "forbid"}
    subject: Literal["arabic", "islamic", "qatar_history"]
    academic_year: str = Field(pattern=r"^\d{4}-\d{4}$")
    ministry_reference: str | None = Field(default=None, max_length=64)
    decided_on: date | None = None


@exemptions_router.post("/pupils/{pupil_id}", status_code=201)
def record_exemption(pupil_id: UUID, body: ExemptionIn, who: Me, ex: Ex,
                     key: IdemKey) -> dict[str, Any]:
    return exemption_json(call(lambda: ex.record(
        who.user.id, pupil_id, subject=body.subject, academic_year=body.academic_year,
        client_key=key, ministry_reference=body.ministry_reference,
        decided_on=body.decided_on)))


@exemptions_router.post("/{exemption_id}/withdraw")
def withdraw_exemption(exemption_id: UUID, who: Me, ex: Ex, clock: Clock) -> dict[str, Any]:
    return exemption_json(call(lambda: ex.withdraw(who.user.id, exemption_id, clock())))


@exemptions_router.get("/schools/{org_id}")
def school_exemptions(org_id: UUID, who: Me, ex: Ex, clock: Clock, schools: SchoolsDep,
                      year: str | None = None) -> list[dict[str, Any]]:
    y = year or school_year_of(clock().date())
    rows = call(lambda: ex.for_school(who.user.id, org_id, y))
    names = schools.pupil_names(org_id, {r.pupil_id for r in rows})
    return [{**exemption_json(r), "pupil": names.get(r.pupil_id, "")} for r in rows]


@exemptions_router.get("/classes/{class_id}")
def class_exemptions(class_id: UUID, who: Me, ex: Ex, clock: Clock,
                     year: str | None = None) -> list[dict[str, str]]:
    y = year or school_year_of(clock().date())
    return call(lambda: ex.class_view(who.user.id, class_id, y))
