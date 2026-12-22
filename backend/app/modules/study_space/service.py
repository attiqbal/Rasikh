"""The study space: a teacher's notebook of sources for a class, with grounded chat and study
tools (Rasikh's answer to NotebookLM).

Rules kept by code, each with a test (tests/test_study_space.py):
- Teachers build notebooks for their own classes from released lessons, text resources from the
  library, standards wording and their own notes. Pupils see a notebook only once the teacher
  shares it, and only its enabled sources.
- Pupils meet AI here only through B9's gate (`contracts.ai_access`, feature `study_space`):
  authority permission, school switch, the teacher's allow for the class, the minimum grade and
  the parent's yes. Teachers' own AI use goes through the copilot's gate.
- Every pupil message passes the fixed safety screen (`ai_gateway.safety_screen`) before
  anything else; a flagged message is never sent to a model, the pupil sees a safe message and
  the welfare queue gets a pointer (not a copy).
- Answers are shown only with citations code has checked against the passages; otherwise the
  closest passages are shown (deterministic word overlap). With AI off, capped or failing, the
  notebook still works: "find in sources" is plain search.
- Pupils chat in guide mode (explains, asks a question back, never solves exercises) unless the
  school allows explain mode and the teacher picks it.
- Study tools are drafts until the teacher shares them; a teacher's edit is re-checked the same
  way, and we record how much they changed (design rule 6). No tool carries an answer key or a
  mark (invariant 1).
- Flashcard review is spaced by deterministic Leitner boxes; it is the pupil's own record and
  never evidence. Teachers see only cards three or more pupils found hard, never who.

Every call names the acting person and is authorised by memberships and rosters (invariant 7).
Creating calls carry a client key and are idempotent (invariant 6). `now` is the server's.
"""

import difflib
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.modules.ai_gateway import hazards, safety_screen
from app.modules.ai_gateway import notebook as nb
from app.modules.ai_gateway.feedback_drafts import mask_work
from app.modules.ai_gateway.provider import AIProvider
from app.modules.contracts import safeguarding as sg
from app.modules.contracts.ai_access import AiDecision, AiFeature, ai_allowed
from app.modules.contracts.privacy import log_access
from app.modules.copilot import access
from app.modules.copilot import settings as cs
from app.modules.copilot.features import notice
from app.modules.policy.registry import Value
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.study_space import pdf_text, review
from app.modules.study_space import settings as ss
from app.modules.study_space.models import CardReview, Notebook, Output, Source, Turn
from app.modules.study_space.ports import Directory, LessonSource, ResourceSource, StandardLines
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
LEADERS = (Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
DOHA = timezone(timedelta(hours=3))
LANGS = ("ar", "en")
KINDS = ("lesson", "resource", "standard", "note", "pdf")
MAX_SOURCES = 30
MAX_NOTE_CHARS = 20000
MAX_NOTEBOOK_CHARS = 200_000
MAX_TITLE = 200
MAX_FOCUS = 600
MODEL_CALLED = ("served", "not_covered", "rejected")
HARD_CARD_MIN_PUPILS = 3  # never show a card's difficulty for fewer pupils (no one is singled out)

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_URL = re.compile(r"https?://\S+|www\.\S+")


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


def _today_start(now: datetime) -> datetime:
    return now.astimezone(DOHA).replace(hour=0, minute=0, second=0, microsecond=0)


def doha_date(now: datetime) -> date:
    return now.astimezone(DOHA).date()


def _mask_note(text: str) -> str:
    """Teachers' own notes: emails and links are masked; numbers stay (they are content)."""
    return _URL.sub("[link]", _EMAIL.sub("[email]", text))


def _flatten(content: Any) -> str:
    """The words of a study tool, for measuring how much a teacher changed (quotes excluded)."""
    out: list[str] = []

    def walk(x: Any) -> None:
        if isinstance(x, dict):
            for k, v in x.items():
                if k not in ("cites", "card_id", "voice"):
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str):
            out.append(x)
    walk(content)
    return "\n".join(out)


def _map_cites(content: Any, mapping: dict[str, str]) -> Any:
    """Copy of `content` with every citation's `source` mapped (labels <-> source ids); cites to
    an unknown source keep a value nothing matches, so the checker drops them."""
    if isinstance(content, dict):
        out = {}
        for k, v in content.items():
            if k == "cites" and isinstance(v, list):
                out[k] = [{**c, "source": mapping.get(str(c.get("source")), "?")}
                          if isinstance(c, dict) else c for c in v]
            else:
                out[k] = _map_cites(v, mapping)
        return out
    if isinstance(content, list):
        return [_map_cites(v, mapping) for v in content]
    return content


@dataclass
class StudyService:
    db: Session
    directory: Directory
    settings_store: SettingStore
    provider: AIProvider | None
    lessons: LessonSource
    resources: ResourceSource
    standards: StandardLines
    model_in_qatar: bool = False
    _chains: dict[UUID, ScopeChain] = field(default_factory=dict)

    # ---- authorisation (invariant 7) -------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _chain(self, class_id: UUID) -> ScopeChain:
        if class_id not in self._chains:
            self._chains[class_id] = self.directory.scope_chain(class_id)
        return self._chains[class_id]

    def _is_staff(self, actor_id: UUID, c: SchoolClass) -> bool:
        """Staff of this class: a teacher assigned to it, or a school leader or admin (as B9)."""
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.scope_level is Level.CLASS and m.scope_id == c.id:
                return True
            if m.scope_level is Level.SCHOOL and m.role in LEADERS:
                return True
        return False

    def _require_staff(self, actor_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if not self._is_staff(actor_id, c):
            raise NotFound("class")
        return c

    def _require_pupil(self, pupil_id: UUID, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("class")
        return c

    def _notebook(self, notebook_id: UUID) -> Notebook:
        row = self.db.get(Notebook, notebook_id)
        if row is None or row.archived_at is not None:
            raise NotFound("notebook")
        return row

    def _staff_notebook(self, actor_id: UUID, notebook_id: UUID) -> tuple[Notebook, SchoolClass]:
        n = self._notebook(notebook_id)
        c = self._require_staff(actor_id, n.class_id)
        if c.organisation_id != n.organisation_id:
            raise NotFound("notebook")
        return n, c

    def _pupil_notebook(self, pupil_id: UUID, notebook_id: UUID) -> tuple[Notebook, SchoolClass]:
        n = self._notebook(notebook_id)
        if not n.shared:
            raise NotFound("notebook")
        c = self._require_pupil(pupil_id, n.class_id)
        return n, c

    def _reader(self, actor_id: UUID, pupil_id: UUID | None,
                notebook_id: UUID) -> tuple[Notebook, SchoolClass]:
        if pupil_id is None:
            return self._staff_notebook(actor_id, notebook_id)
        return self._pupil_notebook(pupil_id, notebook_id)

    def setting(self, key: str, class_id: UUID) -> Value:
        return access.setting(self.settings_store, key, self._chain(class_id))

    def _int(self, key: str, class_id: UUID) -> int:
        v = self.setting(key, class_id)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def _model_ok(self, class_id: UUID) -> str | None:
        """Why no model may be called for this class, or None (as B9)."""
        if self.provider is None:
            return "no_provider"
        if not self.model_in_qatar and \
                self.setting(cs.TRANSFER_PERMITTED_KEY, class_id) is not True:
            return "no_transfer_permission"
        return None

    def _decide(self, class_id: UUID, pupil_id: UUID | None) -> AiDecision:
        feature = AiFeature.STUDY_SPACE if pupil_id is not None else AiFeature.COPILOT
        return ai_allowed(self.db, class_id, pupil_id, feature)

    # ---- notebooks -------------------------------------------------------------------------

    def create_notebook(self, actor_id: UUID, class_id: UUID, *, title: str, language: str,
                        client_key: str, now: datetime) -> Notebook:
        c = self._require_staff(actor_id, class_id)
        old = self.db.scalar(select(Notebook).where(Notebook.owner_id == actor_id,
                                                    Notebook.client_key == client_key))
        if old is not None:
            return old
        if language not in LANGS:
            raise Refused("language must be ar or en")
        t = title.strip()[:MAX_TITLE]
        if not t:
            raise Refused("title is empty")
        row = Notebook(organisation_id=c.organisation_id, class_id=class_id, owner_id=actor_id,
                       client_key=client_key, title=t, language=language, pupil_mode="guide",
                       shared=False, created_at=now, updated_at=now)
        self.db.add(row)
        self.db.flush()
        return row

    def notebooks(self, actor_id: UUID, pupil_id: UUID | None,
                  class_id: UUID) -> list[dict[str, Any]]:
        if pupil_id is None:
            c = self._require_staff(actor_id, class_id)
        else:
            c = self._require_pupil(pupil_id, class_id)
        stmt = scoped(select(Notebook).where(Notebook.class_id == class_id,
                                             Notebook.archived_at.is_(None)),
                      Notebook.organisation_id, [c.organisation_id])
        if pupil_id is not None:
            stmt = stmt.where(Notebook.shared.is_(True))
        rows = list(self.db.scalars(stmt.order_by(Notebook.updated_at.desc())))
        counts: dict[UUID, int] = {}
        if rows:
            for nid, k in self.db.execute(select(Source.notebook_id, func.count()).where(
                    Source.notebook_id.in_([r.id for r in rows]), Source.removed_at.is_(None),
                    *([Source.enabled.is_(True)] if pupil_id is not None else []))
                    .group_by(Source.notebook_id)):
                counts[nid] = int(k)
        return [{**notebook_json(r), "sources": int(counts.get(r.id, 0))} for r in rows]

    def update_notebook(self, actor_id: UUID, notebook_id: UUID, *, now: datetime,
                        title: str | None = None, pupil_mode: str | None = None,
                        shared: bool | None = None) -> Notebook:
        n, _ = self._staff_notebook(actor_id, notebook_id)
        if title is not None:
            t = title.strip()[:MAX_TITLE]
            if not t:
                raise Refused("title is empty")
            n.title = t
        if pupil_mode is not None:
            if pupil_mode not in nb.MODES:
                raise Refused("pupil_mode must be guide or explain")
            if pupil_mode == "explain" and \
                    self.setting(ss.EXPLAIN_MODE_ALLOWED.key, n.class_id) is not True:
                raise Refused("explain_mode_not_allowed")
            n.pupil_mode = pupil_mode
        if shared is not None and shared != n.shared:
            n.shared = shared
            n.shared_at = now if shared else n.shared_at
        n.updated_at = now
        self.db.flush()
        return n

    def archive_notebook(self, actor_id: UUID, notebook_id: UUID, now: datetime) -> Notebook:
        n, _ = self._staff_notebook(actor_id, notebook_id)
        n.archived_at, n.shared = now, False
        self.db.flush()
        return n

    def notebook(self, actor_id: UUID, pupil_id: UUID | None, notebook_id: UUID,
                 language: str) -> dict[str, Any]:
        """What the notebook screen shows: the notebook, its sources (no passages), its study
        tools (pupils: shared ones only) and whether AI chat is available and why not."""
        n, c = self._reader(actor_id, pupil_id, notebook_id)
        sources = self._sources(n.id, enabled_only=pupil_id is not None)
        outs = self.db.scalars(scoped(select(Output).where(Output.notebook_id == n.id),
                                      Output.organisation_id, [n.organisation_id])
                               .order_by(Output.requested_at.desc()))
        outputs = [o for o in outs if pupil_id is None or o.status == "shared"]
        decision = self._decide(n.class_id, pupil_id)
        why_not = None if not decision.allowed else self._model_ok(n.class_id)
        lang = language if language in LANGS else n.language
        return {
            **notebook_json(n), "grade": c.grade,
            "can_edit": pupil_id is None,
            "explain_mode_allowed": self.setting(ss.EXPLAIN_MODE_ALLOWED.key, n.class_id) is True,
            "ai": {"available": decision.allowed and why_not is None,
                   "reason": (decision.reason.value if decision.reason else why_not),
                   "notice": notice("study_space", lang)},
            "sources": [source_json(s, staff=pupil_id is None) for s in sources],
            "outputs": [output_json(o, {str(s.id): s.title for s in sources}, staff=pupil_id
                                    is None) for o in outputs],
        }

    # ---- sources ---------------------------------------------------------------------------

    def _sources(self, notebook_id: UUID, *, enabled_only: bool) -> list[Source]:
        stmt = select(Source).where(Source.notebook_id == notebook_id,
                                    Source.removed_at.is_(None))
        if enabled_only:
            stmt = stmt.where(Source.enabled.is_(True))
        return list(self.db.scalars(stmt.order_by(Source.added_at, Source.id)))

    def add_source(self, actor_id: UUID, notebook_id: UUID, *, kind: str, client_key: str,
                   now: datetime, ref_id: UUID | None = None, title: str | None = None,
                   body: str | None = None, pdf: bytes | None = None,
                   standard_ids: Sequence[UUID] = ()) -> Source:
        n, c = self._staff_notebook(actor_id, notebook_id)
        old = self.db.scalar(select(Source).where(Source.notebook_id == n.id,
                                                  Source.client_key == client_key))
        if old is not None:
            return old
        if kind not in KINDS:
            raise Refused("kind must be one of " + ", ".join(KINDS))
        current = self._sources(n.id, enabled_only=False)
        if len(current) >= MAX_SOURCES:
            raise Refused("too_many_sources")
        passages: list[nb.Passage] = []
        page_of: list[int] = []
        ref_version: int | None = None
        sids: list[UUID] = []
        if kind == "lesson":
            if ref_id is None:
                raise Refused("lesson id needed")
            lesson = self.lessons.lesson_text(n.class_id, ref_id)
            if lesson is None or lesson.organisation_id != c.organisation_id:
                raise NotFound("lesson")  # only lessons released to this class
            for s in lesson.sections:
                for p in nb.split_passages(f"{s.heading}\n{s.body}" if s.heading else s.body):
                    passages.append(nb.Passage(f"p{len(passages) + 1}", p.text))
            t, lang, ref_version, sids = (lesson.title, lesson.language, lesson.version,
                                          list(lesson.standard_ids))
        elif kind == "resource":
            if ref_id is None:
                raise Refused("resource id needed")
            r = self.resources.text_resource(actor_id, ref_id)
            if r is None or r.organisation_id != c.organisation_id:
                raise NotFound("resource")
            passages = nb.split_passages(r.body)
            t, lang, ref_version, sids = r.title, r.language, r.version, list(r.standard_ids)
        elif kind == "standard":
            sids = list(dict.fromkeys(standard_ids))[:20]
            lines = self.standards.lines(sids, n.language)
            if not lines:
                raise Refused("no standards found")
            passages = [nb.Passage(f"p{i + 1}", line) for i, line in enumerate(lines)]
            t = title or ("المعايير" if n.language == "ar" else "Standards")
            lang = n.language
        elif kind == "pdf":
            if not pdf:
                raise Refused("pdf file needed")
            try:
                pages = pdf_text.pdf_pages(pdf)
            except pdf_text.PdfRefused as exc:
                raise Refused(str(exc)) from None
            for pg in pages:  # masked like a note: a PDF can carry names and numbers too
                for p in nb.split_passages(_mask_note(pg.text)):
                    passages.append(nb.Passage(f"p{len(passages) + 1}", p.text))
                    page_of.append(pg.number)
            passages = passages[:nb.MAX_PASSAGES_PER_SOURCE]
            t = title or ("ملف PDF" if n.language == "ar" else "PDF")
            lang, ref_version = n.language, len(pages)
        else:
            text = (body or "").strip()
            if not text or len(text) > MAX_NOTE_CHARS:
                raise Refused(f"note must be 1 to {MAX_NOTE_CHARS} characters")
            passages = nb.split_passages(_mask_note(text))
            t = title or ("ملاحظات المعلم" if n.language == "ar" else "Teacher's notes")
            lang = n.language
        if not passages:
            raise Refused("source has no text")
        chars = sum(len(p.text) for p in passages)
        if chars + sum(s.chars for s in current) > MAX_NOTEBOOK_CHARS:
            raise Refused("notebook_too_long")
        row = Source(organisation_id=n.organisation_id, notebook_id=n.id, client_key=client_key,
                     kind=kind, ref_id=ref_id, ref_version=ref_version,
                     title=(title or t).strip()[:MAX_TITLE] or t[:MAX_TITLE], language=lang,
                     passages=[{"id": p.passage_id, "text": p.text,
                                **({"page": str(page_of[i])} if kind == "pdf" else {})}
                               for i, p in enumerate(passages)],
                     standard_ids=[str(x) for x in sids], chars=chars, enabled=True,
                     added_by=actor_id, added_at=now)
        n.updated_at = now
        self.db.add(row)
        self.db.flush()
        return row

    def _own_source(self, actor_id: UUID, notebook_id: UUID, source_id: UUID) -> Source:
        n, _ = self._staff_notebook(actor_id, notebook_id)
        s = self.db.get(Source, source_id)
        if s is None or s.notebook_id != n.id or s.removed_at is not None:
            raise NotFound("source")
        return s

    def set_source_enabled(self, actor_id: UUID, notebook_id: UUID, source_id: UUID,
                           enabled: bool) -> Source:
        s = self._own_source(actor_id, notebook_id, source_id)
        s.enabled = enabled
        self.db.flush()
        return s

    def remove_source(self, actor_id: UUID, notebook_id: UUID, source_id: UUID,
                      now: datetime) -> Source:
        s = self._own_source(actor_id, notebook_id, source_id)
        s.removed_at = now
        self.db.flush()
        return s

    def source_passages(self, actor_id: UUID, pupil_id: UUID | None, notebook_id: UUID,
                        source_id: UUID) -> dict[str, Any]:
        """The passages of one source, so a reader can check a citation in context."""
        n, _ = self._reader(actor_id, pupil_id, notebook_id)
        s = self.db.get(Source, source_id)
        if s is None or s.notebook_id != n.id or s.removed_at is not None or \
                (pupil_id is not None and not s.enabled):
            raise NotFound("source")
        return {**source_json(s, staff=pupil_id is None), "passages": s.passages}

    def _texts(self, n: Notebook) -> tuple[list[nb.SourceText], dict[str, str]]:
        """Enabled sources as labelled texts for a prompt, and label -> source id."""
        texts, labels = [], {}
        for i, s in enumerate(self._sources(n.id, enabled_only=True)):
            lab = f"S{i + 1}"
            labels[lab] = str(s.id)
            texts.append(nb.SourceText(lab, s.title, tuple(
                nb.Passage(p["id"], p["text"]) for p in s.passages)))
        return texts, labels

    def find(self, actor_id: UUID, pupil_id: UUID | None, notebook_id: UUID,
             query: str) -> list[dict[str, Any]]:
        """Search the notebook's sources by shared words (no AI)."""
        n, _ = self._reader(actor_id, pupil_id, notebook_id)
        texts, labels = self._texts(n)
        return self._passage_refs(texts, labels, nb.rank_passages(texts, query[:300], 8))

    def _passage_refs(self, texts: Sequence[nb.SourceText], labels: dict[str, str],
                      refs: Iterable[tuple[str, str] | tuple[str, str, int]]
                      ) -> list[dict[str, Any]]:
        by = {(t.label, p.passage_id): (t.title, p.text) for t in texts for p in t.passages}
        out = []
        for r in refs:
            lab, pid = r[0], r[1]
            title, text = by[(lab, pid)]
            out.append({"source_id": labels[lab], "source_title": title, "passage": pid,
                        "text": text})
        return out

    # ---- chat ------------------------------------------------------------------------------

    def _asked_today(self, asker_id: UUID, now: datetime) -> int:
        n = self.db.scalar(select(func.count()).select_from(Turn).where(
            Turn.asked_by == asker_id, Turn.created_at >= _today_start(now),
            # A model call that ended in the fixed safety reply counts too.
            or_(Turn.outcome.in_(MODEL_CALLED),
                and_(Turn.outcome == "safety", Turn.model != "none"))))
        return int(n or 0)

    def ask(self, asker_id: UUID, pupil_id: UUID | None, notebook_id: UUID, question: str, *,
            client_key: str, now: datetime, language: str) -> dict[str, Any]:
        """A question to the notebook. Answered by AI only where allowed and with checked
        citations; otherwise the closest passages (no AI). Always logged."""
        if language not in LANGS:
            raise Refused("language must be ar or en")
        n, c = self._reader(asker_id, pupil_id, notebook_id)
        old = self.db.scalar(select(Turn).where(Turn.asked_by == asker_id,
                                                Turn.client_key == client_key))
        if old is not None:
            return self._turn_json(old)
        q = question.strip()
        if not q:
            raise Refused("empty")
        mode = n.pupil_mode if pupil_id is not None else "explain"
        if mode == "explain" and pupil_id is not None and \
                self.setting(ss.EXPLAIN_MODE_ALLOWED.key, n.class_id) is not True:
            mode = "guide"  # the school switched explain mode off after the teacher chose it
        masked, _ = mask_work(q[:nb.MAX_QUESTION_CHARS])
        texts, labels = self._texts(n)
        row = Turn(organisation_id=n.organisation_id, notebook_id=n.id, class_id=n.class_id,
                   pupil_id=pupil_id, asked_by=asker_id, client_key=client_key,
                   language=language, mode=mode, question=masked, points=[], closest=[],
                   prompt_version=nb.PROMPT_VERSION, model="none", created_at=now,
                   expires_at=now + timedelta(days=self._int(cs.LOG_DAYS.key, n.class_id)))

        def done(outcome: str, reason: str | None = None,
                 closest: Iterable[tuple[str, str]] | None = None) -> dict[str, Any]:
            if closest is None:
                closest = [(lab, pid) for lab, pid, _ in nb.rank_passages(texts, masked, 3)]
            row.outcome, row.reason = outcome, reason
            row.closest = [{"source_id": labels[lab], "passage": pid} for lab, pid in closest]
            self.db.add(row)
            self.db.flush()
            return self._turn_json(row)

        if pupil_id is not None:
            row.screen_version = safety_screen.SCREEN_VERSION
            screened = safety_screen.screen(q)
            if screened.flagged:
                line = self.setting(cs.SAFETY_HELPLINE.key, n.class_id)
                row.follow_up = safety_screen.safety_reply(
                    language, line if isinstance(line, str) else "")
                out = done("safety", screened.reason, closest=[])
                sg.raise_flag(self.db, sg.FlagSource.AI_TUTOR, [pupil_id],
                              sg.FlagReason(screened.reason or "distress"),
                              sg.ExcerptRef("study.turn", row.id),
                              organisation_id=n.organisation_id)
                return out
        decision = self._decide(n.class_id, pupil_id)
        if not decision.allowed:
            row.question = None  # not sent anywhere: keep nothing the pupil wrote
            return done("refused", decision.reason.value if decision.reason else None)
        if pupil_id is not None and hazards.asks(q):
            row.follow_up = hazards.reply(language)
            return done("safety", hazards.REASON, closest=[])
        if not texts:
            return done("not_covered", "no_sources", closest=[])
        why_not = self._model_ok(n.class_id)
        if why_not is not None or self.provider is None:
            return done("fell_back", why_not or "no_provider")
        cap_key = ss.PUPIL_CHATS_PER_DAY.key if pupil_id is not None else cs.DRAFTS_PER_DAY.key
        if self._asked_today(asker_id, now) >= self._int(cap_key, n.class_id):
            return done("capped", "daily_cap")
        earlier = self.db.scalars(select(Turn).where(
            Turn.notebook_id == n.id, Turn.asked_by == asker_id, Turn.outcome == "served")
            .order_by(Turn.created_at.desc()).limit(2))
        hist = tuple((t.question or "", " ".join(p["text"] for p in t.points))
                     for t in reversed(list(earlier)))
        brief = nb.ChatBrief(language, c.grade, mode, tuple(texts), masked, hist)
        res = nb.chat(self.provider, brief)
        row.model, row.tokens_in, row.tokens_out = res.model[:48], res.tokens_in, res.tokens_out
        if res.outcome == "served" and res.answer is not None:
            row.points = [{"text": p.text, "cites": [
                {"source_id": labels[x.source], "passage": x.passage, "quote": x.quote}
                for x in p.cites]} for p in res.answer.points]
            row.follow_up = res.answer.follow_up
            return done("served", None, closest=[])
        if res.outcome == "hazard" and pupil_id is not None:
            row.follow_up = hazards.reply(language)
            return done("safety", res.reason, closest=[])
        if res.outcome == "not_covered":
            row.follow_up = nb.NOT_COVERED[language]
            return done("not_covered", res.reason, closest=res.closest)
        return done("rejected" if res.outcome in ("rejected", "hazard") else "fell_back",
                    res.reason, closest=res.closest)

    def _turn_json(self, t: Turn) -> dict[str, Any]:
        titles = {str(s.id): s.title for s in self._sources(t.notebook_id, enabled_only=False)}
        texts = {(str(s.id), p["id"]): p["text"]
                 for s in self._sources(t.notebook_id, enabled_only=False) for p in s.passages}
        return {
            "id": str(t.id), "question": t.question, "outcome": t.outcome, "reason": t.reason,
            "mode": t.mode, "language": t.language, "created_at": t.created_at,
            "ai": t.outcome == "served",
            "notice": notice("study_space", t.language) if t.outcome == "served" else None,
            "points": [{"text": p["text"], "cites": [
                {**x, "source_title": titles.get(x["source_id"], "")} for x in p["cites"]]}
                for p in t.points],
            "follow_up": t.follow_up,
            "closest": [{**x, "source_title": titles.get(x["source_id"], ""),
                         "text": texts.get((x["source_id"], x["passage"]), "")}
                        for x in t.closest],
        }

    def turns(self, asker_id: UUID, pupil_id: UUID | None,
              notebook_id: UUID) -> list[dict[str, Any]]:
        """The asker's own chat in this notebook, oldest first (last 40)."""
        n, _ = self._reader(asker_id, pupil_id, notebook_id)
        rows = list(self.db.scalars(select(Turn).where(
            Turn.notebook_id == n.id, Turn.asked_by == asker_id)
            .order_by(Turn.created_at.desc()).limit(40)))
        return [self._turn_json(t) for t in reversed(rows)]

    # ---- study tools -----------------------------------------------------------------------

    def _tools_today(self, teacher_id: UUID, now: datetime) -> int:
        n = self.db.scalar(select(func.count()).select_from(Output).where(
            Output.requested_by == teacher_id, Output.requested_at >= _today_start(now),
            Output.model != "none"))
        return int(n or 0)

    def request_output(self, actor_id: UUID, notebook_id: UUID, kind: str, *, client_key: str,
                       now: datetime, language: str, focus: str = "") -> Output:
        """A study tool drafted by AI from the enabled sources, for the teacher to edit and
        share. Refused (with a reason) when the copilot is not allowed or no model may run."""
        n, c = self._staff_notebook(actor_id, notebook_id)
        old = self.db.scalar(select(Output).where(Output.requested_by == actor_id,
                                                  Output.client_key == client_key))
        if old is not None:
            return old
        if kind not in nb.KINDS:
            raise Refused("kind must be one of " + ", ".join(nb.KINDS))
        if language not in LANGS:
            raise Refused("language must be ar or en")
        texts, labels = self._texts(n)
        if not texts:
            raise Refused("no_sources")
        decision = self._decide(n.class_id, None)
        if not decision.allowed:
            raise Refused(decision.reason.value if decision.reason else "not_available")
        why_not = self._model_ok(n.class_id)
        if why_not is not None or self.provider is None:
            raise Refused(why_not or "no_provider")
        if self._tools_today(actor_id, now) >= self._int(ss.STUDIO_PER_DAY.key, n.class_id):
            raise Refused("daily_cap")
        masked_focus = _mask_note(focus.strip()[:MAX_FOCUS])
        res = nb.make_studio(self.provider, nb.StudioBrief(kind, language, c.grade,
                                                           tuple(texts), masked_focus))
        content = _map_cites(res.content, labels) if res.content else None
        row = Output(organisation_id=n.organisation_id, notebook_id=n.id, client_key=client_key,
                     kind=kind, language=language,
                     status="draft" if res.outcome == "served" else "failed",
                     reason=res.reason, focus=masked_focus or None, content=content,
                     ai_content=content, source_ids=list(labels.values()), dropped=res.dropped,
                     prompt_version=nb.PROMPT_VERSION, model=res.model[:48],
                     tokens_in=res.tokens_in, tokens_out=res.tokens_out,
                     requested_by=actor_id, requested_at=now)
        self.db.add(row)
        self.db.flush()
        return row

    def _staff_output(self, actor_id: UUID, output_id: UUID) -> tuple[Output, Notebook]:
        o = self.db.get(Output, output_id)
        if o is None:
            raise NotFound("output")
        n, _ = self._staff_notebook(actor_id, o.notebook_id)
        return o, n

    def edit_output(self, actor_id: UUID, output_id: UUID, content: dict[str, Any]) -> Output:
        """The teacher's edited version. Citations are re-checked against the notebook's
        sources (the teacher's own words pass the quality gate); uncited items are dropped."""
        o, n = self._staff_output(actor_id, output_id)
        if o.status not in ("draft", "shared"):
            raise Refused("only drafts and shared tools can be edited")
        sources = self._sources(n.id, enabled_only=False)
        to_label = {str(s.id): f"S{i + 1}" for i, s in enumerate(sources)}
        to_id = {v: k for k, v in to_label.items()}
        texts = [nb.SourceText(to_label[str(s.id)], s.title, tuple(
            nb.Passage(p["id"], p["text"]) for p in s.passages)) for s in sources]
        try:
            checked, _ = nb.recheck_content(o.kind, _map_cites(content, to_label), o.language,
                                            texts)
        except ValueError as exc:
            raise Refused(f"edit_rejected:{exc}") from exc
        o.content = _map_cites(checked, to_id)
        before, after = _flatten(o.ai_content), _flatten(o.content)
        o.edit_share = round(1 - difflib.SequenceMatcher(None, before, after).ratio(), 3)
        self.db.flush()
        return o

    def share_output(self, actor_id: UUID, output_id: UUID, now: datetime) -> Output:
        o, _ = self._staff_output(actor_id, output_id)
        if o.status not in ("draft", "withdrawn") or o.content is None:
            raise Refused("only a draft or withdrawn tool can be shared")
        o.status, o.shared_by, o.shared_at = "shared", actor_id, now
        if o.edit_share is None:
            o.edit_share = 0.0
        self.db.flush()
        return o

    def withdraw_output(self, actor_id: UUID, output_id: UUID, now: datetime) -> Output:
        o, _ = self._staff_output(actor_id, output_id)
        if o.status != "shared":
            raise Refused("only a shared tool can be withdrawn")
        o.status, o.withdrawn_at = "withdrawn", now
        self.db.flush()
        return o

    def output(self, actor_id: UUID, pupil_id: UUID | None, output_id: UUID) -> dict[str, Any]:
        o = self.db.get(Output, output_id)
        if o is None:
            raise NotFound("output")
        n, _ = self._reader(actor_id, pupil_id, o.notebook_id)
        if pupil_id is not None and o.status != "shared":
            raise NotFound("output")
        titles = {str(s.id): s.title for s in self._sources(n.id, enabled_only=False)}
        return output_json(o, titles, staff=pupil_id is None, full=True)

    # ---- flashcard review (pupils) ---------------------------------------------------------

    def _pupil_cards(self, pupil_id: UUID, output_id: UUID) -> tuple[Output, list[dict[str,
                                                                                      Any]]]:
        o = self.db.get(Output, output_id)
        if o is None or o.kind != "flashcards" or o.status != "shared" or o.content is None:
            raise NotFound("output")
        self._pupil_notebook(pupil_id, o.notebook_id)
        return o, list(o.content.get("cards", []))

    def due_cards(self, pupil_id: UUID, output_id: UUID, now: datetime) -> dict[str, Any]:
        """The pupil's cards due today (new cards are due at once), in card order."""
        o, cards = self._pupil_cards(pupil_id, output_id)
        today = doha_date(now)
        states = {r.card_id: r for r in self.db.scalars(select(CardReview).where(
            CardReview.output_id == o.id, CardReview.pupil_id == pupil_id))}
        due, later = [], 0
        for card in cards:
            st = states.get(card["card_id"])
            if st is None or st.due_on <= today:
                due.append({**card, "box": st.box if st else 1, "new": st is None})
            else:
                later += 1
        return {"output_id": str(o.id), "method": review.METHOD_VERSION, "due": due,
                "later": later, "total": len(cards)}

    def review_card(self, pupil_id: UUID, output_id: UUID, card_id: str, result: str, *,
                    client_key: str, now: datetime) -> dict[str, Any]:
        o, cards = self._pupil_cards(pupil_id, output_id)
        if card_id not in {c["card_id"] for c in cards}:
            raise NotFound("card")
        today = doha_date(now)
        row = self.db.scalar(select(CardReview).where(
            CardReview.output_id == o.id, CardReview.card_id == card_id,
            CardReview.pupil_id == pupil_id))
        if row is not None and row.last_key == client_key:
            return card_review_json(row)
        state = review.first(today) if row is None else review.CardState(
            row.box, row.due_on, row.reviews, row.lapses)
        try:
            nxt = review.step(state, result, today)
        except ValueError as exc:
            raise Refused(str(exc)) from exc
        if row is None:
            row = CardReview(organisation_id=o.organisation_id, output_id=o.id,
                             card_id=card_id, pupil_id=pupil_id, box=1, due_on=today,
                             reviews=0, lapses=0, last_result=result, last_key=client_key,
                             last_at=now)
            self.db.add(row)
        row.box, row.due_on, row.reviews, row.lapses = (nxt.box, nxt.due_on, nxt.reviews,
                                                        nxt.lapses)
        row.last_result, row.last_key, row.last_at = result, client_key, now
        self.db.flush()
        return card_review_json(row)

    # ---- for the teacher -------------------------------------------------------------------

    def insights(self, actor_id: UUID, notebook_id: UUID) -> dict[str, Any]:
        """What pupils needed from this notebook: questions the sources could not answer, the
        passages answers leaned on most, and cards several pupils found hard (never who)."""
        n, _ = self._staff_notebook(actor_id, notebook_id)
        turns = list(self.db.scalars(scoped(select(Turn).where(
            Turn.notebook_id == n.id, Turn.pupil_id.is_not(None)),
            Turn.organisation_id, [n.organisation_id]).order_by(Turn.created_at.desc())
            .limit(1000)))
        log_access(self.db, viewer_id=actor_id,
                   pupil_ids=sorted({t.pupil_id for t in turns if t.pupil_id}),
                   what="study.insights", organisation_id=n.organisation_id, object_id=n.id)
        sources = self._sources(n.id, enabled_only=False)
        titles = {str(s.id): s.title for s in sources}
        texts = {(str(s.id), p["id"]): p["text"] for s in sources for p in s.passages}
        cited: Counter[tuple[str, str]] = Counter()
        for t in turns:
            for p in t.points:
                for x in p["cites"]:
                    cited[(x["source_id"], x["passage"])] += 1
        unanswered = [{"question": t.question, "created_at": t.created_at,
                       "outcome": t.outcome} for t in turns
                      if t.outcome in ("not_covered", "fell_back", "rejected") and t.question]
        hard = []
        outs = self.db.scalars(select(Output).where(Output.notebook_id == n.id,
                                                    Output.kind == "flashcards"))
        for o in outs:
            rows = [(cid, int(k)) for cid, k in self.db.execute(
                select(CardReview.card_id, func.count()).where(
                    CardReview.output_id == o.id, CardReview.lapses > 0)
                .group_by(CardReview.card_id))]
            fronts = {c["card_id"]: c["front"] for c in (o.content or {}).get("cards", [])}
            hard += [{"output_id": str(o.id), "card_id": cid, "front": fronts.get(cid, ""),
                      "pupils": int(k)} for cid, k in rows if k >= HARD_CARD_MIN_PUPILS]
        return {
            "questions": len(turns),
            "pupils": len({t.pupil_id for t in turns}),
            "outcomes": dict(Counter(t.outcome for t in turns)),
            "unanswered": unanswered[:30],
            "top_passages": [{"source_id": sid, "source_title": titles.get(sid, ""),
                              "passage": pid, "text": texts.get((sid, pid), ""), "count": k}
                             for (sid, pid), k in cited.most_common(8)],
            "hard_cards": sorted(hard, key=lambda h: -h["pupils"])[:10],
        }

    def questions(self, actor_id: UUID, notebook_id: UUID) -> list[dict[str, Any]]:
        """Pupils' questions in this notebook, for its class staff (newest first)."""
        n, _ = self._staff_notebook(actor_id, notebook_id)
        rows = list(self.db.scalars(scoped(select(Turn).where(
            Turn.notebook_id == n.id, Turn.pupil_id.is_not(None)),
            Turn.organisation_id, [n.organisation_id]).order_by(Turn.created_at.desc())
            .limit(300)))
        log_access(self.db, viewer_id=actor_id,
                   pupil_ids=sorted({r.pupil_id for r in rows if r.pupil_id}),
                   what="study.questions", organisation_id=n.organisation_id, object_id=n.id)
        return [{**self._turn_json(r), "pupil_id": str(r.pupil_id)} for r in rows]


def notebook_json(n: Notebook) -> dict[str, Any]:
    return {"id": str(n.id), "class_id": str(n.class_id), "title": n.title,
            "language": n.language, "pupil_mode": n.pupil_mode, "shared": n.shared,
            "updated_at": n.updated_at}


def source_json(s: Source, *, staff: bool) -> dict[str, Any]:
    out = {"id": str(s.id), "kind": s.kind, "title": s.title, "language": s.language,
           "passages": len(s.passages), "chars": s.chars, "enabled": s.enabled,
           "standard_ids": s.standard_ids}
    if staff:
        out |= {"ref_id": str(s.ref_id) if s.ref_id else None, "ref_version": s.ref_version,
                "added_at": s.added_at}
    return out


def output_json(o: Output, titles: dict[str, str], *, staff: bool,
                full: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {"id": str(o.id), "kind": o.kind, "language": o.language,
                           "status": o.status, "requested_at": o.requested_at,
                           "shared_at": o.shared_at,
                           "notice": notice("study_space", o.language)}
    if staff:
        out |= {"reason": o.reason, "dropped": o.dropped, "edit_share": o.edit_share,
                "model": o.model, "focus": o.focus}
    if full and o.content is not None:
        out["content"] = o.content
        out["source_titles"] = titles
    return out


def card_review_json(r: CardReview) -> dict[str, Any]:
    return {"card_id": r.card_id, "box": r.box, "due_on": r.due_on.isoformat(),
            "reviews": r.reviews, "last_result": r.last_result}
