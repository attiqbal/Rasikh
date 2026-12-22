"""Transcripts of oral checks (B7, item 33): what a pupil said, as the class teacher confirms it.

The teacher either types it, or records the pupil on their own device and asks the server's
speech engine for a draft (`app.modules.speech`: open-source Whisper on Rasikh's own server by
default, swappable, off unless the operator sets it up). Every draft is edited or accepted by the
teacher before anything is kept; a draft that is not confirmed is never stored.

Rules (each one is a test):
- Only a teacher of the class, only for a pupil with a result on a live oral check.
- A draft needs B9's gate for the class feature `oral_transcribe` (authority, school, the
  teacher's switch, the minimum grade and the parent's yes), checked for every pupil every time.
- An engine that is not on Rasikh's own servers also needs the authority's permission to send
  children's data outside Qatar.
- Audio is never stored; who asked for a draft of whose voice is written to the pupil's access log.
- A transcript never changes an outcome or a score (invariant 1), and never leaves the school:
  not in a pack, a report, a prompt or the pupil's profile. Staff of the class only.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select

from app.modules.contracts.ai_access import AiFeature, ai_allowed
from app.modules.contracts.privacy import log_access
from app.modules.evidence_pack.models import Check, CheckResult, OralTranscript
from app.modules.evidence_pack.outcomes import Kind
from app.modules.evidence_pack.service import EvidenceService, NotFound, Refused
from app.modules.speech import engine as speech

METHOD_VERSION = "oral-transcript-v1"  # teacher-confirmed; the engine is stored beside it
TEXT_MAX = 4000
TYPED = "typed"
TRANSFER_PERMITTED_KEY = "feedback.ai_transfer_permitted"


class SpeechRefused(Refused):
    """A draft was refused; `code` is shown to the teacher (screens have wording for each)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass
class OralTranscripts:
    evidence: EvidenceService
    transcriber: speech.Transcriber

    @property
    def db(self) -> Any:
        return self.evidence.db

    def _oral_check(self, actor_id: UUID, check_id: UUID) -> Check:
        c = self.evidence._check(check_id)
        self.evidence._require_teacher(actor_id, c.class_id)
        if c.kind != Kind.ORAL.value:
            raise NotFound("oral check")
        return c

    def _pupils(self, c: Check) -> list[UUID]:
        return sorted(set(self.db.scalars(select(CheckResult.pupil_id).where(
            CheckResult.check_id == c.id, CheckResult.superseded_at.is_(None)))), key=str)

    def _row(self, c: Check, pupil_id: UUID) -> OralTranscript | None:
        row: OralTranscript | None = self.db.scalar(select(OralTranscript).where(
            OralTranscript.check_id == c.id, OralTranscript.pupil_id == pupil_id))
        return row

    def _engine_ready(self, c: Check) -> str | None:
        """None when this server can make drafts for this class, else the reason it cannot."""
        if self.transcriber.engine == "off":
            return "no_engine"
        if not self.transcriber.on_premises:
            chain = self.evidence.directory.scope_chain(c.class_id)
            if self.evidence._setting(TRANSFER_PERMITTED_KEY, chain) is not True:
                return "no_transfer_permission"
        return None

    @staticmethod
    def _view(t: OralTranscript | None) -> dict[str, Any] | None:
        if t is None:
            return None
        return {"text": t.text, "language": t.language, "engine": t.engine, "edited": t.edited,
                "method_version": t.method_version, "confirmed_at": t.confirmed_at.isoformat()}

    def status(self, actor_id: UUID, check_id: UUID) -> dict[str, Any]:
        """Each pupil on the check: their confirmed transcript, and whether a draft may be made."""
        c = self._oral_check(actor_id, check_id)
        if c.voided_at is not None:
            raise NotFound("oral check")
        engine = self._engine_ready(c)
        pupils = self._pupils(c)
        out = []
        for p in pupils:
            gate = ai_allowed(self.db, c.class_id, p, AiFeature.ORAL_TRANSCRIBE)
            reason = engine or (None if gate else str(gate.reason))
            out.append({"pupil_id": str(p), "draft_available": reason is None,
                        "draft_reason": reason, "transcript": self._view(self._row(c, p))})
        log_access(self.db, viewer_id=actor_id, pupil_ids=pupils, what="b7.oral_transcripts",
                   organisation_id=c.organisation_id, object_id=c.id)
        return {"check_id": str(c.id), "engine": self.transcriber.engine,
                "max_seconds": speech.MAX_AUDIO_SECONDS, "pupils": out,
                "method_version": METHOD_VERSION}

    def _live_pupil(self, actor_id: UUID, check_id: UUID, pupil_id: UUID) -> Check:
        c = self._oral_check(actor_id, check_id)
        if c.voided_at is not None or pupil_id not in self._pupils(c):
            raise NotFound("pupil on this check")
        return c

    def draft(self, actor_id: UUID, check_id: UUID, pupil_id: UUID, *, audio: bytes,
              language: str) -> dict[str, Any]:
        """A speech-to-text draft for the teacher to edit. Nothing is stored but the access log."""
        c = self._live_pupil(actor_id, check_id, pupil_id)
        if language not in speech.LANGUAGES:
            raise SpeechRefused("language")
        reason = self._engine_ready(c)
        if reason:
            raise SpeechRefused(reason)
        gate = ai_allowed(self.db, c.class_id, pupil_id, AiFeature.ORAL_TRANSCRIBE)
        if not gate:
            raise SpeechRefused(str(gate.reason))
        try:
            speech.check_audio(audio)
            heard = self.transcriber.transcribe(audio, language)
        except speech.AudioRefused as exc:
            raise SpeechRefused(exc.code) from exc
        except speech.SpeechUnavailable as exc:
            raise SpeechRefused("no_engine") from exc
        finally:
            del audio  # the only copy this module holds; nothing is written anywhere
        log_access(self.db, viewer_id=actor_id, pupil_ids=[pupil_id], what="b7.oral_draft",
                   organisation_id=c.organisation_id, object_id=c.id)
        return {"pupil_id": str(pupil_id), "draft": heard.text[:TEXT_MAX],
                "language": heard.language, "seconds": heard.seconds, "engine": heard.engine,
                "empty": not heard.text}

    def confirm(self, actor_id: UUID, check_id: UUID, pupil_id: UUID, *, text: str,
                language: str, engine: str, edited: bool, now: datetime) -> dict[str, Any]:
        """Keep the teacher's confirmed words. Saving the same words again changes nothing."""
        c = self._live_pupil(actor_id, check_id, pupil_id)
        text = text.strip()
        if not 1 <= len(text) <= TEXT_MAX:
            raise Refused(f"a transcript is 1 to {TEXT_MAX} characters")
        if language not in speech.LANGUAGES:
            raise Refused("language must be ar or en")
        if engine not in (TYPED, self.transcriber.engine) or engine == "off":
            raise Refused("unknown engine: use 'typed' or the server's speech engine")
        row = self._row(c, pupil_id)
        if row is None:
            row = OralTranscript(check_id=c.id, organisation_id=c.organisation_id,
                                 pupil_id=pupil_id)
            self.db.add(row)
        elif (row.text, row.language, row.engine, row.edited) == (text, language, engine,
                                                                    edited):
            return self._view(row) or {}
        row.text, row.language, row.engine, row.edited = text, language, engine, edited
        row.method_version, row.confirmed_by, row.confirmed_at = METHOD_VERSION, actor_id, now
        self.db.flush()
        return self._view(row) or {}

    def remove(self, actor_id: UUID, check_id: UUID, pupil_id: UUID) -> None:
        c = self._live_pupil(actor_id, check_id, pupil_id)
        row = self._row(c, pupil_id)
        if row is not None:
            self.db.delete(row)
            self.db.flush()
