"""B10 qualifying-exam preparation on the examination engine, on real schools and pupils.

Done when: a school that switches exam prep on can enrol a pupil from the set grade in an exam
live on the engine, once; the pupil gets an engine study profile with the school's consent
recorded; the pupil sees guidance, never a score or predicted grade; the teacher's class view has
no scores and is logged for the privacy view; leaving or erasure closes the profile.
"""

import json
import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.contracts import privacy
from app.modules.contracts.testing import fake_access_log
from app.modules.exam_prep.models import Enrolment, erase_for_pupil
from app.modules.exam_prep.service import (
    GUIDANCE_EN,
    ExamPrepService,
    NotFound,
    Refused,
    catalogue,
)
from app.modules.identity.models import ConsentRecord, StudentProfile, User
from app.modules.identity.service import IdentityService
from app.modules.schools.service import Schools
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level
from tests.test_learner_profile_service import _user


class W:
    def __init__(self, session: Session, mail: FakeEmailSender) -> None:
        self.db = session
        self.identity = IdentityService(session, mail, get_settings())
        self.schools = Schools(session, self.identity)
        staff = _user(session, "admin")
        self.admin, self.teacher, self.outsider = (_user(session) for _ in range(3))
        sa = self.schools.actor(staff)
        nation = self.schools.create_authority(sa, level=Level.NATION, kind="nation",
                                               name="Testland")
        a = self.schools.create_organisation(
            sa, name="School A", nation_id=nation.id, region_id=None,
            curriculum_type="national", voucher=False, controller_name="A LLC")
        self.school = a.id
        self.schools.grant_staff(sa, a.id, self.admin.email, Role.SCHOOL_ADMIN)
        aa = self.schools.actor(self.admin)
        self.schools.grant_staff(aa, a.id, self.teacher.email, Role.TEACHER)
        self.schools.grant_staff(aa, a.id, self.outsider.email, Role.TEACHER)
        g11 = self.schools.create_class(aa, a.id, "11A", 11, "2026-2027")
        g9 = self.schools.create_class(aa, a.id, "9A", 9, "2026-2027")
        self.g11 = g11.id
        for c in (g11, g9):
            self.schools.assign_teacher(aa, c.id, self.teacher.email)
        self.pupils = [p.pupil_id for p in self.schools.add_generated_pupils(aa, g11.id, 3)]
        self.young = self.schools.add_generated_pupils(aa, g9.id, 1)[0].pupil_id
        self.svc = ExamPrepService(session, self.schools, self.identity)

    def actor(self, u: User):  # type: ignore[no-untyped-def]
        return self.schools.actor(u)

    def on(self) -> None:
        self.schools.store.write("exam_prep.enabled", Level.SCHOOL, self.school, True,
                                 locked=False, actor_id=self.admin.id)

    def user_of(self, pupil_id: uuid.UUID) -> User:
        p = self.schools.live_pupil(pupil_id)
        assert p is not None
        u = self.db.get(User, p.user_id)
        assert u is not None
        return u


@pytest.fixture
def w(session: Session, mail: FakeEmailSender) -> W:
    return W(session, mail)


def test_enrolment_follows_setting_grade_and_engine(w: W) -> None:
    t = w.actor(w.teacher)
    with pytest.raises(Refused):
        w.svc.enrol(t, w.pupils[0], "sat")  # off by default
    w.on()
    with pytest.raises(Refused):
        w.svc.enrol(t, w.young, "sat")  # grade 9 < from_grade 10
    with pytest.raises(Refused):
        w.svc.enrol(t, w.pupils[0], "ielts")  # not on the engine yet
    with pytest.raises(NotFound):
        w.svc.enrol(w.actor(w.outsider), w.pupils[0], "sat")  # does not teach the pupil
    row = w.svc.enrol(t, w.pupils[0], "sat")
    assert w.svc.enrol(t, w.pupils[0], "sat").id == row.id  # idempotent
    assert {c["code"]: c["available"] for c in catalogue()}["ielts"] is False


def test_the_pupil_gets_an_engine_profile_with_the_schools_consent(w: W) -> None:
    w.on()
    row = w.svc.enrol(w.actor(w.teacher), w.pupils[0], "sat")
    pupil_user = w.user_of(w.pupils[0])
    profile = w.db.get(StudentProfile, row.student_profile_id)
    assert profile is not None and profile.login_user_id == pupil_user.id
    assert profile.guardian_user_id is None
    assert w.identity.has_consent(profile.id, "guardian_consent")
    consent = w.db.scalar(select(ConsentRecord).where(
        ConsentRecord.student_profile_id == profile.id))
    assert consent is not None and consent.method == "school"
    assert w.identity.owned_profile(pupil_user, profile.id).id == profile.id
    assert "sat" in w.identity.enrolments(profile.id)


def test_pupil_sees_guidance_never_a_score_and_teacher_view_is_logged(w: W) -> None:
    w.on()
    w.svc.enrol(w.actor(w.teacher), w.pupils[0], "sat")
    mine = w.svc.mine(w.user_of(w.pupils[0]))
    assert mine["guidance_en"] == GUIDANCE_EN and "never predicts" in GUIDANCE_EN
    text = json.dumps(mine).lower()
    for word in ("score", "predict_", "grade_estimate", "percent"):
        assert f'"{word}' not in text
    with fake_access_log() as seen:
        rows = w.svc.class_enrolments(w.actor(w.teacher), w.g11)
    assert len(rows) == 3 and all(
        set(r) == {"pupil_id", "name", "exams", "enrolments"} for r in rows)
    assert [s.what for s in seen] == ["b10.exam_prep_class"]
    assert set(seen[0].pupil_ids) == set(w.pupils)


def test_leaving_and_erasure_close_the_engine_profile(w: W) -> None:
    w.on()
    t = w.actor(w.teacher)
    row = w.svc.enrol(t, w.pupils[0], "sat")
    assert w.svc.close_for_pupil(w.pupils[0], w.admin.id, "left school") == 1
    assert not w.identity.has_consent(row.student_profile_id, "guardian_consent")
    row2 = w.svc.enrol(t, w.pupils[1], "sat")
    erase_for_pupil(w.db, w.pupils[1])
    assert w.db.get(StudentProfile, row2.student_profile_id) is None
    assert w.db.scalar(select(Enrolment).where(Enrolment.pupil_id == w.pupils[1])) is None
    entry = privacy.entry_for("exam_prep_enrolments")
    assert entry is not None and entry.erase_fn is erase_for_pupil
