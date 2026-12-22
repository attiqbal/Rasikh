"""HTTP API of lessons (B2).

Staff write, publish, copy and plan lessons; pupils read the pupil view of lessons released to
their class. Anything the caller may not see answers 404 (invariant 7). Creating calls take an
Idempotency-Key (invariant 6); saving a draft is a PUT of the whole draft. The clock is the
server's.
"""

from datetime import date, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.lessons import template as templates
from app.modules.lessons.ink import LessonInkService
from app.modules.lessons.service import LessonsService, lesson_json
from app.modules.library.api import Clock, IdemKey, Lib, SchoolsDep, call, pupil_id_of
from app.modules.library.ports import SchoolsLibraryDirectory

router = APIRouter(prefix="/api/v1/lessons", tags=["lessons"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]


def get_lessons(db: Db, schools: SchoolsDep, lib: Lib) -> LessonsService:
    return LessonsService(db, SchoolsLibraryDirectory(schools), lib)


Svc = Annotated[LessonsService, Depends(get_lessons)]


# ---- templates and the lesson studio starter -------------------------------------------------

@router.get("/templates")
def list_templates(who: Me) -> list[dict[str, Any]]:
    return [templates.template_json(templates.get(t)) for t in templates.TEMPLATES]


class StarterIn(BaseModel):
    standard_ids: list[UUID] = Field(min_length=1, max_length=5)
    language: Literal["ar", "en", "both"] = "ar"
    template: Literal["rosenshine-v1", "free-v1"] = "rosenshine-v1"


@router.post("/starter")
def starter(body: StarterIn, who: Me, svc: Svc) -> dict[str, Any]:
    """An unsaved draft body from standards (no AI); create it with POST /schools/{id}."""
    return call(lambda: svc.starter(body.standard_ids, language=body.language,
                                    template=body.template))


# ---- authoring -------------------------------------------------------------------------------

class SimulationIn(BaseModel):
    source: Literal["phet", "geogebra"]
    ref: str = Field(min_length=2, max_length=80)
    title: dict[str, str] | None = None


class SectionIn(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    minutes: int | None = Field(default=None, ge=0, le=240)
    teacher_notes: dict[str, str] | None = None
    pupil_text: dict[str, str] | None = None
    checks: list[dict[str, str]] = Field(default_factory=list, max_length=10)
    resource_ids: list[UUID] = Field(default_factory=list, max_length=20)
    simulations: list["SimulationIn"] = Field(default_factory=list, max_length=3)


class DraftIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    language: Literal["ar", "en", "both"]
    template: Literal["rosenshine-v1", "free-v1"] | None = None
    duration_minutes: int | None = Field(default=None, ge=5, le=240)
    sections: list[SectionIn] = Field(default_factory=list, max_length=8)
    standard_ids: list[UUID] = Field(default_factory=list, max_length=20)
    cross_tags: list[str] = Field(default_factory=list, max_length=10)


class CreateIn(BaseModel):
    subject: str = Field(pattern=r"^[a-z_]{2,24}$")
    grade: int = Field(ge=0, le=12)
    title: str = Field(min_length=1, max_length=200)
    language: Literal["ar", "en", "both"]
    template: Literal["rosenshine-v1", "free-v1"] | None = None
    draft: DraftIn | None = None
    from_starter: bool = False


def _sections(d: DraftIn) -> list[dict[str, Any]]:
    return [s.model_dump(mode="json") for s in d.sections]


def _out(svc: LessonsService, lesson_id: UUID, actor: UUID,
         number: int | None = None) -> dict[str, Any]:
    row, v = svc.view(actor, lesson_id, number)
    return svc.version_json(row, v)


@router.post("/schools/{org_id}", status_code=201)
def create(org_id: UUID, body: CreateIn, who: Me, svc: Svc, key: IdemKey,
           clock: Clock) -> dict[str, Any]:
    draft = None
    if body.draft is not None:
        d = body.draft
        draft = {"title": d.title, "language": d.language, "template": d.template,
                 "duration_minutes": d.duration_minutes, "sections": _sections(d),
                 "standard_ids": d.standard_ids, "cross_tag_codes": d.cross_tags}
    row, _ = call(lambda: svc.create(
        who.user.id, org_id, subject=body.subject, grade=body.grade, title=body.title,
        language=body.language, client_key=key, now=clock(), template=body.template,
        draft=draft, drafted_by="starter" if body.from_starter and draft else None))
    return _out(svc, row.id, who.user.id)


@router.get("/schools/{org_id}/standards")
def pickable_standards(org_id: UUID, who: Me, svc: Svc,
                       subject: Annotated[str, Query(pattern=r"^[a-z_]{2,24}$")],
                       grade: Annotated[int, Query(ge=0, le=12)]) -> list[dict[str, Any]]:
    return call(lambda: svc.pickable_standards(who.user.id, org_id, subject, grade))


@router.get("/schools/{org_id}")
def lessons(org_id: UUID, who: Me, svc: Svc, subject: str | None = None,
            grade: Annotated[int | None, Query(ge=0, le=12)] = None,
            mine: bool = False) -> list[dict[str, Any]]:
    rows = call(lambda: svc.lessons(who.user.id, org_id, subject=subject, grade=grade,
                                    mine_only=mine))
    out = []
    for r in rows:
        _, v = svc.view(who.user.id, r.id)
        out.append(lesson_json(r, v.title) | {"mine": r.owner_id == who.user.id})
    return out


@router.get("/{lesson_id}")
def view(lesson_id: UUID, who: Me, svc: Svc,
         version: Annotated[int | None, Query(ge=1)] = None) -> dict[str, Any]:
    return call(lambda: _out(svc, lesson_id, who.user.id, version))


@router.get("/{lesson_id}/versions")
def versions(lesson_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return [{"version": v.number, "status": v.status, "title": v.title,
             "published_at": v.published_at.isoformat() if v.published_at else None}
            for v in call(lambda: svc.versions(who.user.id, lesson_id))]


@router.put("/{lesson_id}/draft")
def save_draft(lesson_id: UUID, body: DraftIn, who: Me, svc: Svc,
               clock: Clock) -> dict[str, Any]:
    call(lambda: svc.save_draft(who.user.id, lesson_id, title=body.title,
                                language=body.language, sections=_sections(body), now=clock(),
                                template=body.template, duration_minutes=body.duration_minutes,
                                standard_ids=body.standard_ids,
                                cross_tag_codes=body.cross_tags))
    return _out(svc, lesson_id, who.user.id)


@router.post("/{lesson_id}/publish")
def publish(lesson_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    v = call(lambda: svc.publish(who.user.id, lesson_id, clock()))
    return _out(svc, lesson_id, who.user.id, v.number)


@router.post("/{lesson_id}/new-version")
def new_version(lesson_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    v = call(lambda: svc.start_new_version(who.user.id, lesson_id, clock()))
    return _out(svc, lesson_id, who.user.id, v.number)


@router.post("/{lesson_id}/copy", status_code=201)
def copy(lesson_id: UUID, who: Me, svc: Svc, key: IdemKey, clock: Clock) -> dict[str, Any]:
    row, _ = call(lambda: svc.copy(who.user.id, lesson_id, client_key=key, now=clock()))
    return _out(svc, row.id, who.user.id)


@router.post("/{lesson_id}/archive")
def archive(lesson_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    row = call(lambda: svc.archive(who.user.id, lesson_id, clock()))
    return lesson_json(row)


# ---- class plans ----------------------------------------------------------------------------

class PlanIn(BaseModel):
    lesson_id: UUID
    planned_for: date
    slot_ref: UUID | None = None
    released_to_pupils: bool = True


@router.post("/classes/{class_id}/plans", status_code=201)
def plan(class_id: UUID, body: PlanIn, who: Me, svc: Svc, key: IdemKey,
         clock: Clock) -> dict[str, Any]:
    p = call(lambda: svc.plan(who.user.id, class_id, body.lesson_id,
                              planned_for=body.planned_for, client_key=key, now=clock(),
                              slot_ref=body.slot_ref,
                              released_to_pupils=body.released_to_pupils))
    return svc.plan_json(p)


@router.get("/classes/{class_id}/plans")
def class_plans(class_id: UUID, who: Me, svc: Svc, clock: Clock,
                start: date | None = None, end: date | None = None) -> list[dict[str, Any]]:
    today = clock().date()
    s, e = start or today - timedelta(days=7), end or today + timedelta(days=21)
    return [svc.plan_json(p) for p in call(lambda: svc.class_plans(who.user.id, class_id, s, e))]


class PlanUpdateIn(BaseModel):
    status: Literal["planned", "taught", "skipped"] | None = None
    planned_for: date | None = None
    released_to_pupils: bool | None = None
    use_latest_version: bool = False


@router.patch("/classes/{class_id}/plans/{plan_id}")
def update_plan(class_id: UUID, plan_id: UUID, body: PlanUpdateIn, who: Me, svc: Svc,
                clock: Clock) -> dict[str, Any]:
    p = call(lambda: svc.update_plan(who.user.id, class_id, plan_id, now=clock(),
                                     status=body.status, planned_for=body.planned_for,
                                     released_to_pupils=body.released_to_pupils,
                                     use_latest_version=body.use_latest_version))
    return svc.plan_json(p)


# ---- pupils ---------------------------------------------------------------------------------

@router.get("/classes/{class_id}/me")
def my_lessons(class_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
               clock: Clock) -> list[dict[str, Any]]:
    pupil = pupil_id_of(who, schools)
    return call(lambda: svc.pupil_lessons(pupil, class_id, clock().date()))


@router.get("/classes/{class_id}/me/{plan_id}")
def my_lesson(class_id: UUID, plan_id: UUID, who: Me, svc: Svc, schools: SchoolsDep,
              clock: Clock) -> dict[str, Any]:
    pupil = pupil_id_of(who, schools)
    return call(lambda: svc.pupil_lesson(pupil, class_id, plan_id, clock().date()))


@router.get("/classes/{class_id}/me/{plan_id}/resources/{resource_id}")
def my_lesson_resource(class_id: UUID, plan_id: UUID, resource_id: UUID, who: Me, svc: Svc,
                       schools: SchoolsDep, clock: Clock) -> dict[str, Any]:
    pupil = pupil_id_of(who, schools)
    return call(lambda: svc.pupil_open_resource(pupil, class_id, plan_id, resource_id,
                                                clock().date()))


# ---- handwriting: worksheets, letter formation, live slide annotation (r0027) -------------

def get_ink(svc: Svc) -> LessonInkService:
    return LessonInkService(svc)


Ink = Annotated[LessonInkService, Depends(get_ink)]


class InkIn(BaseModel):
    ink: dict[str, Any]


class PresentIn(BaseModel):
    section: str | None = Field(default=None, max_length=32)


Since = Annotated[int | None, Query(ge=0)]


@router.get("/classes/{class_id}/me/{plan_id}/ink")
def my_worksheets(class_id: UUID, plan_id: UUID, who: Me, ink: Ink, schools: SchoolsDep,
                  clock: Clock) -> list[dict[str, Any]]:
    pupil = pupil_id_of(who, schools)
    return call(lambda: ink.my_worksheets(pupil, class_id, plan_id, clock().date()))


@router.get("/classes/{class_id}/me/{plan_id}/ink/{section}")
def my_worksheet(class_id: UUID, plan_id: UUID, section: str, who: Me, ink: Ink,
                 schools: SchoolsDep, clock: Clock) -> dict[str, Any]:
    pupil = pupil_id_of(who, schools)
    return call(lambda: ink.my_worksheet(pupil, class_id, plan_id, section, clock().date()))


@router.put("/classes/{class_id}/me/{plan_id}/ink/{section}")
def save_my_worksheet(class_id: UUID, plan_id: UUID, section: str, body: InkIn, who: Me,
                      ink: Ink, schools: SchoolsDep, clock: Clock) -> dict[str, Any]:
    pupil = pupil_id_of(who, schools)
    now = clock()
    return call(lambda: ink.save_worksheet(pupil, who.user.id, class_id, plan_id, section,
                                           body.ink, today=now.date(), now=now))


@router.get("/classes/{class_id}/me/{plan_id}/live")
def my_live(class_id: UUID, plan_id: UUID, who: Me, ink: Ink, schools: SchoolsDep,
            clock: Clock, since: Since = None) -> dict[str, Any]:
    pupil = pupil_id_of(who, schools)
    return call(lambda: ink.my_live(pupil, class_id, plan_id, since=since,
                                    today=clock().date()))


@router.get("/classes/{class_id}/letters/me")
def my_letters(class_id: UUID, who: Me, ink: Ink, schools: SchoolsDep) -> dict[str, Any]:
    pupil = pupil_id_of(who, schools)
    if not call(lambda: ink.letters_open(pupil, class_id)):
        return {"open": False, "letters": []}
    return {"open": True, "letters": call(lambda: ink.my_letters(pupil, class_id))}


@router.get("/classes/{class_id}/letters/me/{code}")
def my_letter(class_id: UUID, code: str, who: Me, ink: Ink,
              schools: SchoolsDep) -> dict[str, Any]:
    pupil = pupil_id_of(who, schools)
    return call(lambda: ink.my_letter(pupil, class_id, code))


@router.put("/classes/{class_id}/letters/me/{code}")
def save_my_letter(class_id: UUID, code: str, body: InkIn, who: Me, ink: Ink,
                   schools: SchoolsDep, clock: Clock) -> dict[str, Any]:
    pupil = pupil_id_of(who, schools)
    return call(lambda: ink.save_letter(pupil, who.user.id, class_id, code, body.ink, clock()))


@router.get("/classes/{class_id}/letters")
def class_letters(class_id: UUID, who: Me, ink: Ink) -> list[dict[str, Any]]:
    return call(lambda: ink.class_letters(who.user.id, class_id))


@router.get("/classes/{class_id}/letters/{pupil_id}/{code}")
def pupil_letter(class_id: UUID, pupil_id: UUID, code: str, who: Me,
                 ink: Ink) -> dict[str, Any]:
    return call(lambda: ink.pupil_letter(who.user.id, class_id, pupil_id, code))


@router.get("/classes/{class_id}/plans/{plan_id}/ink")
def class_worksheets(class_id: UUID, plan_id: UUID, who: Me, ink: Ink) -> list[dict[str, Any]]:
    return call(lambda: ink.class_worksheets(who.user.id, class_id, plan_id))


@router.get("/classes/{class_id}/plans/{plan_id}/ink/{pupil_id}/{section}")
def pupil_worksheet(class_id: UUID, plan_id: UUID, pupil_id: UUID, section: str, who: Me,
                    ink: Ink) -> dict[str, Any]:
    return call(lambda: ink.pupil_worksheet(who.user.id, class_id, plan_id, pupil_id, section))


@router.put("/classes/{class_id}/plans/{plan_id}/live")
def present(class_id: UUID, plan_id: UUID, body: PresentIn, who: Me,
            ink: Ink) -> dict[str, Any]:
    return call(lambda: ink.present(who.user.id, class_id, plan_id, body.section))


@router.put("/classes/{class_id}/plans/{plan_id}/live/{section}")
def annotate(class_id: UUID, plan_id: UUID, section: str, body: InkIn, who: Me, ink: Ink,
             clock: Clock) -> dict[str, Any]:
    return call(lambda: ink.annotate(who.user.id, class_id, plan_id, section, body.ink,
                                     clock()))


@router.get("/classes/{class_id}/plans/{plan_id}/live")
def live(class_id: UUID, plan_id: UUID, who: Me, ink: Ink, since: Since = None,
         section: Annotated[str | None, Query(max_length=32)] = None) -> dict[str, Any]:
    return call(lambda: ink.live(who.user.id, class_id, plan_id, since=since,
                                 section=section))
