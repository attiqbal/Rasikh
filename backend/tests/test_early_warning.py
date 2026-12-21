"""Explained early-warning flags and the class pulse (B9). Rules are pure; the service runs
against the database with WS3's real schools service and fake signals.

Done when: a flag lists its reasons and never comes from who the pupil is; running twice in a
week changes nothing; only the class's staff see flags (another teacher, a parent: not found);
every flag needs a human follow-up, and a referral raises a welfare flag by that person; the
pulse counts each pupil's latest answer once and suggests reteaching only with enough answers.
"""

import dataclasses
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.contracts.testing import fake_access_log, fake_safeguarding
from app.modules.early_warning import rules
from app.modules.early_warning.pulse import LiveAnswer, NoLabels, pulse
from app.modules.early_warning.rules import PupilSignals
from app.modules.early_warning.service import EarlyWarningService, NotFound, Refused
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.learner_intelligence.ports import SchoolsProfileDirectory
from app.modules.schools.service import Schools
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

NOW = datetime(2026, 10, 6, 6, 0, tzinfo=UTC)  # Tuesday 09:00 in Doha


def _sig(pid: uuid.UUID, due: int = 0, missed: int = 0, bands: tuple[int, ...] = (),
         practice: int = 5) -> PupilSignals:
    return PupilSignals(pid, due, missed, bands, practice)


# ---- rules ---------------------------------------------------------------------------------

def test_rules_explain_themselves() -> None:
    p = uuid.uuid4()
    assert rules.reasons(_sig(p, due=4, missed=2)) == [
        {"code": "missed_work", "missed": 2, "due": 4, "days": 14}]
    assert rules.reasons(_sig(p, due=4, missed=1)) == []
    assert rules.reasons(_sig(p, due=2, missed=2)) == []  # too few tasks to judge
    # Bands as in WS4: 1 is the most secure, so a fall is a rising band number (ew-v2).
    assert rules.RULES_VERSION == "ew-v2"
    assert rules.reasons(_sig(p, bands=(2, 3, 4)))[0]["code"] == "falling_checkins"
    assert rules.reasons(_sig(p, bands=(2, 2, 4)))[0]["bands"] == [2, 2, 4]
    assert rules.reasons(_sig(p, bands=(2, 4)))[0]["code"] == "falling_checkins"
    assert rules.reasons(_sig(p, bands=(3, 2, 3))) == []
    assert rules.reasons(_sig(p, bands=(4, 3, 2))) == []  # improving
    assert rules.reasons(_sig(p, bands=(4, 2))) == []
    # No practice is only ever a supporting reason.
    assert rules.reasons(_sig(p, practice=0)) == []
    codes = [r["code"] for r in rules.reasons(_sig(p, due=3, missed=3, practice=0))]
    assert codes == ["missed_work", "no_practice"]


def test_inputs_hold_nothing_about_who_the_pupil_is() -> None:
    """MCIT fairness: flags come from learning signals only. A new field on the inputs must be
    reviewed here before it can feed a rule."""
    assert {f.name for f in dataclasses.fields(PupilSignals)} == {
        "pupil_id", "tasks_due_14d", "tasks_missed_14d", "checkin_bands", "practice_days_28d"}


def test_same_signals_same_result_for_any_pupil() -> None:
    a, b = uuid.uuid4(), uuid.uuid4()
    for due, missed, bands in ((4, 2, ()), (0, 0, (3, 4, 5)), (6, 1, (3, 3))):
        assert rules.reasons(_sig(a, due, missed, bands)) == rules.reasons(
            _sig(b, due, missed, bands))


# ---- pulse ---------------------------------------------------------------------------------

def test_pulse_counts_latest_answers_and_suggests_reteach() -> None:
    p = [uuid.uuid4() for _ in range(4)]
    ans = [LiveAnswer(p[0], "q1", 1, "B", False), LiveAnswer(p[0], "q1", 1, "A", True),
           LiveAnswer(p[1], "q1", 1, "C", False), LiveAnswer(p[2], "q1", 1, "C", False),
           LiveAnswer(p[3], "q1", 1, "A", True), LiveAnswer(p[0], "q2", 2, "x", False)]
    out = pulse(ans, NoLabels(), "ar")
    q1, q2 = out["questions"]
    assert (q1["answered"], q1["wrong"]) == (4, 2) and q1["reteach"]
    assert q1["top_wrong"]["answer"] == "C" and len(q1["top_wrong"]["pupil_ids"]) == 2
    assert q2["answered"] == 1 and not q2["reteach"]  # too few answers to suggest anything


# ---- service -------------------------------------------------------------------------------

class FakeSignals:
    def __init__(self) -> None:
        self.rows: list[PupilSignals] = []

    def signals(self, class_id: uuid.UUID, now: datetime) -> Sequence[PupilSignals]:
        return self.rows


class FakeAnswers:
    def __init__(self) -> None:
        self.rows: list[LiveAnswer] = []

    def answers(self, class_id: uuid.UUID, source_ref: uuid.UUID,
                since: datetime) -> Sequence[LiveAnswer]:
        return self.rows


def _user(db: Session, role: str = "guardian") -> User:
    u = User(email=f"b9ew-{uuid.uuid4().hex[:10]}@school.example.com", role=role,
             status="active")
    db.add(u)
    db.flush()
    return u


@pytest.fixture
def env(session: Session, mail: FakeEmailSender):  # type: ignore[no-untyped-def]
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    sa = schools.actor(_user(session, "admin"))
    admin, teacher, other, parent = (_user(session) for _ in range(4))
    nation = schools.create_authority(sa, level=Level.NATION, kind="nation", name="EWland")
    org = schools.create_organisation(sa, name="School", nation_id=nation.id, region_id=None,
                                      curriculum_type="national", voucher=False,
                                      controller_name="School LLC")
    schools.grant_staff(sa, org.id, admin.email, Role.SCHOOL_ADMIN)
    aa = schools.actor(admin)
    schools.grant_staff(aa, org.id, teacher.email, Role.TEACHER)
    schools.grant_staff(aa, org.id, other.email, Role.TEACHER)
    k = schools.create_class(aa, org.id, "8A", 8, "2026-2027")
    schools.assign_teacher(aa, k.id, teacher.email)
    pupils = [p.pupil_id for p in schools.add_generated_pupils(aa, k.id, 3)]
    schools.link_parent(aa, org.id, parent.email, pupils[0])
    sig, ans = FakeSignals(), FakeAnswers()
    svc = EarlyWarningService(session, SchoolsProfileDirectory(schools), schools.store, sig,
                              ans)
    with fake_safeguarding() as raised, fake_access_log() as seen:
        yield {"svc": svc, "schools": schools, "org": org.id, "admin": admin.id,
               "teacher": teacher.id, "other": other.id, "parent": parent.id, "k": k.id,
               "pupils": pupils, "sig": sig, "ans": ans, "raised": raised, "seen": seen}


def test_off_by_default_then_explained_and_idempotent(env) -> None:  # type: ignore[no-untyped-def]
    svc, k, t, p = env["svc"], env["k"], env["teacher"], env["pupils"]
    env["sig"].rows = [_sig(p[0], due=4, missed=3), _sig(p[1], due=4), _sig(uuid.uuid4(), 4, 4)]
    with pytest.raises(Refused):
        svc.run(t, k, NOW)
    env["schools"].store.write("early_warning.enabled", Level.SCHOOL, env["org"], True,
                               locked=False, actor_id=env["admin"])
    flags = svc.run(t, k, NOW)
    assert [f["pupil_id"] for f in flags] == [str(p[0])]  # not off-roster pupils
    assert flags[0]["reasons"][0]["code"] == "missed_work" and flags[0]["rules_version"]
    assert len(svc.run(t, k, NOW + timedelta(days=2))) == 1  # same week: nothing new
    assert env["seen"][-1].what == "b9.early_warning"


def test_only_class_staff_see_flags(env) -> None:  # type: ignore[no-untyped-def]
    svc, k = env["svc"], env["k"]
    for who in (env["other"], env["parent"]):
        with pytest.raises(NotFound):
            svc.flags(who, k)
    assert svc.flags(env["admin"], k) == []


def test_follow_up_is_the_human_step(env) -> None:  # type: ignore[no-untyped-def]
    svc, k, t, p = env["svc"], env["k"], env["teacher"], env["pupils"]
    env["schools"].store.write("early_warning.enabled", Level.SCHOOL, env["org"], True,
                               locked=False, actor_id=env["admin"])
    env["sig"].rows = [_sig(p[0], bands=(3, 4, 5))]
    flag = svc.run(t, k, NOW)[0]
    fid = uuid.UUID(flag["id"])
    with pytest.raises(Refused):
        svc.follow_up(t, fid, "ignore", client_key="a", now=NOW)
    u1 = svc.follow_up(t, fid, "referred_welfare", client_key="b", now=NOW, note="Talk first")
    u2 = svc.follow_up(t, fid, "referred_welfare", client_key="b", now=NOW)
    assert u1.id == u2.id and len(env["raised"]) == 1
    assert env["raised"][0].excerpt_ref.kind == "b9.early_warning_flag"
    assert svc.flags(t, k) == []  # followed up
    assert svc.flags(t, k, include_closed=True)[0]["follow_ups"][0]["note"] == "Talk first"
    with pytest.raises(NotFound):
        svc.follow_up(env["other"], fid, "no_action_needed", client_key="c", now=NOW)


def test_pulse_is_for_class_staff_and_roster_only(env) -> None:  # type: ignore[no-untyped-def]
    svc, k, t, p = env["svc"], env["k"], env["teacher"], env["pupils"]
    env["ans"].rows = [LiveAnswer(p[0], "q", 1, "B", False), LiveAnswer(p[1], "q", 1, "B", False),
                       LiveAnswer(p[2], "q", 1, "A", True),
                       LiveAnswer(uuid.uuid4(), "q", 1, "B", False)]
    out = svc.class_pulse(t, k, uuid.uuid4(), NOW - timedelta(hours=1), "en")
    assert out["questions"][0]["answered"] == 3 and out["questions"][0]["reteach"]
    assert set(env["seen"][-1].pupil_ids) == {p[0], p[1]}
    with pytest.raises(NotFound):
        svc.class_pulse(env["other"], k, uuid.uuid4(), NOW, "en")
