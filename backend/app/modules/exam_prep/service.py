"""Qualifying-exam preparation for school pupils on Examutor's exam engine (D3, method
`exam-prep-v1`).

Staff enrol a pupil (Grade 10 to 12 by default) in a qualifying exam that is live on the engine.
The pupil gets a study profile on the engine, signs in with their school account, and uses the
engine's own practice and mock screens (`/api/v1/students/{student_profile_id}/...`), where every
ownership, timing and scoring rule of the engine applies unchanged.

Rules (each has a test):
- Practice only: nothing here or in the engine becomes reported evidence, readiness guidance or a
  national figure (import-linter keeps the loop, readiness, reports and national away from this
  module), and Rasikh's own views show guidance, never a predicted grade (MOE-8, NDS-2).
- `exam_prep.enabled` must be on for the school (an add-on; off by default), and the pupil must
  be in `exam_prep.from_grade` or above.
- A real pupil needs the school's recorded parental consent; that is the basis the engine's
  consent record points at. When the pupil leaves or consent is withdrawn, the study profile is
  closed (`close_for_pupil`).
- Only a teacher of one of the pupil's classes, or a school leader, enrols or ends.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts.privacy import log_access
from app.modules.curriculum import exams
from app.modules.exam_prep.models import Enrolment
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService, InvalidInput
from app.modules.schools.access import Actor
from app.modules.schools.service import Schools
from app.modules.schools.store import DbSettingStore, chain_for
from app.modules.tenancy.scopes import Level

METHOD_VERSION = "exam-prep-v1"


@dataclass(frozen=True)
class QualifyingExam:
    code: str  # the engine's exam id when it is on the engine
    name_ar: str
    name_en: str
    on_engine: bool  # only exams live on the engine can be enrolled in
    use_en: str  # what it is used for in Qatar, in plain words


# Qualifying exams Qatar's universities and scholarships ask for. Only those live on the engine
# can be enrolled in; the rest are listed so schools see what is planned.
QUALIFYING: tuple[QualifyingExam, ...] = (
    QualifyingExam("sat", "اختبار SAT", "Digital SAT", True,
                   "Admission to universities that ask for the SAT, in Qatar and abroad."),
    QualifyingExam("ielts", "اختبار IELTS", "IELTS Academic", False,
                   "English proficiency for university admission. Not on the engine yet."),
    QualifyingExam("qu-placement", "اختبارات تحديد المستوى بجامعة قطر",
                   "Qatar University placement tests", False,
                   "Maths and English placement at Qatar University. Not on the engine yet."),
)

GUIDANCE_EN = ("Practice for a qualifying exam. Rasikh shows what to work on next; it never "
               "predicts your exam grade or your certificate result.")
GUIDANCE_AR = ("تدرّب على اختبار قبول. يبيّن لك راسخ ما تعمل عليه بعد ذلك، ولا يتوقع درجتك في "
               "الاختبار ولا نتيجتك في الشهادة.")


class NotFound(LookupError):
    pass


class Refused(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(UTC)


def age_band_for_grade(grade: int) -> str:
    """The engine stores an age band only, never a birth date. Grade stands in for age."""
    return "16-17" if grade >= 11 else "13-15"


def catalogue() -> list[dict[str, Any]]:
    live = {e for e in (q.code for q in QUALIFYING) if _engine_live(e)}
    return [{"code": q.code, "name_ar": q.name_ar, "name_en": q.name_en,
             "available": q.on_engine and q.code in live, "use_en": q.use_en}
            for q in QUALIFYING]


def _engine_live(code: str) -> bool:
    try:
        exams.live(code)
    except exams.UnknownExam:
        return False
    return True


@dataclass
class ExamPrepService:
    db: Session
    schools: Schools
    identity: IdentityService
    now: Callable[[], datetime] = _now

    def _setting(self, org_id: UUID, key: str) -> object:
        return DbSettingStore(self.db).resolve(key, chain_for(self.db, Level.SCHOOL, org_id)).value

    def _may_manage(self, actor: Actor, org_id: UUID, pupil_id: UUID) -> None:
        if actor.leads_school(org_id):
            return
        if any(actor.teaches(c.id) for c in self.schools.classes_of_pupil(pupil_id)):
            return
        raise NotFound

    def enrol(self, actor: Actor, pupil_id: UUID, exam_code: str) -> Enrolment:
        pupil = self.schools.live_pupil(pupil_id)
        if pupil is None or not actor.is_staff_of(pupil.organisation_id):
            raise NotFound
        self._may_manage(actor, pupil.organisation_id, pupil_id)
        org = pupil.organisation_id
        if self._setting(org, "exam_prep.enabled") is not True:
            raise Refused("Qualifying-exam preparation is not switched on for this school.")
        from_grade = self._setting(org, "exam_prep.from_grade")
        assert isinstance(from_grade, int)  # noqa: S101 - registry type
        if pupil.grade < from_grade:
            raise Refused(f"Qualifying-exam preparation starts in grade {from_grade}.")
        q = next((q for q in QUALIFYING if q.code == exam_code), None)
        if q is None or not q.on_engine or not _engine_live(exam_code):
            raise Refused("That exam is not available on the exam engine yet.")
        if pupil.consent_status not in ("given", "not_needed"):
            raise Refused("The school is still waiting for a parent's consent for this pupil.")
        live = self.db.scalar(select(Enrolment).where(
            Enrolment.pupil_id == pupil_id, Enrolment.exam_code == exam_code,
            Enrolment.ended_at.is_(None)))
        if live is not None:
            return live  # idempotent (invariant 6)
        user = self.db.get(User, pupil.user_id)
        if user is None:  # pragma: no cover - foreign key
            raise NotFound
        try:
            profile = self.identity.school_study_profile(
                user, "Pupil", age_band_for_grade(pupil.grade), exam_code,
                actor.person_id, {"basis": "schools_pupil_consent",
                                  "pupil_consent_status": pupil.consent_status,
                                  "method": METHOD_VERSION})
        except InvalidInput as exc:
            raise Refused(str(exc)) from exc
        row = Enrolment(organisation_id=org, pupil_id=pupil_id, exam_code=exam_code,
                        student_profile_id=profile.id, enrolled_by=actor.person_id,
                        enrolled_at=self.now())
        self.db.add(row)
        self.db.flush()
        return row

    def end(self, actor: Actor, enrolment_id: UUID) -> Enrolment:
        row = self.db.get(Enrolment, enrolment_id)
        if row is None or not actor.is_staff_of(row.organisation_id):
            raise NotFound
        self._may_manage(actor, row.organisation_id, row.pupil_id)
        if row.ended_at is None:
            row.ended_at, row.ended_by = self.now(), actor.person_id
            self.db.flush()
        return row

    def mine(self, user: User) -> dict[str, Any]:
        """A pupil's own courses: the engine profile to use, and guidance. No score, no
        prediction."""
        pupil = self.schools.pupil_of(user.id)
        if pupil is None:
            raise NotFound
        rows = self.db.scalars(select(Enrolment).where(
            Enrolment.pupil_id == pupil.id, Enrolment.ended_at.is_(None))
            .order_by(Enrolment.enrolled_at))
        names = {q.code: q for q in QUALIFYING}
        return {"guidance_ar": GUIDANCE_AR, "guidance_en": GUIDANCE_EN,
                "courses": [{"exam_code": r.exam_code,
                             "name_ar": names[r.exam_code].name_ar if r.exam_code in names
                             else r.exam_code,
                             "name_en": names[r.exam_code].name_en if r.exam_code in names
                             else r.exam_code,
                             "student_profile_id": str(r.student_profile_id)} for r in rows]}

    def class_enrolments(self, actor: Actor, class_id: UUID) -> list[dict[str, Any]]:
        """Who in the class is enrolled in what, for the teacher. No scores and no ranking:
        pupils are listed by name order only."""
        c = self.schools.class_for(actor, class_id)
        pupils = list(self.schools.pupils_in(class_id))
        names = self.schools.pupil_names(c.organisation_id, pupils)
        rows = self.db.scalars(select(Enrolment).where(
            Enrolment.pupil_id.in_(pupils or [UUID(int=0)]), Enrolment.ended_at.is_(None)))
        by_pupil: dict[UUID, list[Enrolment]] = {}
        for r in rows:
            by_pupil.setdefault(r.pupil_id, []).append(r)
        log_access(self.db, viewer_id=actor.person_id, pupil_ids=pupils, what="b10.exam_prep_class",
                   organisation_id=c.organisation_id, object_id=class_id)
        return sorted(({"pupil_id": str(p), "name": names.get(p, ""),
                        "exams": sorted(r.exam_code for r in by_pupil.get(p, [])),
                        "enrolments": [{"id": str(r.id), "exam_code": r.exam_code}
                                       for r in by_pupil.get(p, [])]} for p in pupils),
                      key=lambda d: str(d["name"]))

    def close_for_pupil(self, pupil_id: UUID, recorded_by: UUID, reason: str) -> int:
        """End every enrolment of a pupil and close their study profile (pupil left, consent
        withdrawn, erased)."""
        n = 0
        profiles: set[UUID] = set()
        for row in self.db.scalars(select(Enrolment).where(Enrolment.pupil_id == pupil_id)):
            profiles.add(row.student_profile_id)
            if row.ended_at is None:
                row.ended_at, row.ended_by = self.now(), recorded_by
                n += 1
        for pid in profiles:
            self.identity.close_school_study_profile(pid, recorded_by, reason)
        self.db.flush()
        return n
