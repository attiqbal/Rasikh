"""The wellbeing check-in: the only way other modules and the API reach answers.

Every call names the acting person and is authorised from who they are to this pupil (invariant 7);
anything they may not see is "not found". Answers and choices are idempotent (invariant 6), days
come from the server clock (invariant 5), and every staff view is in the family's access log.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.contracts import notify
from app.modules.contracts.privacy import log_access
from app.modules.learning_loop.wellbeing import SCHOOL_TZ
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, Value
from app.modules.policy.resolve import resolve
from app.modules.policy.store import SettingStore
from app.modules.tenancy.query import scoped
from app.modules.wellbeing import method
from app.modules.wellbeing.models import CheckIn, Consent
from app.modules.wellbeing.ports import Directory

SEEN = "b6.wellbeingCheckins"  # what the family's access log says staff opened
ASKED = "wellbeing.asksToTalk"


class NotFound(LookupError):
    pass


class Refused(ValueError):
    def __init__(self, message: str, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass
class WellbeingService:
    db: Session
    directory: Directory
    settings_store: SettingStore

    # ---- settings --------------------------------------------------------------------------

    def _setting(self, key: str, school: UUID) -> Value:
        loader.load()
        d = REGISTRY.get(key)
        chain = self.directory.school_chain(school)
        others = ({d.requires: self.settings_store.records(d.requires, chain)}
                  if d.requires else None)
        return resolve(key, self.settings_store.records(key, chain), others=others).value

    def _int(self, key: str, school: UUID) -> int:
        v = self._setting(key, school)
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError(f"{key} is not a whole number")
        return v

    def enabled(self, school: UUID) -> bool:
        return self._setting("wellbeing.checkin_enabled", school) is True

    # ---- who may take part -----------------------------------------------------------------

    def _latest_choice(self, school: UUID, pupil_id: UUID) -> bool | None:
        return self.db.scalar(
            scoped(select(Consent.granted), Consent.organisation_id, {school})
            .where(Consent.pupil_id == pupil_id).order_by(Consent.at.desc()).limit(1))

    def _asked_of(self, school: UUID, pupil_id: UUID) -> bool:
        """The school runs the check-in and this pupil is old enough for it."""
        grade = self.directory.grade_of(pupil_id)
        return (self.enabled(school) and grade is not None
                and grade >= self._int("wellbeing.checkin_min_grade", school))

    def _takes_part(self, school: UUID, pupil_id: UUID) -> bool:
        if not self._asked_of(school, pupil_id) or not self.directory.data_allowed(pupil_id):
            return False
        choice = self._latest_choice(school, pupil_id)
        if self._setting("wellbeing.checkin_needs_parent_yes", school) is False:
            return choice is not False  # a parent's no always counts
        return choice is True

    # ---- the pupil -------------------------------------------------------------------------

    def _me(self, actor_id: UUID) -> tuple[UUID, UUID]:
        pupil = self.directory.pupil_of(actor_id)
        school = self.directory.pupil_school(pupil) if pupil else None
        if pupil is None or school is None:
            raise NotFound("not a pupil")
        return pupil, school

    def _last(self, school: UUID, pupil_id: UUID) -> CheckIn | None:
        return self.db.scalars(
            scoped(select(CheckIn), CheckIn.organisation_id, {school})
            .where(CheckIn.pupil_id == pupil_id).order_by(CheckIn.week.desc()).limit(1)).first()

    def mine(self, actor_id: UUID, now: datetime) -> dict[str, Any]:
        pupil, school = self._me(actor_id)
        offered = self._takes_part(school, pupil)
        last = self._last(school, pupil) if offered else None
        return {"offered": offered,
                "due": offered and method.is_due(
                    last.week if last else None, now.astimezone(SCHOOL_TZ).date(),
                    self._int("wellbeing.checkin_every_weeks", school)),
                "questions": list(method.QUESTIONS),
                "teachers_see": self._teachers_see(school),
                "keep_weeks": self._int("wellbeing.checkin_keep_weeks", school)}

    def answer(self, actor_id: UUID, answers: Mapping[str, int | None], wants_talk: bool,
               now: datetime, client_key: str) -> dict[str, Any]:
        pupil, school = self._me(actor_id)
        if not self._takes_part(school, pupil):
            raise NotFound("no check-in for this pupil")
        same = self.db.scalars(
            scoped(select(CheckIn), CheckIn.organisation_id, {school})
            .where(CheckIn.pupil_id == pupil, CheckIn.client_key == client_key)).first()
        if same is not None:
            return self._thanks(same)
        given = {q: answers.get(q) for q in method.QUESTIONS}
        if any(v is not None and v not in (method.FINE, method.BETWEEN, method.HARD)
               for v in given.values()):
            raise Refused("unknown answer", "unknown_answer")
        if not wants_talk and not any(given.values()):
            raise Refused("answer at least one question", "empty")
        today = now.astimezone(SCHOOL_TZ).date()
        last = self._last(school, pupil)
        if not method.is_due(last.week if last else None, today,
                             self._int("wellbeing.checkin_every_weeks", school)):
            raise Refused("already answered", "already")
        row = CheckIn(organisation_id=school, pupil_id=pupil, week=method.week_of(today),
                      wants_talk=wants_talk, method_version=method.METHOD_VERSION,
                      client_key=client_key, answered_at=now, **given)
        try:
            with self.db.begin_nested():
                self.db.add(row)
        except IntegrityError:  # the same pupil on two devices at once
            raise Refused("already answered", "already") from None
        if wants_talk:
            for person in self._told(school, pupil):
                # Ids only: no name and no answer leaves this module (invariant 8).
                notify.notifier(self.db).send(
                    person, ASKED, {"organisation_id": str(school)}, notify.Urgency.TIMELY,
                    dedupe_key=f"{ASKED}:{row.id}:{person}", organisation_id=school)
        return self._thanks(row)

    def _told(self, school: UUID, pupil_id: UUID) -> list[UUID]:
        people = set(self.directory.welfare_team(school))
        if self._teachers_see(school):
            people |= set(self.directory.teachers_of_pupil(pupil_id))
        return sorted(people, key=str)

    def _thanks(self, row: CheckIn) -> dict[str, Any]:
        """`told`: somebody will read "I would like to talk". False means the pupil is sent to
        the help page instead of waiting for nobody."""
        return {"saved": True, "wants_talk": row.wants_talk,
                "told": bool(row.wants_talk and self._told(row.organisation_id, row.pupil_id))}

    # ---- the parent ------------------------------------------------------------------------

    def choice(self, actor_id: UUID, pupil_id: UUID) -> dict[str, Any]:
        school = self._child(actor_id, pupil_id)
        latest = self._latest_choice(school, pupil_id)
        return {"asked": self._asked_of(school, pupil_id), "granted": latest is True,
                "answered": latest is not None,
                "needs_yes": self._setting("wellbeing.checkin_needs_parent_yes",
                                           school) is not False,
                "keep_weeks": self._int("wellbeing.checkin_keep_weeks", school)}

    def choose(self, actor_id: UUID, pupil_id: UUID, granted: bool, now: datetime
               ) -> dict[str, Any]:
        """A no, or a yes taken back, deletes the answers already given."""
        school = self._child(actor_id, pupil_id)
        if self._latest_choice(school, pupil_id) is not granted:
            self.db.add(Consent(organisation_id=school, pupil_id=pupil_id, parent_id=actor_id,
                                granted=granted, at=now))
            if not granted:
                self.db.execute(delete(CheckIn).where(CheckIn.pupil_id == pupil_id,
                                                      CheckIn.organisation_id == school))
            self.db.flush()
        return self.choice(actor_id, pupil_id)

    def _child(self, actor_id: UUID, pupil_id: UUID) -> UUID:
        school = self.directory.pupil_school(pupil_id)
        if school is None or not self.directory.is_parent_of(actor_id, pupil_id):
            raise NotFound("child")
        return school

    # ---- class teachers and the welfare team -----------------------------------------------

    def _teachers_see(self, school: UUID) -> bool:
        return self._setting("wellbeing.checkin_teachers_see", school) is True

    def reads_class(self, actor_id: UUID, class_id: UUID) -> bool:
        school = self.directory.class_school(class_id)
        if school is None or not self.enabled(school):
            return False
        return (actor_id in self.directory.welfare_team(school)
                or (self._teachers_see(school)
                    and actor_id in self.directory.teachers_of(class_id)))

    def reads_school(self, actor_id: UUID, organisation_id: UUID) -> bool:
        return (actor_id in self.directory.welfare_team(organisation_id)
                and self.enabled(organisation_id))

    def class_view(self, actor_id: UUID, class_id: UUID) -> dict[str, Any]:
        school = self.directory.class_school(class_id)
        if school is None or not self.reads_class(actor_id, class_id):
            raise NotFound("class")
        return self._view(actor_id, school, self.directory.pupils_in(class_id))

    def school_view(self, actor_id: UUID, organisation_id: UUID) -> dict[str, Any]:
        if not self.reads_school(actor_id, organisation_id):
            raise NotFound("school")
        return self._view(actor_id, organisation_id,
                          list(self.directory.class_names(organisation_id)))

    def _view(self, actor_id: UUID, school: UUID, pupils: Sequence[UUID]) -> dict[str, Any]:
        """Name order always, never by how anyone answered. No averages, counts or trends."""
        taking = [p for p in pupils if self._takes_part(school, p)]
        rows: dict[UUID, list[CheckIn]] = {}
        for c in self.db.scalars(scoped(select(CheckIn), CheckIn.organisation_id, {school})
                                 .where(CheckIn.pupil_id.in_(taking))
                                 .order_by(CheckIn.week.desc())):
            rows.setdefault(c.pupil_id, []).append(c)
        names = self.directory.names(school, taking)
        classes = self.directory.class_names(school)
        adults = self.directory.staff_labels(
            {c.followed_up_by for cs in rows.values() for c in cs if c.followed_up_by})
        if rows:
            log_access(self.db, viewer_id=actor_id, pupil_ids=sorted(rows, key=str), what=SEEN,
                       organisation_id=school)

        def item(c: CheckIn) -> dict[str, Any]:
            given = {q: getattr(c, q) for q in method.QUESTIONS}
            return {"checkin_id": str(c.id), "week": c.week.isoformat(), "answers": given,
                    "wants_talk": c.wants_talk, "look_in": method.reasons(given, c.wants_talk),
                    "followed_up_at": c.followed_up_at.isoformat() if c.followed_up_at else None,
                    "followed_up_by": (adults.get(c.followed_up_by, "")
                                       if c.followed_up_by else None)}

        order = sorted(taking, key=lambda p: (names.get(p, ""), str(p)))
        return {"organisation_id": str(school), "questions": list(method.QUESTIONS),
                "method": method.METHOD_VERSION,
                "taking_part": len(taking), "not_taking_part": len(pupils) - len(taking),
                "pupils": [{"pupil_id": str(p), "name": names.get(p, ""),
                            "class": classes.get(p, ""),
                            "checkins": [item(c) for c in rows.get(p, [])[:6]]} for p in order]}

    def followed_up(self, actor_id: UUID, checkin_id: UUID, now: datetime) -> None:
        """An adult looked in on the pupil. The first person to say so stays recorded."""
        c = self.db.get(CheckIn, checkin_id)
        if (c is None or not self.enabled(c.organisation_id)
                or self.directory.pupil_school(c.pupil_id) != c.organisation_id
                or actor_id not in self._told(c.organisation_id, c.pupil_id)):
            raise NotFound("check-in")
        if c.followed_up_at is None:
            c.followed_up_at, c.followed_up_by = now, actor_id
            self.db.flush()

    # ---- nightly ---------------------------------------------------------------------------

    def purge_expired(self, now: datetime) -> int:
        """Answers older than the weeks each school keeps them, whether or not it still asks."""
        n = 0
        for school in self.db.scalars(select(CheckIn.organisation_id).distinct()).all():
            before = now - timedelta(weeks=self._int("wellbeing.checkin_keep_weeks", school))
            gone = self.db.scalars(delete(CheckIn).where(
                CheckIn.organisation_id == school, CheckIn.answered_at < before)
                .returning(CheckIn.id)).all()
            n += len(gone)
        return n
