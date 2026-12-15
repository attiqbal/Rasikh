"""Anonymous parent and pupil surveys (B5, `survey-v1`): evidence for school rating criteria
4.2 (communicating with pupils and responding to their views) and 4.4 (the same for parents).

Safety rules kept by code (each tested):
- off unless the authority allows surveys (`feedback.surveys_allowed`) and the school turns them
  on (`feedback.surveys`);
- answers become counts per item and value straight away; no row links a person to an answer;
- no free text;
- results stay hidden until `feedback.min_group` people have answered;
- pupils in grade 7 or below (treated as under 13) answer only with a parent's survey consent;
- only school leaders see results, and only as aggregates.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.comms.ports import Directory
from app.modules.comms.service import LEADERS
from app.modules.comms.survey_models import Completion, Survey, SurveyConsent, Tally
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import SettingStore
from app.modules.tenancy.query import scoped
from app.modules.tenancy.scopes import Level

METHOD = "survey-v1"
UNDER_13_MAX_GRADE = 7  # no birth dates are kept; grade 7 or below is treated as under 13
MAX_DAYS_OPEN = 42
SCALE = {1: ("لا أوافق بشدة", "Strongly disagree"), 2: ("لا أوافق", "Disagree"),
         3: ("أوافق", "Agree"), 4: ("أوافق بشدة", "Strongly agree")}


@dataclass(frozen=True)
class Item:
    key: str
    ar: str
    en: str


# Arabic is drafted by Rasikh and needs native review.
ITEMS: dict[str, tuple[str, tuple[Item, ...]]] = {
    "pupils": ("4.2", (
        Item("p_listen", "يستمع معلّمي إلى أفكاري.", "My teachers listen to my ideas."),
        Item("p_improve", "يخبرني معلّمي كيف أحسّن عملي.",
             "My teachers tell me how to make my work better."),
        Item("p_talk", "أعرف مع من أتحدث إذا أقلقني شيء في المدرسة.",
             "I know who to talk to if something worries me at school."),
        Item("p_change", "تغيّر المدرسة أشياء عندما يقترحها الطلبة.",
             "The school changes things when pupils suggest them."),
    )),
    "parents": ("4.4", (
        Item("f_informed", "تُطلعني المدرسة جيدًا على تعلّم طفلي.",
             "The school keeps me well informed about my child's learning."),
        Item("f_home", "أعرف كيف أساعد طفلي في تعلّمه في البيت.",
             "I know how to help my child's learning at home."),
        Item("f_contact", "من السهل التواصل مع معلّمي طفلي.",
             "It is easy to contact my child's teachers."),
        Item("f_views", "تستمع المدرسة إلى آرائي وتستجيب لها.",
             "The school listens to my views and responds."),
        Item("f_times", "تصلني رسائل المدرسة في أوقات مناسبة.",
             "School messages reach me at reasonable times."),
    )),
}


class Forbidden(PermissionError):
    pass


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


@dataclass(frozen=True)
class SurveyService:
    db: Session
    directory: Directory
    settings_store: SettingStore

    def _setting(self, key: str, org: UUID) -> Value:
        loader.load()
        REGISTRY.get(key)
        return resolve(key, self.settings_store.records(
            key, self.directory.school_chain(org))).value

    def enabled(self, org: UUID) -> bool:
        return (self._setting("feedback.surveys_allowed", org) is True
                and self._setting("feedback.surveys", org) is True)

    def _min_group(self, org: UUID) -> int:
        v = self._setting("feedback.min_group", org)
        return max(5, v if isinstance(v, int) else 10)

    def _leader(self, actor_id: UUID, org: UUID) -> None:
        if not any(m.organisation_id == org and m.role in LEADERS
                   and m.scope_level is Level.SCHOOL
                   for m in self.directory.memberships_for(actor_id)):
            raise NotFound("school")

    # ---- leaders ---------------------------------------------------------------------------

    def open_survey(self, actor_id: UUID, org: UUID, *, audience: str, opens_at: datetime,
                    closes_at: datetime, client_key: str) -> Survey:
        self._leader(actor_id, org)
        existing = self.db.scalar(select(Survey).where(Survey.organisation_id == org,
                                                       Survey.client_key == client_key))
        if existing is not None:
            return existing
        if not self.enabled(org):
            raise Refused("surveys are off for this school")
        if audience not in ITEMS:
            raise Refused("audience must be pupils or parents")
        if not opens_at < closes_at <= opens_at + timedelta(days=MAX_DAYS_OPEN):
            raise Refused(f"a survey is open for at most {MAX_DAYS_OPEN} days")
        criterion, _ = ITEMS[audience]
        s = Survey(organisation_id=org, audience=audience, criterion=criterion, item_set=METHOD,
                   opens_at=opens_at, closes_at=closes_at, created_by=actor_id,
                   client_key=client_key)
        self.db.add(s)
        self.db.flush()
        return s

    def results(self, actor_id: UUID, org: UUID) -> list[dict[str, Any]]:
        self._leader(actor_id, org)
        rows = self.db.scalars(scoped(select(Survey), Survey.organisation_id, {org})
                               .order_by(Survey.opens_at.desc(), Survey.id))
        return [self._result(s) for s in rows]

    def _result(self, s: Survey) -> dict[str, Any]:
        n = len(list(self.db.scalars(select(Completion.id).where(Completion.survey_id == s.id))))
        need = self._min_group(s.organisation_id)
        out: dict[str, Any] = {
            "id": str(s.id), "audience": s.audience, "criterion": s.criterion,
            "method_version": s.item_set, "opens_at": s.opens_at.isoformat(),
            "closes_at": s.closes_at.isoformat(), "answered": n, "min_group": need,
            "items": None}
        if n < need:
            return out  # hidden: too few answers to keep them anonymous
        counts: dict[str, dict[int, int]] = {}
        for t in self.db.scalars(select(Tally).where(Tally.survey_id == s.id)):
            counts.setdefault(t.item, {})[t.value] = t.count
        out["items"] = [{
            "key": it.key, "ar": it.ar, "en": it.en,
            "counts": {str(v): counts.get(it.key, {}).get(v, 0) for v in SCALE},
            "agree_share": _agree(counts.get(it.key, {}))}
            for it in ITEMS[s.audience][1]]
        return out

    # ---- respondents -----------------------------------------------------------------------

    def _open(self, org: UUID, audience: str, now: datetime) -> list[Survey]:
        if not self.enabled(org):
            return []
        return list(self.db.scalars(scoped(select(Survey).where(
            Survey.audience == audience, Survey.opens_at <= now, Survey.closes_at > now),
            Survey.organisation_id, {org}).order_by(Survey.opens_at)))

    def _todo(self, user_id: UUID, surveys: Sequence[Survey]) -> list[dict[str, Any]]:
        done = set(self.db.scalars(select(Completion.survey_id).where(
            Completion.respondent_id == user_id,
            Completion.survey_id.in_([s.id for s in surveys]))))
        return [survey_json(s) for s in surveys if s.id not in done]

    def for_parent(self, parent_id: UUID, orgs: Sequence[UUID],
                   now: datetime) -> list[dict[str, Any]]:
        return self._todo(parent_id, [s for o in dict.fromkeys(orgs)
                                      for s in self._open(o, "parents", now)])

    def pupil_may_answer(self, pupil_id: UUID, org: UUID, grade: int) -> bool:
        floor = self._setting("feedback.pupil_min_grade", org)
        if grade < (floor if isinstance(floor, int) else 4):
            return False
        return grade > UNDER_13_MAX_GRADE or self.consent(pupil_id) == "give"

    def for_pupil(self, pupil_user_id: UUID, pupil_id: UUID, org: UUID, grade: int,
                  now: datetime) -> list[dict[str, Any]]:
        if not self.pupil_may_answer(pupil_id, org, grade):
            return []
        return self._todo(pupil_user_id, self._open(org, "pupils", now))

    def answer(self, user_id: UUID, survey_id: UUID, answers: Mapping[str, int], *,
               org: UUID, audience: str, now: datetime) -> bool:
        """Record one person's answers as counts. Returns False if they had already answered
        (idempotent). The caller has checked the person may answer for `org` and `audience`."""
        s = self.db.get(Survey, survey_id)
        if (s is None or s.organisation_id != org or s.audience != audience
                or not s.opens_at <= now < s.closes_at or not self.enabled(org)):
            raise NotFound("survey")
        keys = {it.key for it in ITEMS[s.audience][1]}
        if not answers or set(answers) - keys or any(v not in SCALE for v in answers.values()):
            raise Refused("answer each question with 1 to 4; skip any you prefer not to answer")
        done = self.db.execute(insert(Completion).values(survey_id=s.id, respondent_id=user_id)
                               .on_conflict_do_nothing().returning(Completion.id)).first()
        if done is None:
            return False
        for item, value in answers.items():
            self.db.execute(insert(Tally).values(survey_id=s.id, item=item, value=value, count=0)
                            .on_conflict_do_nothing())
            self.db.execute(update(Tally).where(Tally.survey_id == s.id, Tally.item == item,
                                                Tally.value == value)
                            .values(count=Tally.count + 1))
        self.db.flush()
        return True

    # ---- parent consent for pupils in grade 7 or below ------------------------------------

    def consent(self, pupil_id: UUID) -> str | None:
        return self.db.scalar(select(SurveyConsent.action).where(
            SurveyConsent.pupil_id == pupil_id)
            .order_by(SurveyConsent.created_at.desc(), SurveyConsent.id.desc()).limit(1))

    def set_consent(self, parent_id: UUID, pupil_id: UUID, org: UUID, give: bool,
                    now: datetime) -> str:
        if not self.directory.is_parent_of(parent_id, pupil_id):
            raise NotFound("pupil")
        action = "give" if give else "withdraw"
        if self.consent(pupil_id) != action:
            self.db.add(SurveyConsent(organisation_id=org, pupil_id=pupil_id,
                                      parent_id=parent_id, action=action, created_at=now))
            self.db.flush()
        return action


def _agree(counts: Mapping[int, int]) -> float | None:
    total = sum(counts.values())
    return round((counts.get(3, 0) + counts.get(4, 0)) / total, 2) if total else None


def survey_json(s: Survey) -> dict[str, Any]:
    return {"id": str(s.id), "audience": s.audience, "closes_at": s.closes_at.isoformat(),
            "scale": [{"value": v, "ar": ar, "en": en} for v, (ar, en) in SCALE.items()],
            "items": [{"key": it.key, "ar": it.ar, "en": it.en}
                      for it in ITEMS[s.audience][1]]}


def criterion_views(db: Session, directory: Directory, settings_store: SettingStore,
                    organisation_id: UUID, criterion: str) -> list[dict[str, Any]]:
    """For B7's evidence pack: the school's survey results for 4.2 or 4.4, aggregates only and
    only where enough people answered. Never per person, never free text."""
    svc = SurveyService(db, directory, settings_store)
    rows = db.scalars(scoped(select(Survey).where(Survey.criterion == criterion),
                             Survey.organisation_id, {organisation_id}))
    return [r for r in (svc._result(s) for s in rows) if r["items"] is not None]
