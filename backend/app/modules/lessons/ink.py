"""Handwriting in lessons (B2 follow-up to B12's ink format, migration r0027).

Three uses, one stroke format (web/lib/ink.ts, `rasikh.ink/v1`):

- **Worksheets.** A pupil writes on a section of a lesson released to their class. Their ink is
  saved on the server (Doha file store), so it follows them to another device, and their
  teacher can look at it. Saving again replaces the page; old strokes are not kept.
- **Live slide annotation.** While presenting a lesson to the class, the teacher marks the
  section on screen with the pen. Pupils following the lesson see the marks a moment later
  (their screen asks only for what changed since `seq`).
- **Letter formation (KG to Grade 3 by default).** A young pupil traces a letter; their latest
  try per letter is kept so the teacher can watch formation over time. The guidance a child
  sees is worked out on the device and never stored.

None of this is marked or reported evidence (ADR 0003): it is classwork and practice. A
teacher looking at a pupil's handwriting is written to the pupil's access log ("who saw this").
"""

import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts import files as cfiles
from app.modules.contracts.privacy import log_access
from app.modules.lessons.models import ClassPlan, LiveInk, PupilInk
from app.modules.lessons.service import LessonsService
from app.modules.library.access import NotFound, Refused
from app.modules.tenancy.query import scoped

INK_FORMAT = "rasikh.ink/v1"
INK_TYPE = "application/vnd.rasikh.ink+json"
PUPIL_INK_MAX_BYTES = 400_000
LIVE_INK_MAX_BYTES = 200_000
MAX_STROKES = 4000
LETTER_CODE = re.compile(r"^(ar-(0[1-9]|1\d|2[0-8])|en-[a-z])$")
LETTER_MAX_GRADE_KEY = "lessons.letter_formation_max_grade"


def _checked(ink: dict[str, Any], limit: int) -> tuple[bytes, int]:
    """The ink as stored bytes and its count of strokes still showing; Refused if it is not a
    B12 ink document or is too big."""
    if not isinstance(ink, dict) or ink.get("format") != INK_FORMAT:
        raise Refused(f"ink must be a {INK_FORMAT} document")
    strokes, erased = ink.get("strokes"), ink.get("erased", [])
    if not isinstance(strokes, list) or not isinstance(erased, list):
        raise Refused("ink has no strokes list")
    if len(strokes) > MAX_STROKES:
        raise Refused("too many strokes on one page; start a new page")
    data = json.dumps(ink, ensure_ascii=False, separators=(",", ":")).encode()
    if len(data) > limit:
        raise Refused("this page of ink is too large; start a new page")
    gone = {str(e) for e in erased}
    showing = sum(1 for s in strokes if isinstance(s, dict) and str(s.get("id")) not in gone)
    return data, showing


def _section(svc: LessonsService, p: ClassPlan, code: str) -> str:
    v = svc._version_by_id(p.version_id)
    if code not in {str(s.get("code")) for s in v.sections}:
        raise NotFound("section")
    return code


@dataclass
class LessonInkService:
    lessons: LessonsService

    @property
    def db(self) -> Session:
        return self.lessons.db

    # ---- storing a pupil's page --------------------------------------------------------------

    def _store(self, row: PupilInk | None, *, org: UUID, class_id: UUID, pupil_id: UUID,
               user_id: UUID, kind: str, plan_id: UUID | None, ref: str, data: bytes,
               strokes: int, now: datetime) -> PupilInk:
        store = cfiles.file_store(self.db)
        try:
            stored = store.put(organisation_id=org, owner_id=user_id, filename=f"{kind}-ink",
                               content_type=INK_TYPE, data=data, scope=cfiles.FileScope.PRIVATE,
                               purpose=f"b2.{kind}_ink", pupil_id=pupil_id,
                               replaces=row.file_id if row else None)
        except cfiles.FileError as exc:
            raise Refused(str(exc)) from exc
        if row is None:
            row = PupilInk(organisation_id=org, class_id=class_id, pupil_id=pupil_id, kind=kind,
                           plan_id=plan_id, ref=ref, file_id=stored.id, strokes=strokes,
                           tries=1, updated_at=now)
            self.db.add(row)
        else:
            store.delete(row.file_id, organisation_id=org, actor_id=None)
            row.file_id, row.strokes, row.updated_at = stored.id, strokes, now
            if kind == "letter":
                row.tries += 1
        self.db.flush()
        return row

    def _read(self, row: PupilInk) -> dict[str, Any]:
        raw = cfiles.file_store(self.db).read(row.file_id, organisation_id=row.organisation_id)
        return {"ref": row.ref, "strokes": row.strokes, "tries": row.tries,
                "updated_at": row.updated_at.isoformat(), "ink": json.loads(raw)}

    @staticmethod
    def _summary(row: PupilInk) -> dict[str, Any]:
        return {"pupil_id": str(row.pupil_id), "ref": row.ref, "strokes": row.strokes,
                "tries": row.tries, "updated_at": row.updated_at.isoformat()}

    # ---- worksheets ------------------------------------------------------------------------

    def _worksheet(self, pupil_id: UUID, plan_id: UUID, ref: str) -> PupilInk | None:
        return self.db.scalar(select(PupilInk).where(
            PupilInk.kind == "worksheet", PupilInk.pupil_id == pupil_id,
            PupilInk.plan_id == plan_id, PupilInk.ref == ref))

    def save_worksheet(self, pupil_id: UUID, user_id: UUID, class_id: UUID, plan_id: UUID,
                       section: str, ink: dict[str, Any], *, today: date,
                       now: datetime) -> dict[str, Any]:
        """Save (replace) the pupil's ink on one section. Idempotent: the same page twice
        leaves the same page."""
        p = self.lessons._pupil_plan(pupil_id, class_id, plan_id, today)
        ref = _section(self.lessons, p, section)
        data, strokes = _checked(ink, PUPIL_INK_MAX_BYTES)
        row = self._store(self._worksheet(pupil_id, plan_id, ref), org=p.organisation_id,
                          class_id=class_id, pupil_id=pupil_id, user_id=user_id,
                          kind="worksheet", plan_id=plan_id, ref=ref, data=data,
                          strokes=strokes, now=now)
        return self._summary(row)

    def my_worksheets(self, pupil_id: UUID, class_id: UUID, plan_id: UUID,
                      today: date) -> list[dict[str, Any]]:
        self.lessons._pupil_plan(pupil_id, class_id, plan_id, today)
        rows = self.db.scalars(select(PupilInk).where(
            PupilInk.kind == "worksheet", PupilInk.pupil_id == pupil_id,
            PupilInk.plan_id == plan_id).order_by(PupilInk.ref))
        return [self._summary(r) for r in rows]

    def my_worksheet(self, pupil_id: UUID, class_id: UUID, plan_id: UUID, section: str,
                     today: date) -> dict[str, Any]:
        self.lessons._pupil_plan(pupil_id, class_id, plan_id, today)
        row = self._worksheet(pupil_id, plan_id, section)
        if row is None:
            raise NotFound("worksheet")
        return self._read(row)

    def class_worksheets(self, actor_id: UUID, class_id: UUID,
                         plan_id: UUID) -> list[dict[str, Any]]:
        p = self.lessons._plan_for_staff(actor_id, class_id, plan_id)
        rows = list(self.db.scalars(scoped(select(PupilInk), PupilInk.organisation_id,
                                           {p.organisation_id}).where(
            PupilInk.kind == "worksheet", PupilInk.plan_id == plan_id)
            .order_by(PupilInk.pupil_id, PupilInk.ref)))
        return [self._summary(r) for r in rows]

    def pupil_worksheet(self, actor_id: UUID, class_id: UUID, plan_id: UUID, pupil_id: UUID,
                        section: str) -> dict[str, Any]:
        p = self.lessons._plan_for_staff(actor_id, class_id, plan_id)
        row = self._worksheet(pupil_id, plan_id, section)
        if row is None or row.organisation_id != p.organisation_id:
            raise NotFound("worksheet")
        log_access(self.db, viewer_id=actor_id, pupil_ids=[pupil_id], what="b2.pupil_ink",
                   organisation_id=p.organisation_id, object_id=row.file_id)
        return self._read(row)

    # ---- letter formation ------------------------------------------------------------------

    def _letters_class(self, class_id: UUID) -> Any:
        c = self.lessons.access.school_class(class_id)
        top = self.lessons.directory.class_setting(LETTER_MAX_GRADE_KEY, class_id)
        if not isinstance(top, int) or isinstance(top, bool) or c.grade > top:
            raise NotFound("letter practice")
        return c

    def _letter(self, pupil_id: UUID, class_id: UUID, code: str) -> PupilInk | None:
        return self.db.scalar(select(PupilInk).where(
            PupilInk.kind == "letter", PupilInk.pupil_id == pupil_id,
            PupilInk.class_id == class_id, PupilInk.ref == code))

    @staticmethod
    def _code(code: str) -> str:
        if not LETTER_CODE.match(code):
            raise NotFound("letter")
        return code

    def letters_open(self, pupil_id: UUID, class_id: UUID) -> bool:
        self.lessons.access.require_pupil(pupil_id, class_id)
        try:
            self._letters_class(class_id)
        except NotFound:
            return False
        return True

    def save_letter(self, pupil_id: UUID, user_id: UUID, class_id: UUID, code: str,
                    ink: dict[str, Any], now: datetime) -> dict[str, Any]:
        self.lessons.access.require_pupil(pupil_id, class_id)
        c = self._letters_class(class_id)
        ref = self._code(code)
        data, strokes = _checked(ink, PUPIL_INK_MAX_BYTES)
        if strokes == 0:
            raise Refused("nothing written yet")
        row = self._store(self._letter(pupil_id, class_id, ref), org=c.organisation_id,
                          class_id=class_id, pupil_id=pupil_id, user_id=user_id,
                          kind="letter", plan_id=None, ref=ref, data=data, strokes=strokes,
                          now=now)
        return self._summary(row)

    def my_letters(self, pupil_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        self.lessons.access.require_pupil(pupil_id, class_id)
        self._letters_class(class_id)
        rows = self.db.scalars(select(PupilInk).where(
            PupilInk.kind == "letter", PupilInk.pupil_id == pupil_id,
            PupilInk.class_id == class_id).order_by(PupilInk.ref))
        return [self._summary(r) for r in rows]

    def my_letter(self, pupil_id: UUID, class_id: UUID, code: str) -> dict[str, Any]:
        self.lessons.access.require_pupil(pupil_id, class_id)
        self._letters_class(class_id)
        row = self._letter(pupil_id, class_id, self._code(code))
        if row is None:
            raise NotFound("letter")
        return self._read(row)

    def class_letters(self, actor_id: UUID, class_id: UUID) -> list[dict[str, Any]]:
        c = self.lessons.access.require_class_staff(actor_id, class_id)
        self._letters_class(class_id)
        rows = list(self.db.scalars(scoped(select(PupilInk), PupilInk.organisation_id,
                                           {c.organisation_id}).where(
            PupilInk.kind == "letter", PupilInk.class_id == class_id)
            .order_by(PupilInk.pupil_id, PupilInk.ref)))
        return [self._summary(r) for r in rows]

    def pupil_letter(self, actor_id: UUID, class_id: UUID, pupil_id: UUID,
                     code: str) -> dict[str, Any]:
        c = self.lessons.access.require_class_staff(actor_id, class_id)
        self._letters_class(class_id)
        row = self._letter(pupil_id, class_id, self._code(code))
        if row is None:
            raise NotFound("letter")
        log_access(self.db, viewer_id=actor_id, pupil_ids=[pupil_id], what="b2.pupil_ink",
                   organisation_id=c.organisation_id, object_id=row.file_id)
        return self._read(row)

    # ---- live slide annotation -------------------------------------------------------------

    def present(self, actor_id: UUID, class_id: UUID, plan_id: UUID,
                section: str | None) -> dict[str, Any]:
        """Show a section to the class (None stops presenting). Idempotent."""
        p = self.lessons._plan_for_staff(actor_id, class_id, plan_id)
        code = _section(self.lessons, p, section) if section is not None else None
        if code != p.live_section:
            p.live_section = code
            p.live_seq += 1
            self.db.flush()
        return self._state(p, None)

    def annotate(self, actor_id: UUID, class_id: UUID, plan_id: UUID, section: str,
                 ink: dict[str, Any], now: datetime) -> dict[str, Any]:
        """Save the teacher's pen marks on a section (replacing them; an empty page clears)."""
        p = self.lessons._plan_for_staff(actor_id, class_id, plan_id)
        code = _section(self.lessons, p, section)
        _checked(ink, LIVE_INK_MAX_BYTES)
        p.live_seq += 1
        row = self._live_row(plan_id, code)
        if row is None:
            row = LiveInk(plan_id=plan_id, section_code=code, organisation_id=p.organisation_id,
                          ink=ink, seq=p.live_seq, updated_by=actor_id, updated_at=now)
            self.db.add(row)
        else:
            row.ink, row.seq, row.updated_by, row.updated_at = ink, p.live_seq, actor_id, now
        self.db.flush()
        return {"section": code, "seq": p.live_seq}

    def _live_row(self, plan_id: UUID, code: str) -> LiveInk | None:
        return self.db.scalar(select(LiveInk).where(LiveInk.plan_id == plan_id,
                                                    LiveInk.section_code == code))

    def _state(self, p: ClassPlan, since: int | None, section: str | None = None
               ) -> dict[str, Any]:
        code = section or p.live_section
        if since is not None and since == p.live_seq:
            return {"seq": p.live_seq, "changed": False, "section": p.live_section}
        row = self._live_row(p.id, code) if code else None
        return {"seq": p.live_seq, "changed": True, "section": p.live_section,
                "ink": row.ink if row else None}

    def live(self, actor_id: UUID, class_id: UUID, plan_id: UUID, *, since: int | None,
             section: str | None = None) -> dict[str, Any]:
        """Staff view: the live state, or the saved marks of another `section`."""
        p = self.lessons._plan_for_staff(actor_id, class_id, plan_id)
        if section is not None:
            _section(self.lessons, p, section)
        return self._state(p, since, section)

    def my_live(self, pupil_id: UUID, class_id: UUID, plan_id: UUID, *, since: int | None,
                today: date) -> dict[str, Any]:
        p = self.lessons._pupil_plan(pupil_id, class_id, plan_id, today)
        return self._state(p, since)
