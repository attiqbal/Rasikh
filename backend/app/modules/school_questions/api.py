"""HTTP API for questions schools and authorities write, and the checks built from them.

A refusal carries a code the screens translate: {"error": code, "message": English, ...}.
Anything the caller may not see answers 404 (invariant 7).
"""

from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.learning_loop import service as loop
from app.modules.learning_loop.api import Subject, get_clock, get_loop, get_schools
from app.modules.learning_loop.windows import WindowKind
from app.modules.school_questions import content as qc
from app.modules.school_questions.service import NotFound, SchoolQuestions
from app.modules.schools.service import Schools
from app.modules.tenancy.scopes import Level

router = APIRouter(prefix="/api/v1/questions", tags=["school questions"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
Clock = Annotated[Callable[[], datetime], Depends(get_clock)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]
At = Literal["nation", "region", "school"]


def get_questions(db: Db, schools: Annotated[Schools, Depends(get_schools)],
                  svc: Annotated[loop.LearningLoopService, Depends(get_loop)]) -> SchoolQuestions:
    return SchoolQuestions(db, schools, svc)


Svc = Annotated[SchoolQuestions, Depends(get_questions)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (NotFound, loop.NotFound, loop.Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except qc.Invalid as exc:
        raise HTTPException(422, {"error": exc.code, "message": str(exc), **exc.detail}) from exc
    except loop.Refused as exc:
        raise HTTPException(422, {"error": "refused", "message": str(exc)}) from exc


class QuestionIn(BaseModel):
    stem: str = Field(max_length=qc.MAX_STEM)
    options: list[str] = Field(default_factory=list, max_length=6)
    answers: list[str] = Field(max_length=6)
    language: Literal["ar", "en"]
    level: Literal["easy", "medium", "hard"] = "medium"
    use: Literal["practice", "check"] = "practice"
    passage: str | None = Field(default=None, max_length=qc.MAX_PASSAGE)
    explanation: str | None = Field(default=None, max_length=qc.MAX_EXPLANATION)
    hints: list[str] = Field(default_factory=list, max_length=qc.MAX_HINTS)
    standard_ids: list[UUID] = Field(max_length=qc.MAX_STANDARDS)

    def draft(self) -> qc.Draft:
        return qc.Draft(self.stem, tuple(self.options), tuple(self.answers), self.language,
                        self.level, self.use, self.passage, self.explanation, tuple(self.hints))


@router.get("/template.csv")
def template(who: Me) -> Response:
    del who
    return Response(qc.template(), media_type="text/csv; charset=utf-8", headers={
        "Content-Disposition": 'attachment; filename="rasikh-questions.csv"'})


@router.get("/classes/{class_id}/standards")
def class_counts(class_id: UUID, subject: Subject, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.for_class(svc.schools.actor(who.user), class_id, subject))


@router.get("/items/{question_id}")
def one(question_id: str, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.one(svc.schools.actor(who.user), question_id))


@router.put("/items/{question_id}")
def change(question_id: str, body: QuestionIn, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.change(svc.schools.actor(who.user), question_id, body.draft(),
                                    body.standard_ids))


@router.post("/items/{question_id}/submit")
def submit(question_id: str, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.submit(svc.schools.actor(who.user), question_id, clock()))


@router.delete("/items/{question_id}", status_code=204)
def retire(question_id: str, who: Me, svc: Svc, clock: Clock) -> None:
    _call(lambda: svc.retire(svc.schools.actor(who.user), question_id, clock()))


class ReviewIn(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=200)
    accept: bool
    note: str | None = Field(default=None, max_length=1000)


@router.post("/reviews")
def review(body: ReviewIn, who: Me, svc: Svc, clock: Clock) -> dict[str, int]:
    return {"changed": _call(lambda: svc.review(svc.schools.actor(who.user), body.ids,
                                                body.accept, body.note, clock()))}


@router.get("/{level}/{scope_id}")
def listing(level: At, scope_id: UUID, who: Me, svc: Svc, subject: Subject | None = None,
            grade: Annotated[int | None, Query(ge=0, le=12)] = None,
            status: Literal["draft", "in_review", "published", "retired"] | None = None
            ) -> dict[str, Any]:
    return _call(lambda: svc.listing(svc.schools.actor(who.user), Level[level.upper()], scope_id,
                                     subject=subject, grade=grade, status=status))


@router.post("/{level}/{scope_id}", status_code=201)
def write(level: At, scope_id: UUID, body: QuestionIn, who: Me, svc: Svc, key: IdemKey
          ) -> dict[str, Any]:
    return _call(lambda: svc.write(svc.schools.actor(who.user), Level[level.upper()], scope_id,
                                   body.draft(), body.standard_ids, key))


@router.get("/{level}/{scope_id}/standards")
def catalogue(level: At, scope_id: UUID, subject: Subject,
              grade: Annotated[int, Query(ge=0, le=12)], who: Me, svc: Svc
              ) -> list[dict[str, Any]]:
    return _call(lambda: svc.catalogue(svc.schools.actor(who.user), Level[level.upper()],
                                       scope_id, subject, grade))


@router.post("/{level}/{scope_id}/import")
async def import_file(level: At, scope_id: UUID, request: Request, who: Me, svc: Svc,
                      filename: Annotated[str, Query(min_length=1, max_length=200)],
                      use: Literal["practice", "check"] = "practice") -> dict[str, Any]:
    data = await request.body()
    return await run_in_threadpool(lambda: _call(lambda: svc.import_file(
        svc.schools.actor(who.user), Level[level.upper()], scope_id, filename, data, use)))


@router.get("/{level}/{scope_id}/export")
def export_file(level: At, scope_id: UUID, who: Me, svc: Svc) -> Response:
    data = _call(lambda: svc.export(svc.schools.actor(who.user), Level[level.upper()], scope_id))
    return Response(data, media_type="application/zip", headers={
        "Content-Disposition": 'attachment; filename="rasikh-questions-qti.zip"'})


class CheckIn(BaseModel):
    kind: Literal["diagnostic", "recheck", "check_in"] = "diagnostic"
    standard_ids: list[UUID] = Field(default_factory=list, max_length=10)
    per_standard: int = Field(default=2, ge=1, le=5)
    opens_at: datetime
    closes_at: datetime
    supervised: bool = True
    locked: bool = False
    repeat_of: UUID | None = None


@router.get("/{level}/{scope_id}/checks")
def checks(level: At, scope_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.checks(svc.schools.actor(who.user), Level[level.upper()], scope_id))


@router.post("/{level}/{scope_id}/checks", status_code=201)
def set_up_check(level: At, scope_id: UUID, body: CheckIn, who: Me, svc: Svc, key: IdemKey
                 ) -> dict[str, Any]:
    return _call(lambda: svc.set_up_check(
        svc.schools.actor(who.user), Level[level.upper()], scope_id, kind=WindowKind(body.kind),
        standard_ids=body.standard_ids, per_standard=body.per_standard, opens_at=body.opens_at,
        closes_at=body.closes_at, supervised=body.supervised, locked=body.locked,
        repeat_of=body.repeat_of, client_key=key))


@router.delete("/{level}/{scope_id}/checks/{window_id}", status_code=204)
def drop_check(level: At, scope_id: UUID, window_id: UUID, who: Me, svc: Svc, clock: Clock
               ) -> None:
    _call(lambda: svc.drop_check(svc.schools.actor(who.user), Level[level.upper()], scope_id,
                                 window_id, clock()))
