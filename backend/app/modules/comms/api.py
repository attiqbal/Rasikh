"""HTTP API of families and messages (Rasikh 2031, B5): notifications, notices, logged
parent-teacher messages, the weekly family message, the KG-6 portfolio and the parent's
one-tap week summary.

Anything the caller may not see answers 404 (invariant 7). The clock is the server's
(invariant 5). Creating calls take an Idempotency-Key (invariant 6). Scheduled runs (deliver
notifications, send approved weekly messages) are jobs, not endpoints.
"""

from collections.abc import Callable
from datetime import date, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import Principal, check_origin, current_principal, get_db
from app.config import Settings, get_settings
from app.modules.ai_gateway.provider import AIProvider, build_provider
from app.modules.comms import notifier as nmod
from app.modules.comms import service as cs
from app.modules.comms import survey as sv
from app.modules.comms.family import family_week
from app.modules.comms.models import (
    MESSAGE_MAX,
    NOTICE_BODY_MAX,
    NOTICE_TITLE_MAX,
    TOPIC_MAX,
    WEEKLY_FIELD_MAX,
)
from app.modules.comms.ports import LoopWeeklyFacts, SchoolsCommsDirectory
from app.modules.contracts import files
from app.modules.learning_loop.api import Clock, IdemKey, SchoolsDep, get_loop
from app.modules.learning_loop.service import LearningLoopService
from app.modules.portfolio import service as ps
from app.modules.portfolio.models import CAPTION_MAX, COMMENT_MAX, FAMILY_NOTE_MAX
from app.modules.schools.service import Schools
from app.modules.standards.service import SqlStandardsService
from app.modules.standards.subjects import LoopSubject

router = APIRouter(prefix="/api/v1/family", tags=["families and messages"],
                   dependencies=[Depends(check_origin)])

Me = Annotated[Principal, Depends(current_principal)]
Db = Annotated[Session, Depends(get_db)]
LoopDep = Annotated[LearningLoopService, Depends(get_loop)]


def get_provider(settings: Annotated[Settings, Depends(get_settings)]) -> AIProvider | None:
    """Teacher-facing drafting AI. The canned stub is only for development."""
    if settings.ai_provider == "stub" and settings.env != "development":
        return None
    return build_provider(settings.ai_provider, settings.ai_api_key, settings.ai_model,
                          settings.ai_timeout_s)


def get_comms(db: Db, schools: SchoolsDep, lp: LoopDep,
              provider: Annotated[AIProvider | None, Depends(get_provider)]) -> cs.CommsService:
    return cs.CommsService(db, SchoolsCommsDirectory(schools), schools.store,
                           LoopWeeklyFacts(lp, SqlStandardsService(db)), provider)


def get_portfolio(db: Db, schools: SchoolsDep) -> ps.PortfolioService:
    return ps.PortfolioService(db, SchoolsCommsDirectory(schools), schools.store)


Svc = Annotated[cs.CommsService, Depends(get_comms)]
Port = Annotated[ps.PortfolioService, Depends(get_portfolio)]


def _call[T](fn: Callable[[], T]) -> T:
    try:
        return fn()
    except (cs.NotFound, cs.Forbidden, ps.NotFound, ps.Forbidden, LookupError,
            PermissionError) as exc:
        raise HTTPException(404, "Not found") from exc
    except (cs.Refused, ps.Refused, sv.Refused, nmod.NotifyRefused) as exc:
        raise HTTPException(422, str(exc)) from exc


def _pupil(who: Principal, schools: Schools) -> UUID:
    p = schools.pupil_of(who.user.id)
    if p is None:
        raise HTTPException(404, "Not found")
    return p.id


# ---- notifications (everyone) ---------------------------------------------------------------

@router.get("/notifications")
def my_notifications(who: Me, db: Db, clock: Clock) -> dict[str, Any]:
    n = nmod.SqlNotifier(db, clock=clock)
    return {"unread": n.unread(who.user.id), "items": n.inbox(who.user.id)}


@router.post("/notifications/{notification_id}/read", status_code=204)
def read_notification(notification_id: UUID, who: Me, db: Db, clock: Clock) -> None:
    _call(lambda: nmod.SqlNotifier(db, clock=clock).mark_read(who.user.id, notification_id))


# ---- notices --------------------------------------------------------------------------------

class NoticeIn(BaseModel):
    organisation_id: UUID
    class_id: UUID | None = None
    audience: Literal["families", "parents", "pupils", "staff"]
    title_ar: str | None = Field(default=None, max_length=NOTICE_TITLE_MAX)
    body_ar: str | None = Field(default=None, max_length=NOTICE_BODY_MAX)
    title_en: str | None = Field(default=None, max_length=NOTICE_TITLE_MAX)
    body_en: str | None = Field(default=None, max_length=NOTICE_BODY_MAX)
    needs_ack: bool = False
    urgent: bool = False


@router.post("/notices", status_code=201)
def publish_notice(body: NoticeIn, who: Me, svc: Svc, key: IdemKey,
                   clock: Clock) -> dict[str, Any]:
    n = _call(lambda: svc.publish_notice(
        who.user.id, body.organisation_id, class_id=body.class_id, audience=body.audience,
        title_ar=body.title_ar, body_ar=body.body_ar, title_en=body.title_en,
        body_en=body.body_en, needs_ack=body.needs_ack, urgent=body.urgent, client_key=key,
        now=clock()))
    return cs.notice_json(n)


@router.get("/schools/{organisation_id}/notices")
def staff_notices(organisation_id: UUID, who: Me, svc: Svc, clock: Clock) -> list[dict[str, Any]]:
    return _call(lambda: svc.notices_for_staff(who.user.id, organisation_id, clock()))


@router.get("/notices/{notice_id}/reach")
def notice_reach(notice_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    return _call(lambda: svc.notice_reach(who.user.id, notice_id))


@router.post("/notices/{notice_id}/withdraw")
def withdraw_notice(notice_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return cs.notice_json(_call(lambda: svc.withdraw_notice(who.user.id, notice_id, clock())))


class OpenIn(BaseModel):
    acknowledge: bool = False
    pupil_id: UUID | None = None  # parents: the child the notice is about


@router.post("/notices/{notice_id}/open")
def open_notice(notice_id: UUID, body: OpenIn, who: Me, svc: Svc, schools: SchoolsDep,
                clock: Clock) -> dict[str, Any]:
    # A pupil opens a notice as themselves, whatever the request names. Anyone else may name a
    # pupil only if they are that pupil's parent: otherwise naming a pupil of another school
    # would show that school's notice (found in the 26 Dec 2026 audit).
    own = schools.pupil_of(who.user.id)
    pupil = own.id if own is not None else body.pupil_id
    if own is None and pupil is not None and not svc.directory.is_parent_of(who.user.id, pupil):
        raise HTTPException(404, "Not found")
    return _call(lambda: svc.open_notice(who.user.id, notice_id, acknowledge=body.acknowledge,
                                         now=clock(), pupil_id=pupil))


@router.get("/me/notices")
def pupil_notices(who: Me, svc: Svc, schools: SchoolsDep, clock: Clock) -> list[dict[str, Any]]:
    pupil = _pupil(who, schools)
    return _call(lambda: svc.notices_for_pupil(pupil, who.user.id, clock()))


# ---- parent: one child ----------------------------------------------------------------------

@router.get("/children/{pupil_id}/week")
def child_week(pupil_id: UUID, who: Me, svc: Svc, port: Port, clock: Clock) -> dict[str, Any]:
    """The one-tap "how is my child doing this week" summary."""
    return _call(lambda: family_week(svc, port, who.user.id, pupil_id, clock()))


@router.get("/children/{pupil_id}/notices")
def child_notices(pupil_id: UUID, who: Me, svc: Svc, clock: Clock) -> list[dict[str, Any]]:
    return _call(lambda: svc.notices_for_parent(who.user.id, pupil_id, clock()))


@router.get("/children/{pupil_id}/weekly")
def child_weekly(pupil_id: UUID, who: Me, svc: Svc, clock: Clock) -> list[dict[str, Any]]:
    return _call(lambda: svc.weekly_for_parent(who.user.id, pupil_id, clock()))


@router.post("/weekly/{message_id}/open")
def open_weekly(message_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.open_weekly(who.user.id, message_id, clock()))


@router.get("/children/{pupil_id}/contacts")
def child_contacts(pupil_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    ids = _call(lambda: svc.contacts(who.user.id, pupil_id))
    labels = svc.directory.staff_labels(ids)
    return [{"staff_id": str(i), "label": labels.get(i)} for i in ids]


@router.get("/children/{pupil_id}/portfolio")
def child_portfolio(pupil_id: UUID, who: Me, port: Port) -> dict[str, Any]:
    return _call(lambda: port.for_family(who.user.id, pupil_id))


class ConsentIn(BaseModel):
    give: bool


@router.post("/children/{pupil_id}/media-consent")
def media_consent(pupil_id: UUID, body: ConsentIn, who: Me, port: Port,
                  clock: Clock) -> dict[str, str]:
    return {"media_consent": _call(lambda: port.set_media_consent(who.user.id, pupil_id,
                                                                  body.give, clock()))}


class FamilyNoteIn(BaseModel):
    body: str = Field(min_length=1, max_length=FAMILY_NOTE_MAX)


@router.post("/portfolio/{item_id}/notes", status_code=201)
def family_note(item_id: UUID, body: FamilyNoteIn, who: Me, port: Port, key: IdemKey,
                clock: Clock) -> dict[str, str]:
    n = _call(lambda: port.add_family_note(who.user.id, item_id, body.body, key, clock()))
    return {"id": str(n.id)}


# ---- threads (parents and staff) ------------------------------------------------------------

class ThreadIn(BaseModel):
    pupil_id: UUID
    other_id: UUID  # the member of staff (parent writing) or the parent (staff writing)
    topic: str = Field(min_length=1, max_length=TOPIC_MAX)
    body: str = Field(min_length=1, max_length=MESSAGE_MAX)


@router.post("/threads", status_code=201)
def start_thread(body: ThreadIn, who: Me, svc: Svc, key: IdemKey,
                 clock: Clock) -> dict[str, Any]:
    now = clock()
    t = _call(lambda: svc.start_thread(who.user.id, body.pupil_id, other_id=body.other_id,
                                       topic=body.topic, body=body.body, client_key=key,
                                       now=now))
    return _call(lambda: svc.open_thread(who.user.id, t.id, now))


@router.get("/threads")
def my_threads(who: Me, svc: Svc, clock: Clock) -> list[dict[str, Any]]:
    return svc.my_threads(who.user.id, clock())


@router.get("/threads/{thread_id}")
def open_thread(thread_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return _call(lambda: svc.open_thread(who.user.id, thread_id, clock()))


class MessageIn(BaseModel):
    body: str = Field(default="", max_length=MESSAGE_MAX)
    voice_file_id: UUID | None = None
    translation: str | None = Field(default=None, max_length=MESSAGE_MAX)


@router.post("/threads/{thread_id}/messages", status_code=201)
def send_message(thread_id: UUID, body: MessageIn, who: Me, svc: Svc, key: IdemKey,
                 clock: Clock) -> dict[str, Any]:
    now = clock()
    m = _call(lambda: svc.send_message(who.user.id, thread_id, body.body, client_key=key,
                                       now=now, voice_file_id=body.voice_file_id,
                                       translation=body.translation))
    return cs.message_json(m, who.user.id, now)


ContentType = Annotated[str, Header(alias="Content-Type", max_length=100)]


async def _body(request: Request, limit: int) -> bytes:
    """Uploads are the raw request body with the file's own Content-Type (no multipart)."""
    data = b""
    async for chunk in request.stream():
        data += chunk
        if len(data) > limit:
            raise HTTPException(413, "File too large")
    return data


@router.post("/threads/{thread_id}/voice", status_code=201)
async def upload_voice(thread_id: UUID, request: Request, who: Me, svc: Svc,
                       content_type: ContentType) -> dict[str, str]:
    data = await _body(request, cs.VOICE_MAX_BYTES)
    f = _call(lambda: svc.upload_voice(who.user.id, thread_id,
                                       content_type=content_type.split(";")[0].strip(),
                                       data=data))
    return {"voice_file_id": str(f.id)}


@router.get("/messages/{message_id}/voice")
def voice_url(message_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, str]:
    return {"url": _call(lambda: svc.voice_url(who.user.id, message_id, clock()))}


class DraftIn(BaseModel):
    text: str = Field(min_length=1, max_length=MESSAGE_MAX)


@router.post("/threads/{thread_id}/translation-draft")
def translation_draft(thread_id: UUID, body: DraftIn, who: Me, svc: Svc) -> dict[str, str]:
    return _call(lambda: svc.draft_translation(who.user.id, thread_id, body.text))


@router.post("/messages/{message_id}/translate")
def translate_message(message_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    now = clock()
    return cs.message_json(_call(lambda: svc.translate_for_reader(who.user.id, message_id, now)),
                           who.user.id, now)


@router.post("/messages/{message_id}/report", status_code=204)
def report_message(message_id: UUID, who: Me, svc: Svc, clock: Clock) -> None:
    _call(lambda: svc.report_message(who.user.id, message_id, clock()))


@router.post("/threads/{thread_id}/close")
def close_thread(thread_id: UUID, who: Me, svc: Svc, clock: Clock) -> dict[str, Any]:
    return cs.thread_json(_call(lambda: svc.close_thread(who.user.id, thread_id, clock())))


@router.get("/schools/{organisation_id}/threads")
def school_threads(organisation_id: UUID, who: Me, svc: Svc) -> list[dict[str, Any]]:
    return _call(lambda: svc.school_threads(who.user.id, organisation_id))


# ---- staff: the weekly family message -------------------------------------------------------

Subject = LoopSubject


@router.post("/classes/{class_id}/weekly/build")
def build_week(class_id: UUID, who: Me, svc: Svc, clock: Clock,
               subject: Subject = "arabic") -> dict[str, Any]:
    now = clock()
    _call(lambda: svc.build_week(who.user.id, class_id, subject, now))
    return _call(lambda: svc.class_week(who.user.id, class_id, subject, now))


@router.get("/classes/{class_id}/weekly")
def class_week(class_id: UUID, who: Me, svc: Svc, clock: Clock,
               subject: Subject = "arabic") -> dict[str, Any]:
    return _call(lambda: svc.class_week(who.user.id, class_id, subject, clock()))


class WeeklyEditIn(BaseModel):
    worked_on: list[UUID] = Field(max_length=10)
    next_steps: list[UUID] = Field(max_length=10)
    tip_key: str | None = Field(default=None, max_length=48)
    note: str | None = Field(default=None, max_length=WEEKLY_FIELD_MAX)
    note_other: str | None = Field(default=None, max_length=WEEKLY_FIELD_MAX)


@router.put("/weekly/{message_id}")
def edit_weekly(message_id: UUID, body: WeeklyEditIn, who: Me, svc: Svc) -> dict[str, Any]:
    m = _call(lambda: svc.edit_weekly(who.user.id, message_id, worked_on=body.worked_on,
                                      next_steps=body.next_steps, tip_key=body.tip_key,
                                      note=body.note, note_other=body.note_other))
    return cs.weekly_json(m, svc.labels_for([m]))


@router.post("/weekly/{message_id}/translation-draft")
def weekly_translation(message_id: UUID, who: Me, svc: Svc) -> dict[str, Any]:
    m = _call(lambda: svc.draft_weekly_translation(who.user.id, message_id))
    return cs.weekly_json(m, svc.labels_for([m]))


class ApproveIn(BaseModel):
    message_ids: list[UUID] = Field(min_length=1, max_length=60)


@router.post("/classes/{class_id}/weekly/approve")
def approve_weekly(class_id: UUID, body: ApproveIn, who: Me, svc: Svc,
                   clock: Clock) -> dict[str, int]:
    return {"approved": _call(lambda: svc.approve_weekly(who.user.id, class_id,
                                                          body.message_ids, clock()))}


class SkipIn(BaseModel):
    reason: Literal["teacher_choice", "absent_week", "spoke_in_person", "no_family_linked"]


@router.post("/weekly/{message_id}/skip")
def skip_weekly(message_id: UUID, body: SkipIn, who: Me, svc: Svc) -> dict[str, Any]:
    m = _call(lambda: svc.skip_weekly(who.user.id, message_id, body.reason))
    return cs.weekly_json(m, svc.labels_for([m]))


@router.get("/classes/{class_id}/weekly/reach")
def weekly_reach(class_id: UUID, who: Me, svc: Svc, clock: Clock,
                 week: date | None = None) -> dict[str, Any]:
    return _call(lambda: svc.reach(who.user.id, class_id, week, clock()))


# ---- staff and pupils: the portfolio --------------------------------------------------------

Kind = Literal["photo", "audio", "video", "document", "note"]


@router.post("/classes/{class_id}/pupils/{pupil_id}/portfolio/files", status_code=201)
async def upload_portfolio_file(class_id: UUID, pupil_id: UUID, kind: Kind, request: Request,
                                who: Me, port: Port,
                                content_type: ContentType) -> dict[str, str]:
    data = await _body(request, files.MAX_BYTES)
    f = _call(lambda: port.upload(who.user.id, class_id, pupil_id, kind=kind, filename=kind,
                                  content_type=content_type.split(";")[0].strip(), data=data))
    return {"file_id": str(f.id)}


class ItemIn(BaseModel):
    kind: Kind
    area: Literal["learning", "activity", "sport", "community_service", "arts"] = "learning"
    file_id: UUID | None = None
    caption: str | None = Field(default=None, max_length=CAPTION_MAX)
    caption_language: Literal["ar", "en"] | None = None
    standard_ids: list[UUID] = Field(default_factory=list, max_length=5)
    share_with_family: bool = True


@router.post("/classes/{class_id}/pupils/{pupil_id}/portfolio", status_code=201)
def add_item(class_id: UUID, pupil_id: UUID, body: ItemIn, who: Me, port: Port,
             key: IdemKey, clock: Clock) -> dict[str, str]:
    it = _call(lambda: port.add_item(
        who.user.id, class_id, pupil_id, kind=body.kind, file_id=body.file_id,
        caption=body.caption, caption_language=body.caption_language,
        standard_ids=body.standard_ids, share_with_family=body.share_with_family,
        client_key=key, now=clock(), area=body.area))
    return {"id": str(it.id), "status": it.status}


@router.get("/classes/{class_id}/pupils/{pupil_id}/portfolio")
def staff_portfolio(class_id: UUID, pupil_id: UUID, who: Me, port: Port) -> dict[str, Any]:
    return _call(lambda: port.for_staff(who.user.id, class_id, pupil_id))


@router.get("/classes/{class_id}/portfolio/pending")
def pending_items(class_id: UUID, who: Me, port: Port) -> list[dict[str, Any]]:
    return _call(lambda: port.pending(who.user.id, class_id))


class ReviewIn(BaseModel):
    publish: bool
    teacher_comment: str | None = Field(default=None, max_length=COMMENT_MAX)


@router.post("/portfolio/{item_id}/review")
def review_item(item_id: UUID, body: ReviewIn, who: Me, port: Port,
                clock: Clock) -> dict[str, str]:
    it = _call(lambda: port.review(who.user.id, item_id, publish=body.publish,
                                   teacher_comment=body.teacher_comment, now=clock()))
    return {"id": str(it.id), "status": it.status}


@router.get("/me/classes/{class_id}/portfolio")
def my_portfolio(class_id: UUID, who: Me, port: Port, schools: SchoolsDep) -> dict[str, Any]:
    pupil = _pupil(who, schools)
    return _call(lambda: port.for_pupil(pupil, class_id))


@router.post("/me/classes/{class_id}/portfolio/files", status_code=201)
async def pupil_upload(class_id: UUID, kind: Kind, request: Request, who: Me, port: Port,
                       schools: SchoolsDep, content_type: ContentType) -> dict[str, str]:
    pupil = _pupil(who, schools)
    data = await _body(request, files.MAX_BYTES)
    f = _call(lambda: port.upload(who.user.id, class_id, pupil, kind=kind, filename=kind,
                                  content_type=content_type.split(";")[0].strip(), data=data,
                                  as_pupil=True))
    return {"file_id": str(f.id)}


@router.post("/me/classes/{class_id}/portfolio", status_code=201)
def pupil_add(class_id: UUID, body: ItemIn, who: Me, port: Port, schools: SchoolsDep,
              key: IdemKey, clock: Clock) -> dict[str, str]:
    pupil = _pupil(who, schools)
    it = _call(lambda: port.add_item(
        who.user.id, class_id, pupil, kind=body.kind, file_id=body.file_id,
        caption=body.caption, caption_language=body.caption_language,
        standard_ids=body.standard_ids, share_with_family=body.share_with_family,
        client_key=key, now=clock(), as_pupil=True, area=body.area))
    return {"id": str(it.id), "status": it.status}



# ---- anonymous surveys (rating criteria 4.2 and 4.4) -------------------------------------------

def get_surveys(db: Db, schools: SchoolsDep) -> sv.SurveyService:
    return sv.SurveyService(db, SchoolsCommsDirectory(schools), schools.store)


Surveys = Annotated[sv.SurveyService, Depends(get_surveys)]


class SurveyIn(BaseModel):
    audience: Literal["pupils", "parents"]
    opens_at: datetime
    closes_at: datetime


@router.post("/schools/{organisation_id}/surveys", status_code=201)
def open_survey(organisation_id: UUID, body: SurveyIn, who: Me, svc: Surveys,
                key: IdemKey) -> dict[str, Any]:
    s = _call(lambda: svc.open_survey(who.user.id, organisation_id, audience=body.audience,
                                      opens_at=body.opens_at, closes_at=body.closes_at,
                                      client_key=key))
    return sv.survey_json(s)


@router.get("/schools/{organisation_id}/surveys")
def survey_results(organisation_id: UUID, who: Me, svc: Surveys) -> list[dict[str, Any]]:
    return _call(lambda: svc.results(who.user.id, organisation_id))


@router.get("/me/surveys")
def my_surveys(who: Me, svc: Surveys, schools: SchoolsDep,
               clock: Clock) -> list[dict[str, Any]]:
    now = clock()
    p = schools.pupil_of(who.user.id)
    if p is not None:
        return svc.for_pupil(who.user.id, p.id, p.organisation_id, p.grade, now)
    orgs = [c.organisation_id for c in schools.children_of(who.user.id)]
    return svc.for_parent(who.user.id, orgs, now)


class AnswersIn(BaseModel):
    answers: dict[str, int] = Field(min_length=1, max_length=10)


@router.post("/me/surveys/{survey_id}/answers")
def answer_survey(survey_id: UUID, body: AnswersIn, who: Me, svc: Surveys,
                  schools: SchoolsDep, clock: Clock) -> dict[str, bool]:
    now = clock()
    p = schools.pupil_of(who.user.id)
    if p is not None:
        if not svc.pupil_may_answer(p.id, p.organisation_id, p.grade):
            raise HTTPException(404, "Not found")
        orgs, audience = [p.organisation_id], "pupils"
    else:
        orgs, audience = [c.organisation_id for c in schools.children_of(who.user.id)], "parents"
    for org in dict.fromkeys(orgs):
        try:
            return {"recorded": svc.answer(who.user.id, survey_id, body.answers, org=org,
                                           audience=audience, now=now)}
        except sv.NotFound:
            continue
        except sv.Refused as e:
            raise HTTPException(422, str(e)) from e
    raise HTTPException(404, "Not found")


class SurveyConsentIn(BaseModel):
    give: bool


@router.get("/children/{pupil_id}/survey-consent")
def survey_consent_state(pupil_id: UUID, who: Me, svc: Surveys,
                         schools: SchoolsDep) -> dict[str, Any]:
    """Whether this child needs a parent's agreement to answer surveys, and what was said."""
    child = next((c for c in schools.children_of(who.user.id) if c.id == pupil_id), None)
    if child is None:
        raise HTTPException(404, "Not found")
    return {"needed": svc.enabled(child.organisation_id) and child.grade <= sv.UNDER_13_MAX_GRADE,
            "consent": svc.consent(pupil_id)}


@router.post("/children/{pupil_id}/survey-consent")
def survey_consent(pupil_id: UUID, body: SurveyConsentIn, who: Me, svc: Surveys,
                   schools: SchoolsDep, clock: Clock) -> dict[str, str]:
    child = next((c for c in schools.children_of(who.user.id) if c.id == pupil_id), None)
    if child is None:
        raise HTTPException(404, "Not found")
    return {"consent": svc.set_consent(who.user.id, pupil_id, child.organisation_id, body.give,
                                       clock())}
