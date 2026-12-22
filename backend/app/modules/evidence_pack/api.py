"""HTTP API of B7: supervised in-class and oral checks (teachers), and the school evidence pack,
self-assessed levels, plan drafts and checklist (school leaders).

Anything the caller may not see answers 404 (invariant 7). The clock is the server's
(invariant 5). Recording and building take an Idempotency-Key (invariant 6). Nothing here sends
anything to the ministry: leaders download the pack and submit it themselves (LIC-8).
"""

import base64
import binascii
import csv
import io
from collections.abc import Callable
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.modules.evidence_pack import oral as oral_mod
from app.modules.evidence_pack import service as ev
from app.modules.evidence_pack.outcomes import Explained, Kind, Mode, Outcome
from app.modules.evidence_pack.ports import (
    SchoolsEvidenceDirectory,
    SchoolsPupilConsent,
    SqlStandardsLookup,
)
from app.modules.learning_loop.api import Clock, SchoolsDep
from app.modules.reports import service as rep
from app.modules.reports.api import get_reports
from app.modules.speech import engine as speech
from app.modules.standards.service import SqlStandardsService

router = APIRouter(prefix="/api/v1/evidence", tags=["evidence"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
IdemKey = Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=64)]
SchoolYear = Annotated[int, Query(ge=2020, le=2100)]
ReportsDep = Annotated[rep.ReportsService, Depends(get_reports)]


def get_evidence(db: Db, schools: SchoolsDep, reports: ReportsDep) -> ev.EvidenceService:
    return ev.EvidenceService(db, SchoolsEvidenceDirectory(schools), schools.store,
                              SchoolsPupilConsent(db), SqlStandardsLookup(SqlStandardsService(db)),
                              self_review=reports)


Svc = Annotated[ev.EvidenceService, Depends(get_evidence)]


def get_transcriber() -> speech.Transcriber:
    return speech.configured()


def get_oral(svc: Annotated[ev.EvidenceService, Depends(get_evidence)],
             transcriber: Annotated[speech.Transcriber, Depends(get_transcriber)]
             ) -> oral_mod.OralTranscripts:
    return oral_mod.OralTranscripts(svc, transcriber)


Oral = Annotated[oral_mod.OralTranscripts, Depends(get_oral)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (ev.NotFound, ev.Forbidden, rep.NotFound, rep.Forbidden) as exc:
        raise HTTPException(404, "Not found") from exc
    except (ev.Refused, rep.Refused) as exc:
        raise HTTPException(422, str(exc)) from exc


# ---- teachers -------------------------------------------------------------------------------

class ResultBody(BaseModel):
    pupil_id: UUID
    standard_id: UUID
    outcome: Outcome
    next_step: str | None = Field(default=None, max_length=280)
    note: str | None = Field(default=None, max_length=280)
    work_ref_kind: str | None = Field(default=None, max_length=32)
    work_ref_id: UUID | None = None
    explained: Explained | None = None


class CheckBody(BaseModel):
    kind: Kind
    mode: Mode
    conditions: Literal["closed", "open_book"] = "closed"
    title: str = Field(min_length=1, max_length=120)
    standard_ids: list[UUID] = Field(min_length=1, max_length=5)
    supervised: bool
    results: list[ResultBody] = Field(min_length=1, max_length=40 * 5)


@router.post("/classes/{class_id}/checks")
def record_check(class_id: UUID, body: CheckBody, who: Me, svc: Svc, clock: Clock,
                 key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.record_check(
        who.user.id, class_id, client_key=key, kind=body.kind, mode=body.mode,
        conditions=body.conditions, title=body.title, standard_ids=body.standard_ids,
        supervised=body.supervised,
        results=[ev.ResultIn(**r.model_dump()) for r in body.results], now=clock()))


@router.get("/classes/{class_id}")
def class_evidence(class_id: UUID, who: Me, svc: Svc,
                   subject: Annotated[str | None, Query(max_length=24)] = None
                   ) -> dict[str, Any]:
    return _call(lambda: svc.class_evidence(who.user.id, class_id, subject))


@router.get("/classes/{class_id}/standards")
def class_standards(class_id: UUID, who: Me, svc: Svc,
                    subject: Annotated[str, Query(max_length=24)] = "arabic"
                    ) -> list[dict[str, Any]]:
    return _call(lambda: svc.class_standards(who.user.id, class_id, subject))


@router.get("/checks/{check_id}")
def get_check(check_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.check(who.user.id, check_id))


class CorrectBody(BaseModel):
    outcome: Outcome
    next_step: str | None = Field(default=None, max_length=280)
    note: str | None = Field(default=None, max_length=280)
    explained: Explained | None = None


@router.put("/results/{result_id}")
def correct_result(result_id: UUID, body: CorrectBody, who: Me, svc: Svc, clock: Clock
                   ) -> dict[str, Any]:
    return _call(lambda: svc.correct_result(
        who.user.id, result_id, outcome=body.outcome, next_step=body.next_step,
        note=body.note, explained=body.explained, now=clock()))


class VoidBody(BaseModel):
    reason: str = Field(min_length=1, max_length=200)


@router.post("/checks/{check_id}/void")
def void_check(check_id: UUID, body: VoidBody, who: Me, svc: Svc, clock: Clock
               ) -> dict[str, Any]:
    return _call(lambda: svc.void_check(who.user.id, check_id, body.reason, clock()))


# ---- oral check transcripts (item 33): drafts from the server's speech engine, teacher-confirmed

class DraftBody(BaseModel):
    audio_base64: str = Field(min_length=8, max_length=(speech.MAX_AUDIO_BYTES * 4) // 3 + 8)
    language: Literal["ar", "en"]


class TranscriptBody(BaseModel):
    text: str = Field(min_length=1, max_length=oral_mod.TEXT_MAX)
    language: Literal["ar", "en"]
    engine: str = Field(min_length=1, max_length=64)  # "typed" or the engine that drafted it
    edited: bool


@router.get("/checks/{check_id}/transcripts")
def oral_transcripts(check_id: UUID, who: Me, oral: Oral) -> dict[str, Any]:
    return _call(lambda: oral.status(who.user.id, check_id))


@router.post("/checks/{check_id}/transcripts/{pupil_id}/draft")
def oral_draft(check_id: UUID, pupil_id: UUID, body: DraftBody, who: Me, oral: Oral
               ) -> dict[str, Any]:
    """Makes a draft and stores nothing but the access log, so a retry is harmless."""
    try:
        audio = base64.b64decode(body.audio_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(422, "not_audio") from exc
    return _call(lambda: oral.draft(who.user.id, check_id, pupil_id, audio=audio,
                                    language=body.language))


@router.put("/checks/{check_id}/transcripts/{pupil_id}")
def confirm_transcript(check_id: UUID, pupil_id: UUID, body: TranscriptBody, who: Me,
                       oral: Oral, clock: Clock) -> dict[str, Any]:
    return _call(lambda: oral.confirm(who.user.id, check_id, pupil_id, text=body.text,
                                      language=body.language, engine=body.engine,
                                      edited=body.edited, now=clock()))


@router.delete("/checks/{check_id}/transcripts/{pupil_id}", status_code=204)
def remove_transcript(check_id: UUID, pupil_id: UUID, who: Me, oral: Oral) -> Response:
    _call(lambda: oral.remove(who.user.id, check_id, pupil_id))
    return Response(status_code=204)


# ---- school leaders -------------------------------------------------------------------------

@router.post("/orgs/{org_id}/packs")
def build_pack(org_id: UUID, school_year: SchoolYear, who: Me, svc: Svc, clock: Clock,
               key: IdemKey) -> dict[str, Any]:
    return _call(lambda: svc.build_pack(who.user.id, org_id, school_year, client_key=key,
                                        now=clock()))


@router.get("/orgs/{org_id}/packs")
def list_packs(org_id: UUID, school_year: SchoolYear, who: Me, svc: Svc
               ) -> list[dict[str, Any]]:
    return _call(lambda: svc.packs(who.user.id, org_id, school_year))


@router.get("/packs/{pack_id}")
def get_pack(pack_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.pack(who.user.id, pack_id))


@router.get("/packs/{pack_id}/csv")
def pack_csv(pack_id: UUID, who: Me, svc: Svc) -> Response:
    rows = _call(lambda: svc.pack_csv(who.user.id, pack_id))
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    # A byte-order mark so spreadsheet programs read the Arabic correctly.
    return Response("﻿" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition":
                             f'attachment; filename="rasikh-evidence-pack-{pack_id}.csv"'})


@router.post("/packs/{pack_id}/withdraw")
def withdraw_pack(pack_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.withdraw_pack(who.user.id, pack_id, clock()))


@router.get("/orgs/{org_id}/entries")
def school_entries(org_id: UUID, school_year: SchoolYear, who: Me, svc: Svc
                   ) -> dict[str, Any]:
    return _call(lambda: svc.school_entries(who.user.id, org_id, school_year))


class EntryBody(BaseModel):
    school_year: int = Field(ge=2020, le=2100)
    level: int | None = Field(default=None, ge=1, le=4)
    status: Literal["in_place", "in_progress", "not_started", "not_applicable"] | None = None
    text: str | None = Field(default=None, max_length=4000)
    revision: int = Field(ge=0, le=30_000)


@router.put("/orgs/{org_id}/entries/{kind}/{code}")
def save_entry(org_id: UUID, kind: Literal["criterion_level", "plan_section", "checklist"],
               code: Annotated[str, Field(max_length=16)], body: EntryBody, who: Me, svc: Svc,
               clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.save_entry(
        who.user.id, org_id, body.school_year, kind=kind, code=code, level=body.level,
        status=body.status, text=body.text, revision=body.revision, now=clock()))


@router.get("/orgs/{org_id}/tracker")
def readiness_tracker(org_id: UUID, school_year: SchoolYear, who: Me, svc: Svc, clock: Clock
                      ) -> dict[str, Any]:
    """Live rating-readiness tracker against the 16 national identity criteria."""
    return _call(lambda: svc.readiness_tracker(who.user.id, org_id, school_year, clock()))
