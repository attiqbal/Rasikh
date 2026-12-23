"""HTTP API of assignments (B3): rubrics, assignments, submissions and next-step feedback.

Staff see their own classes, pupils their own work, parents their own child's released feedback.
Anything the caller may not see answers 404 (invariant 7). The clock is the server's (invariant
5). Creating calls take an Idempotency-Key (invariant 6). The gradebook and retrieval APIs reuse
`get_b3` from here.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.assignments.models import (
    COMMENT_MAX,
    INSTRUCTIONS_MAX,
    RESPONSE_MAX,
    TEXT_MAX,
    TITLE_MAX,
)
from app.modules.assignments.ports import SchoolsB3Directory, SqlB3Standards
from app.modules.assignments.service import (
    AssignmentsService,
    assignment_json,
    feedback_json,
    rubric_json,
    submission_json,
)
from app.modules.gradebook.service import GradebookService
from app.modules.learning_loop import service as loop
from app.modules.learning_loop.api import Clock, IdemKey, SchoolsDep, get_loop
from app.modules.retrieval.service import AssignmentsTaught, RetrievalService, extra_sources
from app.modules.schools.service import Schools
from app.modules.standards.service import SqlStandardsService

router = APIRouter(prefix="/api/v1/assignments", tags=["assignments"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
LoopDep = Annotated[loop.LearningLoopService, Depends(get_loop)]
MAX_UPLOAD = 20 * 1024 * 1024


@dataclass
class B3:
    assignments: AssignmentsService
    gradebook: GradebookService
    retrieval: RetrievalService


def get_b3(db: Db, schools: SchoolsDep, lp: LoopDep) -> B3:
    d = SchoolsB3Directory(schools)
    st = SqlB3Standards(SqlStandardsService(db))
    gb = GradebookService(db, d, lp, st)
    asg = AssignmentsService(db, d, st, lp, gb)
    sources = [AssignmentsTaught(asg), *extra_sources(db, schools)]
    return B3(asg, gb, RetrievalService(db, d, st, lp, gb, asg, sources))


B3Dep = Annotated[B3, Depends(get_b3)]


def call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (loop.NotFound, loop.Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except loop.Refused as exc:
        raise HTTPException(422, str(exc)) from exc


def pupil_of(who: Principal, schools: Schools) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


# ---- rubrics (school library) ---------------------------------------------------------------

class LevelIn(BaseModel):
    points: int = Field(ge=0, le=100)
    ar: str | None = Field(default=None, max_length=300)
    en: str | None = Field(default=None, max_length=300)


class CriterionIn(BaseModel):
    code: str = Field(min_length=1, max_length=24)
    ar: str | None = Field(default=None, max_length=300)
    en: str | None = Field(default=None, max_length=300)
    standard_id: UUID | None = None
    levels: list[LevelIn] = Field(min_length=2, max_length=6)


class RubricIn(BaseModel):
    title: str = Field(min_length=1, max_length=TITLE_MAX)
    criteria: list[CriterionIn] = Field(min_length=1, max_length=8)


def _criteria(body: RubricIn) -> list[dict[str, Any]]:
    return [c.model_dump(mode="json") for c in body.criteria]


@router.get("/labels")
def labels(who: Me, db: Db,
           ids: Annotated[list[UUID], Query(max_length=100)]) -> dict[str, dict[str, Any]]:
    """Code and Arabic/English text of curriculum standards, for screens (public curriculum
    content; signed-in users only)."""
    del who
    return SqlStandardsService(db).labels(ids)


@router.get("/classes/{class_id}/standards")
def class_standards(class_id: UUID, who: Me, b3: B3Dep, db: Db) -> list[dict[str, Any]]:
    """The standards a class's teacher can tag work with: every framework's standards for the
    class's grade, placeholder ones labelled by provenance."""
    grade = call(lambda: b3.assignments.class_grade(who.user.id, class_id))
    svc = SqlStandardsService(db)
    return [{"id": str(s.id), "subject": f.subject, "code": s.code, "text_ar": s.title_ar,
             "text_en": s.title_en, "grade": s.grade, "provenance": f.provenance.value}
            for f in svc.frameworks() for s in svc.standards_for(f.id, grade)]


@router.get("/schools/{org_id}/rubrics")
def rubrics(org_id: UUID, who: Me, b3: B3Dep) -> list[dict[str, Any]]:
    return [rubric_json(r) for r in call(lambda: b3.assignments.rubrics(who.user.id, org_id))]


@router.post("/schools/{org_id}/rubrics", status_code=201)
def create_rubric(org_id: UUID, body: RubricIn, who: Me, b3: B3Dep,
                  key: IdemKey) -> dict[str, Any]:
    return rubric_json(call(lambda: b3.assignments.create_rubric(
        who.user.id, org_id, title=body.title, criteria=_criteria(body), client_key=key)))


@router.put("/schools/{org_id}/rubrics/{rubric_id}")
def revise_rubric(org_id: UUID, rubric_id: UUID, body: RubricIn, who: Me, b3: B3Dep,
                  key: IdemKey) -> dict[str, Any]:
    return rubric_json(call(lambda: b3.assignments.revise_rubric(
        who.user.id, org_id, rubric_id, title=body.title, criteria=_criteria(body),
        client_key=key)))


@router.post("/schools/{org_id}/rubrics/{rubric_id}/publish")
def publish_rubric(org_id: UUID, rubric_id: UUID, who: Me, b3: B3Dep,
                   clock: Clock) -> dict[str, Any]:
    return rubric_json(call(lambda: b3.assignments.publish_rubric(who.user.id, org_id,
                                                                  rubric_id, clock())))


# ---- staff: assignments ---------------------------------------------------------------------

class AssignmentIn(BaseModel):
    kind: Literal["classwork", "homework"]
    title: str = Field(min_length=1, max_length=TITLE_MAX)
    instructions: str = Field(min_length=1, max_length=INSTRUCTIONS_MAX)
    standard_ids: list[UUID] = Field(min_length=1, max_length=5)
    opens_at: datetime
    due_at: datetime
    estimated_minutes: int = Field(ge=1, le=240)
    rubric_id: UUID | None = None
    max_points: int | None = Field(default=None, ge=1, le=1000)
    response_types: list[Literal["text", "ink", "file"]] = Field(default=["text", "ink"],
                                                                 max_length=3)
    required_input: Literal["text", "ink", "file"] | None = None
    late_until: datetime | None = None
    supervised: bool = False
    task_tags: list[Literal["pisa_style"]] = Field(default=[], max_length=3)


@router.get("/to-mark")
def to_mark(who: Me, b3: B3Dep) -> list[dict[str, Any]]:
    """Work handed in and waiting for the signed-in teacher's feedback, in their own classes."""
    return b3.assignments.to_mark(who.user.id)


@router.get("/classes/{class_id}")
def class_assignments(class_id: UUID, who: Me, b3: B3Dep) -> list[dict[str, Any]]:
    return [assignment_json(a)
            for a in call(lambda: b3.assignments.class_assignments(who.user.id, class_id))]


@router.post("/classes/{class_id}", status_code=201)
def create(class_id: UUID, body: AssignmentIn, who: Me, b3: B3Dep,
           key: IdemKey) -> dict[str, Any]:
    return assignment_json(call(lambda: b3.assignments.create(
        who.user.id, class_id, kind=body.kind, title=body.title, instructions=body.instructions,
        standard_ids=body.standard_ids, opens_at=body.opens_at, due_at=body.due_at,
        estimated_minutes=body.estimated_minutes, client_key=key, rubric_id=body.rubric_id,
        max_points=body.max_points, response_types=body.response_types,
        late_until=body.late_until, supervised=body.supervised, task_tags=body.task_tags,
        required_input=body.required_input)))


@router.delete("/{assignment_id}", status_code=204)
def delete_draft(assignment_id: UUID, who: Me, b3: B3Dep) -> None:
    call(lambda: b3.assignments.delete_draft(who.user.id, assignment_id))


@router.post("/{assignment_id}/publish")
def publish(assignment_id: UUID, who: Me, b3: B3Dep, clock: Clock) -> dict[str, Any]:
    out = call(lambda: b3.assignments.publish(who.user.id, assignment_id, clock()))
    return {**assignment_json(out.assignment),
            "over_homework_limit": {str(p): m for p, m in out.over_limit.items()}}


@router.post("/{assignment_id}/close")
def close(assignment_id: UUID, who: Me, b3: B3Dep, clock: Clock) -> dict[str, Any]:
    return assignment_json(call(lambda: b3.assignments.close(who.user.id, assignment_id,
                                                             clock())))


@router.get("/{assignment_id}/submissions")
def submissions(assignment_id: UUID, who: Me, b3: B3Dep) -> dict[str, Any]:
    return call(lambda: b3.assignments.submissions(who.user.id, assignment_id))


class StepIn(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    standard_id: UUID | None = None


class FeedbackIn(BaseModel):
    next_steps: list[StepIn] = Field(min_length=1, max_length=3)
    comment: str | None = Field(default=None, max_length=COMMENT_MAX)
    levels: dict[str, int] | None = None
    points: int | None = Field(default=None, ge=0, le=1000)
    release: bool = False


@router.put("/{assignment_id}/pupils/{pupil_id}/feedback")
def give_feedback(assignment_id: UUID, pupil_id: UUID, body: FeedbackIn, who: Me, b3: B3Dep,
                  clock: Clock) -> dict[str, Any]:
    svc = b3.assignments
    f = call(lambda: svc.give_feedback(
        who.user.id, assignment_id, pupil_id,
        next_steps=[s.model_dump(mode="json") for s in body.next_steps], comment=body.comment,
        levels=body.levels, points=body.points, release=body.release, now=clock()))
    return feedback_json(f, [], show_points=True)


async def _body(request: Request) -> tuple[bytes, str]:
    """Uploads are the raw bytes of one file, with its type in Content-Type (no multipart)."""
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > MAX_UPLOAD:
            raise HTTPException(413, "File too large")
    ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
    return bytes(data), ctype


@router.post("/feedback/{feedback_id}/voice")
async def attach_voice(feedback_id: UUID, who: Me, b3: B3Dep,
                       request: Request) -> dict[str, Any]:
    data, ctype = await _body(request)
    f = call(lambda: b3.assignments.attach_voice(who.user.id, feedback_id, content_type=ctype,
                                                 data=data))
    return feedback_json(f, [], show_points=True)


@router.post("/feedback/{feedback_id}/ink")
async def attach_feedback_ink(feedback_id: UUID, who: Me, b3: B3Dep,
                              request: Request) -> dict[str, Any]:
    data, _ = await _body(request)
    f = call(lambda: b3.assignments.attach_ink(who.user.id, feedback_id, data=data))
    return feedback_json(f, [], show_points=True)


@router.post("/feedback/{feedback_id}/release")
def release(feedback_id: UUID, who: Me, b3: B3Dep, clock: Clock) -> dict[str, Any]:
    f = call(lambda: b3.assignments.release(who.user.id, feedback_id, clock()))
    return feedback_json(f, [], show_points=True)


@router.post("/{assignment_id}/release-all")
def release_all(assignment_id: UUID, who: Me, b3: B3Dep, clock: Clock) -> dict[str, int]:
    return {"released": call(lambda: b3.assignments.release_all(who.user.id, assignment_id,
                                                                clock()))}


@router.post("/{assignment_id}/pupils/{pupil_id}/files/{file_id}/read")
def read_handwriting(assignment_id: UUID, pupil_id: UUID, file_id: UUID, who: Me, b3: B3Dep,
                     clock: Clock) -> dict[str, Any]:
    return call(lambda: b3.assignments.read_handwriting(who.user.id, assignment_id, pupil_id,
                                                        file_id, clock()))


@router.get("/{assignment_id}/pupils/{pupil_id}/files/{file_id}")
def file_link(assignment_id: UUID, pupil_id: UUID, file_id: UUID, who: Me, b3: B3Dep,
              schools: SchoolsDep) -> dict[str, str]:
    me = schools.pupil_of(who.user.id)
    return {"url": call(lambda: b3.assignments.file_link(
        who.user.id, actor_is_pupil=me.id if me else None, assignment_id=assignment_id,
        pupil_id=pupil_id, file_id=file_id))}


@router.get("/feedback/{feedback_id}/{media}")
def media_link(feedback_id: UUID, media: Literal["voice", "ink"], who: Me, b3: B3Dep,
               schools: SchoolsDep) -> dict[str, str]:
    me = schools.pupil_of(who.user.id)
    return {"url": call(lambda: b3.assignments.voice_link(
        who.user.id, feedback_id, pupil_id=me.id if me else None, media=media))}


# ---- pupil ----------------------------------------------------------------------------------

@router.get("/classes/{class_id}/me")
def my_assignments(class_id: UUID, who: Me, b3: B3Dep, schools: SchoolsDep,
                   clock: Clock) -> list[dict[str, Any]]:
    pupil = pupil_of(who, schools)
    return call(lambda: b3.assignments.my_assignments(pupil, class_id, clock()))


class DraftIn(BaseModel):
    text: str | None = Field(default=None, max_length=TEXT_MAX)


@router.put("/{assignment_id}/me")
def save_draft(assignment_id: UUID, body: DraftIn, who: Me, b3: B3Dep, schools: SchoolsDep,
               clock: Clock) -> dict[str, Any]:
    pupil = pupil_of(who, schools)
    return submission_json(call(lambda: b3.assignments.save_draft(
        pupil, assignment_id, text=body.text, now=clock())))


@router.post("/{assignment_id}/me/files", status_code=201)
async def attach_file(assignment_id: UUID, who: Me, b3: B3Dep, schools: SchoolsDep,
                      clock: Clock, request: Request,
                      name: Annotated[str, Query(min_length=1, max_length=120)] = "file"
                      ) -> dict[str, Any]:
    pupil = pupil_of(who, schools)
    data, ctype = await _body(request)
    return submission_json(call(lambda: b3.assignments.attach_file(
        pupil, who.user.id, assignment_id, filename=name, content_type=ctype, data=data,
        now=clock())))


@router.post("/{assignment_id}/me/ink", status_code=201)
async def save_ink(assignment_id: UUID, who: Me, b3: B3Dep, schools: SchoolsDep, clock: Clock,
                   request: Request,
                   confirmed_text: Annotated[str | None, Query(max_length=TEXT_MAX)] = None,
                   replaces: UUID | None = None) -> dict[str, Any]:
    """One page of ink strokes as the body; the recognised text the pupil confirmed, if any."""
    pupil = pupil_of(who, schools)
    data, _ = await _body(request)
    return submission_json(call(lambda: b3.assignments.save_ink(
        pupil, who.user.id, assignment_id, data=data, confirmed_text=confirmed_text,
        replaces=replaces, now=clock())))


@router.delete("/{assignment_id}/me/files/{file_id}")
def remove_file(assignment_id: UUID, file_id: UUID, who: Me, b3: B3Dep, schools: SchoolsDep,
                clock: Clock) -> dict[str, Any]:
    pupil = pupil_of(who, schools)
    return submission_json(call(lambda: b3.assignments.remove_file(pupil, assignment_id,
                                                                   file_id, clock())))


@router.post("/{assignment_id}/me/submit")
def submit(assignment_id: UUID, who: Me, b3: B3Dep, schools: SchoolsDep,
           clock: Clock) -> dict[str, Any]:
    pupil = pupil_of(who, schools)
    return submission_json(call(lambda: b3.assignments.submit(pupil, assignment_id, clock())))


@router.get("/{assignment_id}/me/feedback")
def my_feedback(assignment_id: UUID, who: Me, b3: B3Dep,
                schools: SchoolsDep) -> list[dict[str, Any]]:
    pupil = pupil_of(who, schools)
    return call(lambda: b3.assignments.my_feedback(pupil, assignment_id))


class ResponseIn(BaseModel):
    response: str = Field(min_length=1, max_length=RESPONSE_MAX)


@router.post("/feedback/{feedback_id}/steps/{step}", status_code=201)
def respond(feedback_id: UUID, step: int, body: ResponseIn, who: Me, b3: B3Dep,
            schools: SchoolsDep) -> dict[str, Any]:
    pupil = pupil_of(who, schools)
    r = call(lambda: b3.assignments.respond(pupil, feedback_id, step, body.response))
    return {"feedback_id": str(r.feedback_id), "step": r.step, "response": r.response}


# ---- parent ---------------------------------------------------------------------------------

@router.get("/classes/{class_id}/pupils/{pupil_id}/feedback")
def child_class_feedback(class_id: UUID, pupil_id: UUID, who: Me,
                         b3: B3Dep) -> list[dict[str, Any]]:
    return call(lambda: b3.assignments.child_class_feedback(who.user.id, class_id, pupil_id))


@router.get("/{assignment_id}/pupils/{pupil_id}/feedback")
def child_feedback(assignment_id: UUID, pupil_id: UUID, who: Me,
                   b3: B3Dep) -> list[dict[str, Any]]:
    return call(lambda: b3.assignments.child_feedback(who.user.id, assignment_id, pupil_id))
