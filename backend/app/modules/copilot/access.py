"""B9's implementation of `contracts.ai_access` (D4: teachers allow or restrict AI per class).

The decision, stopping at the first refusal:
  1. authority permission: `ai.pupil_ai_permitted` for pupil features, `ai.copilot_permitted`
     for the copilot, `feedback.ai_permitted` for WS13 feedback drafts;
  2. the school's switch: `pupils.ai_help_enabled`, `ai.copilot_enabled`,
     `feedback.ai_drafts_enabled`;
  3. for pupil features (task tutor, ask-this-lesson, handwriting reading for B3,
     generative AI in AI-subject lessons for B11, which also never opens below Grade 8,
     the study space's notebook chat, and B7's draft transcripts of oral checks):
     the teacher's latest control for this class and feature. No control means restricted:
     AI reaches a class only once its teacher says yes;
  4. with a pupil: on the class roster, the class grade at or above `ai.pupil_min_grade`, and a
     parent's yes where `ai.pupil_needs_parent_consent` is on.
Feedback drafts keep WS13's own consent and transfer rules; only steps 1, 2 and the roster are
checked here for them.

Whether a model may be called at all (a provider is configured, the PDPPL transfer permission is
recorded or the model is in Qatar) is checked by the services, which fall back to the teacher's
own hints when it is not.
"""

from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts.ai_access import AiDecision, AiFeature, AiRefusal
from app.modules.copilot import settings as cs
from app.modules.copilot.models import ClassControl, PupilAiConsent
from app.modules.copilot.ports import Directory
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import ScopeChain, SettingStore
from app.modules.tenancy.query import scoped

CLASS_FEATURES = (AiFeature.TASK_TUTOR, AiFeature.ASK_LESSON, AiFeature.HANDWRITING_READ,
                  AiFeature.AI_SUBJECT_GENAI, AiFeature.STUDY_SPACE, AiFeature.ORAL_TRANSCRIBE)
# Generative AI in AI-subject lessons (B11) is never open below this grade, whatever an
# authority sets: Grade 8 pupils are 13 or 14 (D4: no open chat under 13).
GENAI_FLOOR_GRADE = 8

_STEPS: dict[AiFeature, tuple[str, str]] = {
    AiFeature.TASK_TUTOR: (cs.PUPIL_AI_PERMITTED.key, cs.SCHOOL_AI_HELP_KEY),
    AiFeature.ASK_LESSON: (cs.PUPIL_AI_PERMITTED.key, cs.SCHOOL_AI_HELP_KEY),
    AiFeature.HANDWRITING_READ: (cs.PUPIL_AI_PERMITTED.key, cs.SCHOOL_AI_HELP_KEY),
    AiFeature.AI_SUBJECT_GENAI: (cs.PUPIL_AI_PERMITTED.key, cs.SCHOOL_AI_HELP_KEY),
    AiFeature.STUDY_SPACE: (cs.PUPIL_AI_PERMITTED.key, cs.SCHOOL_AI_HELP_KEY),
    AiFeature.ORAL_TRANSCRIBE: (cs.PUPIL_AI_PERMITTED.key, cs.SCHOOL_AI_HELP_KEY),
    AiFeature.COPILOT: (cs.COPILOT_PERMITTED.key, cs.COPILOT_ENABLED.key),
    AiFeature.FEEDBACK_DRAFTS: (cs.FEEDBACK_PERMITTED_KEY, cs.FEEDBACK_ENABLED_KEY),
}


def setting(store: SettingStore, key: str, chain: ScopeChain) -> Value:
    loader.load()
    d = REGISTRY.get(key)
    others = {d.requires: store.records(d.requires, chain)} if d.requires else None
    return resolve(key, store.records(key, chain), others=others).value


def class_control(db: Session, organisation_id: UUID, class_id: UUID,
                  feature: str) -> ClassControl | None:
    return db.scalar(scoped(select(ClassControl).where(
        ClassControl.class_id == class_id, ClassControl.feature == feature),
        ClassControl.organisation_id, [organisation_id])
        .order_by(ClassControl.set_at.desc(), ClassControl.id.desc()).limit(1))


def parent_consent(db: Session, organisation_id: UUID, pupil_id: UUID) -> bool | None:
    row = db.scalar(scoped(select(PupilAiConsent).where(PupilAiConsent.pupil_id == pupil_id),
                           PupilAiConsent.organisation_id, [organisation_id])
                    .order_by(PupilAiConsent.decided_at.desc(), PupilAiConsent.id.desc())
                    .limit(1))
    return None if row is None else row.granted


def decide(db: Session, directory: Directory, store: SettingStore, class_id: UUID | None,
           pupil_id: UUID | None, feature: AiFeature) -> AiDecision:
    no = AiDecision
    if class_id is None:
        # Only the copilot can be asked outside a class, and then only with no school context
        # to check: refuse, so every AI call is tied to a school's settings.
        return no(False, AiRefusal.NOT_AVAILABLE)
    klass = directory.school_class(class_id)
    if klass is None:
        return no(False, AiRefusal.NOT_AVAILABLE)
    chain = directory.scope_chain(class_id)
    permit, school = _STEPS[feature]
    if setting(store, permit, chain) is not True:
        return no(False, AiRefusal.NOT_PERMITTED)
    if setting(store, school, chain) is not True:
        return no(False, AiRefusal.SCHOOL_OFF)
    if feature in CLASS_FEATURES:
        ctl = class_control(db, klass.organisation_id, class_id, feature.value)
        if ctl is None or not ctl.allowed:
            return no(False, AiRefusal.CLASS_RESTRICTED)
    if pupil_id is None:
        return AiDecision(True)
    if pupil_id not in set(directory.pupils_in(class_id)):
        return no(False, AiRefusal.NOT_IN_CLASS)
    if feature in CLASS_FEATURES:
        min_grade = setting(store, cs.PUPIL_MIN_GRADE.key, chain)
        if not isinstance(min_grade, int) or klass.grade < min_grade:
            return no(False, AiRefusal.UNDER_MIN_GRADE)
        if feature is AiFeature.AI_SUBJECT_GENAI and klass.grade < GENAI_FLOOR_GRADE:
            return no(False, AiRefusal.UNDER_MIN_GRADE)
        if setting(store, cs.PUPIL_PARENT_CONSENT.key, chain) is True and \
                parent_consent(db, klass.organisation_id, pupil_id) is not True:
            return no(False, AiRefusal.NO_PARENT_CONSENT)
    return AiDecision(True)


@dataclass
class SqlAiAccess:
    """Bound to `contracts.ai_access.ACCESS`. `context(db)` builds the directory and setting
    store for the caller's session, so the decision joins the caller's transaction."""

    context: Callable[[Session], tuple[Directory, SettingStore]]

    def ai_allowed(self, db: Session, class_id: UUID | None, pupil_id: UUID | None,
                   feature: AiFeature) -> AiDecision:
        directory, store = self.context(db)
        return decide(db, directory, store, class_id, pupil_id, AiFeature(feature))
