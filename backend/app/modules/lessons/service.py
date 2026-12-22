"""Lessons service (B2): the only way other modules and the API use lessons.

Rules this service keeps (each has a test):
- A lesson's author edits its one draft; a published version never changes (an edit starts a new
  draft version). School leaders and admins see every lesson in their school; other teachers see
  published lessons, and copy them, when `lessons.share_in_school` is on. Drafts stay private.
- Templates are offered, never forced (LIC-5): `rosenshine-v1` or `free-v1`. Only when the
  school turns on `lessons.core_sections_required` must the core Rosenshine parts be filled in.
- Every published lesson carries Qatar standard tags (design rule 1, MOE-1) when its subject
  has official standards loaded; subjects still awaiting official standards (Islamic education,
  Qatar History and Citizenship) and subjects outside the standards registry may publish
  without, and say so on screen. QNCF competency and AI-literacy tags are optional.
- Attached resources must be readable by the author in the same school; their versions are
  pinned when the lesson is published.
- A class's staff plan published lessons for their class. Pupils see the pupil text and pinned
  resources of lessons released to their class (`lessons.pupils_see_lessons`), never teacher
  notes or check questions, and not lessons in a subject they are exempt from that school year.
- Creating calls are idempotent (client keys); the clock is the server's.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.modules.contracts.standards_tags import TagStore, tag_store
from app.modules.exemptions.models import SUBJECTS as EXEMPTABLE
from app.modules.exemptions.service import ExemptionsService, school_year_of
from app.modules.lessons import simulations
from app.modules.lessons import template as templates
from app.modules.lessons.models import TITLE_MAX, ClassPlan, Lesson, LessonVersion, VersionResource
from app.modules.library import cross_tags
from app.modules.library.access import Access, Forbidden, NotFound, Refused
from app.modules.library.ports import Directory
from app.modules.library.service import LibraryService
from app.modules.standards import subjects as subject_registry
from app.modules.tenancy.query import scoped

TAG_KIND = "b2.lesson_version"
TEXT_MAX = 4000
CHECK_MAX = 500
MAX_CHECKS = 10
MAX_RESOURCES = 20
MAX_TAGS = 20
LANGS = ("ar", "en")

__all__ = ["Forbidden", "LessonSection", "LessonText", "LessonsService", "NotFound", "Refused",
           "TaughtStandard"]


@dataclass(frozen=True)
class LessonSection:
    section_id: str  # the section code, stable within a version
    kind: str
    heading: str
    body: str
    heading_ar: str = ""
    heading_en: str = ""
    body_ar: str = ""
    body_en: str = ""


@dataclass(frozen=True)
class LessonText:
    """The pupil-facing text of a lesson released to a class (for B9's ask-this-lesson).
    Teacher notes and check questions are never included."""

    lesson_id: UUID
    version: int
    class_id: UUID
    organisation_id: UUID
    title: str
    language: str
    standard_ids: list[UUID]
    standard_codes: list[str]
    sections: list[LessonSection] = field(default_factory=list)


@dataclass(frozen=True)
class TaughtStandard:
    """A standard a class was taught on a day (for B3's spaced retrieval)."""

    standard_id: UUID
    taught_on: date
    lesson_id: UUID
    plan_id: UUID
    subject: str = ""


@dataclass
class LessonsService:
    db: Session
    directory: Directory
    library: LibraryService

    @property
    def access(self) -> Access:
        return Access(self.directory)

    @property
    def tags(self) -> TagStore:
        return tag_store(self.db)

    @property
    def exemptions(self) -> ExemptionsService:
        return ExemptionsService(self.db, self.directory)

    # ---- lookups and authorisation ---------------------------------------------------------

    def _lesson(self, lesson_id: UUID) -> Lesson:
        row = self.db.get(Lesson, lesson_id)
        if row is None:
            raise NotFound("lesson")
        return row

    def _version(self, lesson_id: UUID, number: int) -> LessonVersion:
        v = self.db.scalar(select(LessonVersion).where(LessonVersion.lesson_id == lesson_id,
                                                       LessonVersion.number == number))
        if v is None:
            raise NotFound("version")
        return v

    def _version_by_id(self, version_id: UUID) -> LessonVersion:
        v = self.db.get(LessonVersion, version_id)
        if v is None:
            raise NotFound("version")
        return v

    def _draft(self, lesson_id: UUID) -> LessonVersion | None:
        return self.db.scalar(select(LessonVersion).where(
            LessonVersion.lesson_id == lesson_id, LessonVersion.status == "draft"))

    def can_see_published(self, actor_id: UUID, row: Lesson) -> bool:
        a = self.access
        if row.owner_id == actor_id or a.is_leader(actor_id, row.organisation_id):
            return True
        return a.is_staff(actor_id, row.organisation_id) and a.school_on(
            "lessons.share_in_school", row.organisation_id)

    def _readable(self, actor_id: UUID, lesson_id: UUID) -> Lesson:
        row = self._lesson(lesson_id)
        if row.owner_id == actor_id:
            return row
        if row.published_version is None or not self.can_see_published(actor_id, row):
            raise NotFound("lesson")
        return row

    def _owned(self, actor_id: UUID, lesson_id: UUID) -> Lesson:
        row = self._lesson(lesson_id)
        if row.owner_id != actor_id:
            if row.published_version is not None and self.can_see_published(actor_id, row):
                raise Forbidden("only the lesson's author changes it; copy it instead")
            raise NotFound("lesson")
        if row.archived_at is not None:
            raise Refused("the lesson is archived")
        return row

    # ---- tags ------------------------------------------------------------------------------

    def standard_ids(self, version_id: UUID) -> list[UUID]:
        return self.library.tags_to_ids(self.tags.tags_for(TAG_KIND, version_id))

    def _set_tags(self, v: LessonVersion, standard_ids: Sequence[UUID]) -> None:
        ids = list(dict.fromkeys(standard_ids))
        if len(ids) > MAX_TAGS:
            raise Refused("at most 20 standard tags")
        found = {s.id for s in self.library.standards.by_ids(ids)}
        if missing := [i for i in ids if i not in found]:
            raise Refused(f"unknown standard {missing[0]}")
        self.tags.tag_object(TAG_KIND, v.id, self.library.ids_to_tags(ids),
                             organisation_id=v.organisation_id)

    # ---- sections --------------------------------------------------------------------------

    @staticmethod
    def _text(obj: Any, what: str, limit: int = TEXT_MAX) -> dict[str, str] | None:
        if obj is None:
            return None
        if not isinstance(obj, dict) or set(obj) - set(LANGS):
            raise Refused(f"{what} is written as {{ar, en}}")
        out = {}
        for lang in LANGS:
            val = obj.get(lang)
            if val is None:
                continue
            if not isinstance(val, str) or len(val) > limit:
                raise Refused(f"{what} is at most {limit} characters per language")
            if val.strip():
                out[lang] = val
        return out or None

    def _clean_sections(self, template: str, raw: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
        t = templates.get(template)
        seen: dict[str, dict[str, Any]] = {}
        for s in raw:
            raw_code = s.get("code")
            sdef = t.section(raw_code) if isinstance(raw_code, str) else None
            if sdef is None:
                raise Refused(f"unknown section {raw_code!r} for {template}")
            code = sdef.code
            if code in seen:
                raise Refused(f"section {code} appears twice")
            minutes = s.get("minutes")
            if minutes is not None and (not isinstance(minutes, int) or not 0 <= minutes <= 240):
                raise Refused("a section's minutes are 0 to 240")
            checks_raw = s.get("checks") or []
            if checks_raw and not sdef.has_checks:
                raise Refused(f"section {code} has no check questions")
            if len(checks_raw) > MAX_CHECKS:
                raise Refused("at most 10 check questions")
            checks = [c for c in (self._text(c, "a check question", CHECK_MAX)
                                  for c in checks_raw) if c]
            rids = s.get("resource_ids") or []
            if not isinstance(rids, list):
                raise Refused("resource_ids is a list")
            try:
                sims = simulations.clean(s.get("simulations"))
            except simulations.BadSimulation as e:
                raise Refused(str(e)) from e
            seen[code] = {"code": code, "minutes": minutes, "simulations": sims,
                          "teacher_notes": self._text(s.get("teacher_notes"), "teacher notes"),
                          "pupil_text": self._text(s.get("pupil_text"), "pupil text"),
                          "checks": checks, "resource_ids": [str(UUID(str(r))) for r in rids]}
        return [seen[c] for c in t.codes if c in seen]  # template order

    def _attach(self, actor_id: UUID, v: LessonVersion) -> None:
        pairs = [(s["code"], UUID(r)) for s in v.sections for r in s["resource_ids"]]
        if len({r for _, r in pairs}) != len(pairs):
            raise Refused("a resource is attached once per lesson")
        if len(pairs) > MAX_RESOURCES:
            raise Refused("at most 20 resources per lesson")
        self.library.check_attachable(actor_id, v.organisation_id, [r for _, r in pairs])
        self.db.execute(delete(VersionResource).where(VersionResource.version_id == v.id))
        for pos, (code, rid) in enumerate(pairs):
            self.db.add(VersionResource(version_id=v.id, resource_id=rid, section_code=code,
                                        position=pos, organisation_id=v.organisation_id))

    # ---- authoring -------------------------------------------------------------------------

    def create(self, actor_id: UUID, organisation_id: UUID, *, subject: str, grade: int,
               title: str, language: str, client_key: str, now: datetime,
               template: str | None = None, draft: dict[str, Any] | None = None,
               drafted_by: str | None = None) -> tuple[Lesson, LessonVersion]:
        """A new lesson with its draft (version 1): empty, or `draft` (a save_draft body, from
        `starter()` or B9's copilot, with `drafted_by` "starter" or "ai") for the teacher to
        edit and publish. Nothing is published without the teacher."""
        self.access.require_staff(actor_id, organisation_id)
        old = self.db.scalar(select(Lesson).where(Lesson.organisation_id == organisation_id,
                                                  Lesson.client_key == client_key))
        if old is not None:
            if old.owner_id != actor_id:
                raise Refused("this request key was already used")
            return old, self._version(old.id, 1)
        if not 0 <= grade <= 12:
            raise Refused("grades are 0 (KG) to 12")
        tpl = (draft or {}).get("template") or template or templates.ROSENSHINE
        if tpl not in templates.TEMPLATES:
            raise Refused("template is rosenshine-v1 or free-v1")
        if drafted_by not in (None, "starter", "ai"):
            raise Refused("drafted_by is starter or ai")
        row = Lesson(organisation_id=organisation_id, subject=subject, grade=grade,
                     owner_id=actor_id, latest_version=1, client_key=client_key)
        self._check_subject(subject)
        self.db.add(row)
        self.db.flush()
        v = LessonVersion(organisation_id=organisation_id, lesson_id=row.id, number=1,
                          status="draft", template=tpl, title=self._title(title),
                          language=self._language(language), sections=[], cross_tags=[],
                          drafted_by=drafted_by, created_by=actor_id, updated_at=now)
        self.db.add(v)
        self.db.flush()
        if draft is not None:
            self.save_draft(actor_id, row.id, now=now, title=draft.get("title", title),
                            language=draft.get("language", language), template=tpl,
                            sections=draft.get("sections", []),
                            duration_minutes=draft.get("duration_minutes"),
                            standard_ids=[UUID(str(i)) for i in draft.get("standard_ids", [])],
                            cross_tag_codes=draft.get("cross_tag_codes", []))
        return row, v

    def starter(self, standard_ids: Sequence[UUID], *, language: str = "ar",
                template: str = templates.ROSENSHINE) -> dict[str, Any]:
        """Lesson studio, deterministic part: an unsaved draft body for these standards. The
        standards' official outcomes go into the small-steps notes (one step each) and the
        competencies of the standards become the lesson's QNCF tags. No AI: B9's copilot can
        fill in worked examples and checks, and the teacher edits everything."""
        lang = self._language(language)
        std = self.library.standards
        rows = std.by_ids(standard_ids)
        if not rows or len(rows) != len(set(standard_ids)):
            raise Refused("pick one or more known standards")
        if len(rows) > 5:
            raise Refused("a lesson starts from at most five standards")
        steps_ar, steps_en, comps = [], [], []
        for s in rows:
            outs = std.outcomes(s.id) or [(s.code, s.title_ar or s.title_en or "")]
            steps_ar += [f"{code}: {text}" for code, text in outs]
            steps_en += [f"{code}: {text}" for code, text in outs]
            comps += [c for c in std.competencies(s.id) if cross_tags.known(c)]
        langs = ("ar", "en") if lang == "both" else (lang,)
        notes = {lg: "\n".join(steps_ar if lg == "ar" else steps_en) for lg in langs}
        title = rows[0].title_ar if lang != "en" and rows[0].title_ar else (
            rows[0].title_en or rows[0].code)
        sections = [{"code": "small_steps", "teacher_notes": notes}] \
            if template == templates.ROSENSHINE else [{"code": "plan", "teacher_notes": notes}]
        return {"title": title[:TITLE_MAX], "language": lang, "template": template,
                "sections": sections, "standard_ids": [str(s.id) for s in rows],
                "cross_tag_codes": list(dict.fromkeys(comps))[:cross_tags.MAX_TAGS],
                "drafted_by": "starter"}

    @staticmethod
    def _check_subject(subject: str) -> None:
        import re
        if not re.fullmatch(r"[a-z_]{2,24}", subject):
            raise Refused("a subject code is 2 to 24 lower-case letters")

    @staticmethod
    def _title(title: str) -> str:
        t = " ".join(title.split())
        if not 1 <= len(t) <= TITLE_MAX:
            raise Refused("a title is 1 to 200 characters")
        return t

    @staticmethod
    def _language(lang: str) -> str:
        if lang not in ("ar", "en", "both"):
            raise Refused("language is ar, en or both")
        return lang

    def save_draft(self, actor_id: UUID, lesson_id: UUID, *, title: str, language: str,
                   sections: Sequence[dict[str, Any]], now: datetime,
                   template: str | None = None, duration_minutes: int | None = None,
                   standard_ids: Sequence[UUID] = (),
                   cross_tag_codes: Sequence[str] = ()) -> LessonVersion:
        """Replace the draft's content (idempotent: the same body gives the same draft)."""
        self._owned(actor_id, lesson_id)
        v = self._draft(lesson_id)
        if v is None:
            raise Refused("the lesson has no draft; start a new version first")
        tpl = template or v.template
        if tpl not in templates.TEMPLATES:
            raise Refused("template is rosenshine-v1 or free-v1")
        if duration_minutes is not None and not 5 <= duration_minutes <= 240:
            raise Refused("a lesson lasts 5 to 240 minutes")
        try:
            cross = cross_tags.check(list(cross_tag_codes))
        except ValueError as e:
            raise Refused(str(e)) from None
        v.template, v.title, v.language = tpl, self._title(title), self._language(language)
        v.sections = self._clean_sections(tpl, sections)
        row = self._lesson(lesson_id)
        for sec in v.sections:
            for sim in sec["simulations"]:
                src = simulations.SOURCES[sim["source"]]
                if not self.access.school_on(src.setting, row.organisation_id):
                    raise Refused(f"{src.name_en} simulations are switched off for this school")
        v.duration_minutes, v.cross_tags, v.updated_at = duration_minutes, cross, now
        self._attach(actor_id, v)
        self._set_tags(v, standard_ids)
        self.db.flush()
        return v

    def publish_problems(self, row: Lesson, v: LessonVersion) -> list[str]:
        """Why this draft cannot be published yet (empty when it can)."""
        problems = []
        subject = subject_registry.SUBJECTS.get(row.subject)
        if subject is not None and subject.in_loop and not self.standard_ids(v.id):
            problems.append("tag at least one Qatar standard")
        langs = ("ar", "en") if v.language == "both" else (v.language,)
        filled = [s for s in v.sections if s.get("teacher_notes") or s.get("pupil_text")]
        if not filled:
            problems.append("write at least one part of the lesson")
        for s in v.sections:
            texts = [s.get("teacher_notes"), s.get("pupil_text"), *s.get("checks", [])]
            for t in (t for t in texts if t):
                if any(lang not in t for lang in langs):
                    problems.append(f"section {s['code']}: write it in every language of the "
                                    "lesson")
                    break
        if v.template == templates.ROSENSHINE and self.access.school_on(
                "lessons.core_sections_required", row.organisation_id):
            t = templates.get(v.template)
            have = {s["code"]: s for s in v.sections}
            for sdef in t.sections:
                if not sdef.core:
                    continue
                sec = have.get(sdef.code)
                if sec is None or not (sec.get("teacher_notes") or sec.get("pupil_text")):
                    problems.append(f"your school asks for the part '{sdef.title_en}'")
                elif sdef.has_checks and not sec.get("checks"):
                    problems.append("your school asks for at least one check question")
        return problems

    def publish(self, actor_id: UUID, lesson_id: UUID, now: datetime) -> LessonVersion:
        row = self._owned(actor_id, lesson_id)
        v = self._draft(lesson_id)
        if v is None:  # already published: idempotent
            if row.published_version is None:
                raise Refused("nothing to publish")
            return self._version(lesson_id, row.published_version)
        if problems := self.publish_problems(row, v):
            raise Refused("; ".join(problems))
        self.library.check_attachable(actor_id, v.organisation_id,
                                      [r.resource_id for r in self._resources(v.id)])
        for vr in self._resources(v.id):
            vr.pinned_version = self.library.version(vr.resource_id).number
        v.status, v.published_at, v.published_by = "published", now, actor_id
        row.published_version = v.number
        self.db.flush()
        return v

    def start_new_version(self, actor_id: UUID, lesson_id: UUID,
                          now: datetime) -> LessonVersion:
        """The lesson's draft; if there is none, a new draft copied from the published version
        (idempotent: calling twice returns the same draft)."""
        row = self._owned(actor_id, lesson_id)
        if (d := self._draft(lesson_id)) is not None:
            return d
        if row.published_version is None:
            raise Refused("nothing to copy from")
        src = self._version(lesson_id, row.published_version)
        row.latest_version += 1
        v = self._clone(src, row, row.latest_version, actor_id, now)
        self.db.flush()
        return v

    def _clone(self, src: LessonVersion, row: Lesson, number: int, actor_id: UUID,
               now: datetime) -> LessonVersion:
        v = LessonVersion(organisation_id=row.organisation_id, lesson_id=row.id, number=number,
                          status="draft", template=src.template, title=src.title,
                          language=src.language, duration_minutes=src.duration_minutes,
                          sections=[dict(s) for s in src.sections],
                          cross_tags=list(src.cross_tags or []), created_by=actor_id,
                          drafted_by="copy" if number == 1 else src.drafted_by,
                          updated_at=now)
        self.db.add(v)
        self.db.flush()
        for vr in self._resources(src.id):
            self.db.add(VersionResource(version_id=v.id, resource_id=vr.resource_id,
                                        section_code=vr.section_code, position=vr.position,
                                        organisation_id=row.organisation_id))
        self.tags.tag_object(TAG_KIND, v.id, self.tags.tags_for(TAG_KIND, src.id),
                             organisation_id=row.organisation_id)
        return v

    def copy(self, actor_id: UUID, lesson_id: UUID, *, client_key: str,
             now: datetime) -> tuple[Lesson, LessonVersion]:
        """A new lesson of the caller's own, starting as a draft of the source's published
        version. Resources the caller may not read are left out (named in the result)."""
        src_row = self._readable(actor_id, lesson_id)
        if src_row.published_version is None:
            raise Refused("only published lessons are copied")
        old = self.db.scalar(select(Lesson).where(
            Lesson.organisation_id == src_row.organisation_id, Lesson.client_key == client_key))
        if old is not None:
            if old.owner_id != actor_id:
                raise Refused("this request key was already used")
            return old, self._version(old.id, 1)
        src = self._version(lesson_id, src_row.published_version)
        row = Lesson(organisation_id=src_row.organisation_id, subject=src_row.subject,
                     grade=src_row.grade, owner_id=actor_id, copied_from_version_id=src.id,
                     latest_version=1, client_key=client_key)
        self.db.add(row)
        self.db.flush()
        v = self._clone(src, row, 1, actor_id, now)
        keep = []
        for vr in self._resources(v.id):
            try:
                self.library.check_attachable(actor_id, row.organisation_id, [vr.resource_id])
                keep.append(str(vr.resource_id))
            except Refused:
                self.db.delete(vr)
        v.sections = [{**s, "resource_ids": [r for r in s["resource_ids"] if r in keep]}
                      for s in v.sections]
        self.db.flush()
        return row, v

    def archive(self, actor_id: UUID, lesson_id: UUID, now: datetime) -> Lesson:
        row = self._owned(actor_id, lesson_id)
        row.archived_at = now
        self.db.flush()
        return row

    # ---- reading (staff) -------------------------------------------------------------------

    def _resources(self, version_id: UUID) -> list[VersionResource]:
        return list(self.db.scalars(select(VersionResource).where(
            VersionResource.version_id == version_id).order_by(VersionResource.position)))

    def pickable_standards(self, actor_id: UUID, organisation_id: UUID, subject: str,
                           grade: int) -> list[dict[str, Any]]:
        """The standards a school's staff can tag a lesson with, for one subject and grade
        (the lesson studio's picker). Placeholder frameworks are labelled by provenance."""
        self.access.require_staff(actor_id, organisation_id)
        svc = self.library.standards
        return [{"id": str(st.id), "subject": f.subject, "code": st.code,
                 "text_ar": st.title_ar, "text_en": st.title_en, "grade": st.grade,
                 "provenance": f.provenance.value}
                for f in svc.frameworks() if f.subject == subject
                for st in svc.standards_for(f.id, grade)]

    def lessons(self, actor_id: UUID, organisation_id: UUID, *, subject: str | None = None,
                grade: int | None = None, mine_only: bool = False) -> list[Lesson]:
        self.access.require_staff(actor_id, organisation_id)
        stmt = scoped(select(Lesson), Lesson.organisation_id, {organisation_id}).where(
            Lesson.archived_at.is_(None))
        if subject:
            stmt = stmt.where(Lesson.subject == subject)
        if grade is not None:
            stmt = stmt.where(Lesson.grade == grade)
        if mine_only:
            stmt = stmt.where(Lesson.owner_id == actor_id)
        else:
            stmt = stmt.where(or_(Lesson.owner_id == actor_id,
                                  Lesson.published_version.is_not(None)))
        rows = self.db.scalars(stmt.order_by(Lesson.created_at.desc()).limit(200)).all()
        return [r for r in rows if r.owner_id == actor_id or self.can_see_published(actor_id, r)]

    def view(self, actor_id: UUID, lesson_id: UUID,
             number: int | None = None) -> tuple[Lesson, LessonVersion]:
        """Staff view: the author sees any version (the draft by default); others the
        published one."""
        row = self._readable(actor_id, lesson_id)
        if row.owner_id == actor_id:
            n = number or (self._draft(lesson_id) or self._version(
                lesson_id, row.published_version or row.latest_version)).number
        else:
            if number is not None and number > (row.published_version or 0):
                raise NotFound("version")
            n = number or row.published_version  # type: ignore[assignment]
        v = self._version(lesson_id, n)
        if row.owner_id != actor_id and v.status != "published":
            raise NotFound("version")
        return row, v

    def versions(self, actor_id: UUID, lesson_id: UUID) -> list[LessonVersion]:
        row = self._readable(actor_id, lesson_id)
        stmt = select(LessonVersion).where(LessonVersion.lesson_id == lesson_id)
        if row.owner_id != actor_id:
            stmt = stmt.where(LessonVersion.status == "published")
        return list(self.db.scalars(stmt.order_by(LessonVersion.number)))

    def version_json(self, row: Lesson, v: LessonVersion, *, staff: bool = True
                     ) -> dict[str, Any]:
        sids = self.standard_ids(v.id)
        pins = [(r.resource_id, r.pinned_version or self.library.version(r.resource_id).number)
                for r in self._resources(v.id)]
        out = {"lesson_id": str(row.id), "version": v.number, "status": v.status,
               "subject": row.subject, "grade": row.grade, "template": v.template,
               "title": v.title, "language": v.language,
               "duration_minutes": v.duration_minutes,
               "standards": [{"id": str(s), **self.library.standards.labels([s]).get(str(s), {})}
                             for s in sids],
               "cross_tags": cross_tags.labels(list(v.cross_tags or [])),
               "resources": self.library.summaries(pins),
               "published_at": v.published_at.isoformat() if v.published_at else None,
               "standards_status": self._standards_status(row.subject),
               "drafted_by": v.drafted_by}
        allowed = {c for c, src in simulations.SOURCES.items()
                    if self.access.school_on(src.setting, row.organisation_id)}
        if staff:
            out |= {"sections": [{**s, "simulation_embeds": simulations.embeds(
                        s.get("simulations") or [], allowed)} for s in v.sections],
                    "latest_version": row.latest_version,
                    "published_version": row.published_version,
                    "copied_from_version_id": str(row.copied_from_version_id)
                    if row.copied_from_version_id else None}
            if v.status == "draft":
                out["publish_problems"] = self.publish_problems(row, v)
        else:
            out["sections"] = [{"code": s["code"], "pupil_text": s.get("pupil_text"),
                                "resource_ids": s.get("resource_ids", []),
                                "simulation_embeds": simulations.embeds(
                                    s.get("simulations") or [], allowed)}
                               for s in v.sections if s.get("pupil_text")
                               or s.get("resource_ids") or s.get("simulations")]
        return out

    @staticmethod
    def _standards_status(subject: str) -> str:
        s = subject_registry.SUBJECTS.get(subject)
        if s is None:
            return "not_in_registry"
        return s.status.value

    # ---- class plans -----------------------------------------------------------------------

    def plan(self, actor_id: UUID, class_id: UUID, lesson_id: UUID, *, planned_for: date,
             client_key: str, now: datetime, slot_ref: UUID | None = None,
             released_to_pupils: bool = True) -> ClassPlan:
        c = self.access.require_class_staff(actor_id, class_id)
        old = self.db.scalar(select(ClassPlan).where(ClassPlan.class_id == class_id,
                                                     ClassPlan.client_key == client_key))
        if old is not None:
            if old.lesson_id != lesson_id:
                raise Refused("this request key was already used")
            return old
        row = self._readable(actor_id, lesson_id)
        if row.organisation_id != c.organisation_id:
            raise NotFound("lesson")
        if row.published_version is None or row.archived_at is not None:
            raise Refused("publish the lesson before planning it for a class")
        v = self._version(lesson_id, row.published_version)
        p = ClassPlan(organisation_id=c.organisation_id, class_id=class_id, lesson_id=row.id,
                      version_id=v.id, planned_for=planned_for, slot_ref=slot_ref,
                      released_to_pupils=released_to_pupils, client_key=client_key,
                      created_by=actor_id, updated_at=now)
        self.db.add(p)
        self.db.flush()
        return p

    def _plan_for_staff(self, actor_id: UUID, class_id: UUID, plan_id: UUID) -> ClassPlan:
        self.access.require_class_staff(actor_id, class_id)
        p = self.db.get(ClassPlan, plan_id)
        if p is None or p.class_id != class_id:
            raise NotFound("plan")
        return p

    def update_plan(self, actor_id: UUID, class_id: UUID, plan_id: UUID, *, now: datetime,
                    status: str | None = None, planned_for: date | None = None,
                    released_to_pupils: bool | None = None,
                    use_latest_version: bool = False) -> ClassPlan:
        p = self._plan_for_staff(actor_id, class_id, plan_id)
        if status is not None:
            if status not in ("planned", "taught", "skipped"):
                raise Refused("status is planned, taught or skipped")
            if status != p.status:
                p.status = status
                p.taught_at = now if status == "taught" else None
        if planned_for is not None:
            p.planned_for = planned_for
        if released_to_pupils is not None:
            p.released_to_pupils = released_to_pupils
        if use_latest_version:
            row = self._lesson(p.lesson_id)
            if row.published_version is not None:
                p.version_id = self._version(row.id, row.published_version).id
        p.updated_at = now
        self.db.flush()
        return p

    def class_plans(self, actor_id: UUID, class_id: UUID, start: date,
                    end: date) -> list[ClassPlan]:
        c = self.access.require_class_staff(actor_id, class_id)
        if (end - start).days > 120:
            raise Refused("ask for at most 120 days at a time")
        return list(self.db.scalars(scoped(select(ClassPlan), ClassPlan.organisation_id,
                                           {c.organisation_id}).where(
            ClassPlan.class_id == class_id, ClassPlan.planned_for >= start,
            ClassPlan.planned_for <= end).order_by(ClassPlan.planned_for, ClassPlan.created_at)))

    def plan_json(self, p: ClassPlan) -> dict[str, Any]:
        v = self._version_by_id(p.version_id)
        row = self._lesson(p.lesson_id)
        return {"id": str(p.id), "class_id": str(p.class_id), "lesson_id": str(p.lesson_id),
                "version": v.number, "newer_version": (row.published_version or 0) > v.number,
                "title": v.title, "subject": row.subject, "grade": row.grade,
                "planned_for": p.planned_for.isoformat(),
                "slot_ref": str(p.slot_ref) if p.slot_ref else None, "status": p.status,
                "released_to_pupils": p.released_to_pupils}

    # ---- pupils ----------------------------------------------------------------------------

    def _pupil_plans(self, pupil_id: UUID, class_id: UUID, today: date) -> list[ClassPlan]:
        c = self.access.require_pupil(pupil_id, class_id)
        if not self.access.on("lessons.pupils_see_lessons", class_id):
            return []
        rows = list(self.db.scalars(scoped(select(ClassPlan), ClassPlan.organisation_id,
                                           {c.organisation_id}).where(
            ClassPlan.class_id == class_id, ClassPlan.released_to_pupils.is_(True),
            ClassPlan.status != "skipped").order_by(ClassPlan.planned_for.desc()).limit(200)))
        year = school_year_of(today)
        exempt = {s for s in EXEMPTABLE if self.exemptions.is_exempt(pupil_id, s, year)}
        return [p for p in rows if self._lesson(p.lesson_id).subject not in exempt]

    def pupil_lessons(self, pupil_id: UUID, class_id: UUID, today: date) -> list[dict[str, Any]]:
        out = []
        for p in self._pupil_plans(pupil_id, class_id, today):
            v = self._version_by_id(p.version_id)
            out.append({"id": str(p.id), "title": v.title, "language": v.language,
                        "subject": self._lesson(p.lesson_id).subject,
                        "planned_for": p.planned_for.isoformat()})
        return out

    def pupil_lessons_by_standard(self, pupil_id: UUID, class_id: UUID, today: date
                                  ) -> dict[UUID, list[dict[str, Any]]]:
        """The learner pathway's materials: lessons released to this pupil, under each standard
        they teach. Same rules as `pupil_lessons` (released, not skipped, exemptions)."""
        out: dict[UUID, list[dict[str, Any]]] = {}
        for p in self._pupil_plans(pupil_id, class_id, today):
            v = self._version_by_id(p.version_id)
            item = {"kind": "lesson", "plan_id": str(p.id), "title": v.title,
                    "language": v.language, "planned_for": p.planned_for.isoformat(),
                    "mode": "in_class" if p.planned_for >= today else "anywhere"}
            for sid in self.standard_ids(v.id):
                out.setdefault(sid, []).append(item)
        return out

    def _pupil_plan(self, pupil_id: UUID, class_id: UUID, plan_id: UUID,
                    today: date) -> ClassPlan:
        for p in self._pupil_plans(pupil_id, class_id, today):
            if p.id == plan_id:
                return p
        raise NotFound("lesson")

    def pupil_lesson(self, pupil_id: UUID, class_id: UUID, plan_id: UUID,
                     today: date) -> dict[str, Any]:
        p = self._pupil_plan(pupil_id, class_id, plan_id, today)
        v = self._version_by_id(p.version_id)
        out = self.version_json(self._lesson(p.lesson_id), v, staff=False)
        return {"plan_id": str(p.id), "planned_for": p.planned_for.isoformat(), **out}

    def pupil_open_resource(self, pupil_id: UUID, class_id: UUID, plan_id: UUID,
                            resource_id: UUID, today: date) -> dict[str, Any]:
        p = self._pupil_plan(pupil_id, class_id, plan_id, today)
        pin = next((r for r in self._resources(p.version_id) if r.resource_id == resource_id),
                   None)
        if pin is None or pin.pinned_version is None:
            raise NotFound("resource")
        return self.library.pinned_content(resource_id, pin.pinned_version)

    # ---- for other modules -----------------------------------------------------------------

    def lesson_text(self, class_id: UUID, lesson_id: UUID) -> LessonText | None:
        """B9's ask-this-lesson: the pupil-facing text of the newest version of `lesson_id`
        released to pupils of `class_id`; None if it is not released there."""
        p = self.db.scalar(select(ClassPlan).where(
            ClassPlan.class_id == class_id, ClassPlan.lesson_id == lesson_id,
            ClassPlan.released_to_pupils.is_(True), ClassPlan.status != "skipped")
            .order_by(ClassPlan.planned_for.desc()).limit(1))
        if p is None:
            return None
        v = self._version_by_id(p.version_id)
        t = templates.get(v.template)
        sids = self.standard_ids(v.id)
        codes = [s.code for s in self.library.standards.by_ids(sids)]
        sections = []
        for s in v.sections:
            txt = s.get("pupil_text") or {}
            if not txt:
                continue
            sdef = t.section(s["code"])
            if sdef is None:
                continue
            ar, en = txt.get("ar", ""), txt.get("en", "")
            heading = sdef.title_ar if v.language == "ar" else sdef.title_en \
                if v.language == "en" else f"{sdef.title_ar} / {sdef.title_en}"
            sections.append(LessonSection(s["code"], s["code"], heading,
                                          "\n\n".join(x for x in (ar, en) if x),
                                          sdef.title_ar, sdef.title_en, ar, en))
        return LessonText(p.lesson_id, v.number, class_id, p.organisation_id, v.title,
                          v.language, sids, codes, sections)

    def taught_standards(self, class_id: UUID, since: date, until: date) -> list[TaughtStandard]:
        """B3's spaced retrieval: standards of lessons planned for the class between the two
        dates (inclusive) and not skipped, with the day they were (to be) taught."""
        rows = self.db.scalars(select(ClassPlan).where(
            ClassPlan.class_id == class_id, ClassPlan.planned_for >= since,
            ClassPlan.planned_for <= until, ClassPlan.status != "skipped")
            .order_by(ClassPlan.planned_for))
        out = []
        for p in rows:
            subject = self._lesson(p.lesson_id).subject
            out += [TaughtStandard(sid, p.planned_for, p.lesson_id, p.id, subject)
                    for sid in self.standard_ids(p.version_id)]
        return out


def lesson_json(row: Lesson, title: str | None = None) -> dict[str, Any]:
    return {"id": str(row.id), "subject": row.subject, "grade": row.grade, "title": title,
            "latest_version": row.latest_version, "published_version": row.published_version,
            "archived": row.archived_at is not None}
