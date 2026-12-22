"""The prompt studio, as a service (AI subject, B11).

A pupil runs a prompt only when B9 allows it (`ai_subject_genai`: authority, school, the class
teacher's switch, the parent's yes, never below Grade 8). Class staff may run it on the class
screen for any grade (the AI subject's "teacher operated" mode) under the copilot's gate. Every
run is logged, with the prompt version and the checklist version (invariant 3). A pupil message
that sounds like distress is not sent anywhere: the pupil gets the safety reply and the school's
welfare lead gets a flag (as the study space does). Nothing here is marked or reported.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.modules.ai_gateway import hazards, safety_screen
from app.modules.ai_gateway import prompt_studio as ps
from app.modules.ai_gateway.feedback_drafts import mask_work
from app.modules.ai_gateway.provider import AIProvider
from app.modules.ai_lab import settings as als
from app.modules.ai_lab.models import PromptRun
from app.modules.contracts import safeguarding as sg
from app.modules.contracts.ai_access import AiFeature, ai_allowed
from app.modules.copilot import access
from app.modules.copilot import settings as cs
from app.modules.copilot.ports import Directory
from app.modules.policy.registry import Value
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.schools.service import SchoolClass
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

STAFF = (Role.TEACHER, Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
LEADERS = (Role.SCHOOL_LEADER, Role.SCHOOL_ADMIN)
DOHA = timezone(timedelta(hours=3))
LANGS = ("ar", "en")
MODEL_CALLED = ("served", "refused_by_model", "rejected")


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


def _today_start(now: datetime) -> datetime:
    return now.astimezone(DOHA).replace(hour=0, minute=0, second=0, microsecond=0)


def challenges_json(language: str) -> list[dict[str, Any]]:
    other = "en" if language == "ar" else "ar"
    return [{"id": c.id, "title": c.title.get(language) or c.title[other],
             "goal": c.goal.get(language) or c.goal[other],
             "material": (c.material.get(language) or c.material[other]) if c.material else None}
            for c in ps.CHALLENGES]


def run_json(r: PromptRun) -> dict[str, Any]:
    return {"id": str(r.id), "challenge": r.challenge, "language": r.language,
            "prompt": r.prompt, "checks": r.checks, "reply": r.reply, "outcome": r.outcome,
            "reason": r.reason, "pupil_id": str(r.pupil_id) if r.pupil_id else None,
            "prompt_version": r.prompt_version, "created_at": r.created_at.isoformat()}


@dataclass
class PromptStudio:
    db: Session
    directory: Directory
    settings_store: SettingStore
    provider: AIProvider | None
    model_in_qatar: bool = False
    _chains: dict[UUID, ScopeChain] = field(default_factory=dict)

    # ---- authorisation (invariant 7) -------------------------------------------------------

    def _class(self, class_id: UUID) -> SchoolClass:
        c = self.directory.school_class(class_id)
        if c is None:
            raise NotFound("class")
        return c

    def _is_staff(self, actor_id: UUID, c: SchoolClass) -> bool:
        for m in self.directory.memberships_for(actor_id):
            if m.organisation_id != c.organisation_id or m.role not in STAFF:
                continue
            if m.scope_level is Level.CLASS and m.scope_id == c.id:
                return True
            if m.scope_level is Level.SCHOOL and m.role in LEADERS:
                return True
        return False

    def _who(self, actor_id: UUID, pupil_id: UUID | None, class_id: UUID) -> SchoolClass:
        c = self._class(class_id)
        if pupil_id is None:
            if not self._is_staff(actor_id, c):
                raise NotFound("class")
        elif pupil_id not in set(self.directory.pupils_in(class_id)):
            raise NotFound("class")
        return c

    def _setting(self, key: str, class_id: UUID) -> Value:
        if class_id not in self._chains:
            self._chains[class_id] = self.directory.scope_chain(class_id)
        return access.setting(self.settings_store, key, self._chains[class_id])

    def _int(self, key: str, class_id: UUID) -> int:
        v = self._setting(key, class_id)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    # ---- what the screen needs -------------------------------------------------------------

    def studio(self, actor_id: UUID, pupil_id: UUID | None, class_id: UUID,
               language: str) -> dict[str, Any]:
        """The challenges and whether runs can reach a model now (no model call)."""
        c = self._who(actor_id, pupil_id, class_id)
        feature = AiFeature.AI_SUBJECT_GENAI if pupil_id is not None else AiFeature.COPILOT
        d = ai_allowed(self.db, c.id, pupil_id, feature)
        why = None if d.allowed else (d.reason.value if d.reason else "not_permitted")
        if why is None:
            why = self._model_ok(class_id)
        return {"challenges": challenges_json(language), "available": why is None,
                "reason": why, "checks": list(ps.CHECK_KEYS),
                "runs_per_day": self._int(als.RUNS_PER_DAY.key, class_id)}

    def _model_ok(self, class_id: UUID) -> str | None:
        if self.provider is None:
            return "no_provider"
        if not self.model_in_qatar and \
                self._setting(cs.TRANSFER_PERMITTED_KEY, class_id) is not True:
            return "no_transfer_permission"
        return None

    def _ran_today(self, asker_id: UUID, now: datetime) -> int:
        n = self.db.scalar(select(func.count()).select_from(PromptRun).where(
            PromptRun.asked_by == asker_id, PromptRun.created_at >= _today_start(now),
            # A model call that ended in the fixed safety reply counts too.
            or_(PromptRun.outcome.in_(MODEL_CALLED),
                and_(PromptRun.outcome == "safety", PromptRun.model != "none"))))
        return int(n or 0)

    # ---- a run -----------------------------------------------------------------------------

    def run(self, actor_id: UUID, pupil_id: UUID | None, class_id: UUID, *, challenge: str,
            prompt: str, language: str, client_key: str, now: datetime) -> dict[str, Any]:
        """Run one prompt. Idempotent on (asker, key): the same key gives the same run."""
        if language not in LANGS:
            raise Refused("language must be ar or en")
        if challenge not in ps.CHALLENGE_IDS:
            raise Refused("unknown challenge")
        c = self._who(actor_id, pupil_id, class_id)
        old = self.db.scalar(select(PromptRun).where(PromptRun.asked_by == actor_id,
                                                     PromptRun.client_key == client_key))
        if old is not None:
            return run_json(old)
        text = prompt.strip()
        if not text or len(text) > ps.MAX_PROMPT_CHARS:
            raise Refused(f"prompt must be 1 to {ps.MAX_PROMPT_CHARS} characters")
        masked, _ = mask_work(text)
        row = PromptRun(organisation_id=c.organisation_id, class_id=c.id, pupil_id=pupil_id,
                        asked_by=actor_id, client_key=client_key, challenge=challenge,
                        language=language, prompt=masked, checks=ps.prompt_checks(masked),
                        prompt_version=ps.PROMPT_VERSION, checks_version=ps.CHECKS_VERSION,
                        model="none", created_at=now,
                        expires_at=now + timedelta(days=self._int(cs.LOG_DAYS.key, c.id)))

        def done(outcome: str, reason: str | None = None) -> dict[str, Any]:
            row.outcome, row.reason = outcome, reason
            self.db.add(row)
            self.db.flush()
            return run_json(row)

        if pupil_id is not None:
            row.screen_version = safety_screen.SCREEN_VERSION
            screened = safety_screen.screen(text)
            if screened.flagged:
                line = self._setting(cs.SAFETY_HELPLINE.key, c.id)
                row.reply = safety_screen.safety_reply(language,
                                                       line if isinstance(line, str) else "")
                out = done("safety", screened.reason)
                sg.raise_flag(self.db, sg.FlagSource.AI_TUTOR, [pupil_id],
                              sg.FlagReason(screened.reason or "distress"),
                              sg.ExcerptRef("ai_lab.prompt_run", row.id),
                              organisation_id=c.organisation_id)
                return out
        feature = AiFeature.AI_SUBJECT_GENAI if pupil_id is not None else AiFeature.COPILOT
        decision = ai_allowed(self.db, c.id, pupil_id, feature)
        if not decision.allowed:
            row.prompt = None  # not sent anywhere: keep nothing the pupil wrote
            return done("refused", decision.reason.value if decision.reason else None)
        if pupil_id is not None and hazards.asks(text):
            row.reply = hazards.reply(language)
            return done("safety", hazards.REASON)
        why_not = self._model_ok(c.id)
        if why_not is not None or self.provider is None:
            return done("fell_back", why_not or "no_provider")
        if self._ran_today(actor_id, now) >= self._int(als.RUNS_PER_DAY.key, c.id):
            return done("capped", "daily_cap")
        res = ps.run(self.provider, masked, language)
        row.model, row.tokens_in, row.tokens_out = res.model[:48], res.tokens_in, res.tokens_out
        row.reply = res.reply
        return done(res.outcome, res.reason)

    # ---- reading runs ----------------------------------------------------------------------

    def mine(self, actor_id: UUID, pupil_id: UUID | None, class_id: UUID,
             now: datetime) -> list[dict[str, Any]]:
        self._who(actor_id, pupil_id, class_id)
        rows = self.db.scalars(select(PromptRun).where(
            PromptRun.asked_by == actor_id, PromptRun.class_id == class_id,
            PromptRun.expires_at > now).order_by(PromptRun.created_at.desc()).limit(30))
        return [run_json(r) for r in rows]

    def class_runs(self, actor_id: UUID, class_id: UUID, now: datetime) -> list[dict[str, Any]]:
        """The class's pupil runs, for the teacher's AI log (staff only)."""
        c = self._who(actor_id, None, class_id)
        rows = self.db.scalars(scoped(select(PromptRun), PromptRun.organisation_id,
                                      {c.organisation_id}).where(
            PromptRun.class_id == class_id, PromptRun.pupil_id.is_not(None),
            PromptRun.expires_at > now).order_by(PromptRun.created_at.desc()).limit(200))
        return [run_json(r) for r in rows]
