"""B10 open standards against the database, on real schools, classes, pupils and standards.

Done when: CASE exports are deterministic and never call a placeholder "Adopted"; QTI 3 packages
import into a staging area (safely), are tagged to Qatar standards before acceptance, and export
again; engine items with keys leave only for Rasikh staff; LTI 1.3 launches verify signature,
nonce, deployment and version, are single use, and sign in only linked people of the school;
Open Badges are earned only from teacher-checked evidence, never called qualifications, verify
with the published key and carry no pupil name; agents get only non-personal scopes and every
call is logged. Standards here are generated placeholders.
"""

import io
import json
import uuid
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.email import FakeEmailSender
from app.modules.contracts import privacy
from app.modules.contracts.standards_tags import StandardTag
from app.modules.contracts.testing import fake_access_log, fake_tag_store
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.interop import case, qti
from app.modules.interop.access import Access, NotFound, Refused
from app.modules.interop.agents import SCOPES, AgentDenied, AgentService
from app.modules.interop.badges import BadgeService
from app.modules.interop.keys import Keys, _throwaway
from app.modules.interop.lti import LtiService
from app.modules.interop.models import AgentCall, LtiLaunch, LtiUserLink
from app.modules.interop.service import InteropService
from app.modules.policy.registry import Value
from app.modules.schools.service import NotFound as SchoolsNotFound
from app.modules.schools.service import Schools
from app.modules.standards import models as sm
from app.modules.standards.importer import import_data
from app.modules.standards.service import framework_export
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level
from tests.test_learner_profile_service import _item, _user

FW = "test-b10-maths"
ISS = "https://lms.school.example.com"
CLIENT = "rasikh-client-1"
DEPLOY = "dep-1"
TOOL = "https://api.rasikh.example.com"


def _std(code: str, grade: int) -> dict[str, Any]:
    return {"code": code, "grade": grade, "band": "10-12", "strand": 1, "number": 1,
            "stream": None, "text_en": f"Placeholder {code}", "text_ar": f"معيار {code}",
            "competencies": [], "outcomes": []}


FRAMEWORK = {
    "provenance": "placeholder",
    "framework": {"code": FW, "subject": "maths", "language": "ar", "title_ar": "إطار تجريبي",
                  "title_en": "B10 test maths", "version": "0"},
    "domains": [{"code": "algebra", "name_en": "Algebra", "name_ar": "الجبر"}],
    "strands": [{"band": "10-12", "number": 1, "domain": "algebra", "name_en": "Strand"}],
    "competencies": [],
    "standards": [_std("B10.01", 10), _std("B10.02", 10), _std("B10.03", 11)],
    "prerequisites": [{"standard": "B10.02", "prerequisite": "B10.01", "method": "author"}],
}


class FakeJwks:
    def __init__(self, key: rsa.RSAPrivateKey) -> None:
        jwk = json.loads(RSAAlgorithm.to_jwk(key.public_key()))
        jwk.update({"kid": "k1", "alg": "RS256", "use": "sig"})
        self.doc = {"keys": [jwk]}

    def keys(self, url: str) -> dict[str, Any]:
        return self.doc


@dataclass
class World:
    db: Session
    schools: Schools
    access: Access
    school: uuid.UUID
    other: uuid.UUID
    nation: uuid.UUID
    klass: uuid.UUID
    admin: User
    teacher: User
    outsider: User
    parent: User
    staff: User
    pupils: list[uuid.UUID]
    pupil_user: User


def _set(w: World, key: str, value: Value, org: uuid.UUID | None = None) -> None:
    w.schools.store.write(key, Level.SCHOOL, org or w.school, value, locked=False,
                          actor_id=w.admin.id)


def _permit_agents(w: World) -> None:
    """The authority permits agents (only it may), then the school switches them on."""
    w.schools.store.write("interop.agent_api_permitted", Level.NATION, w.nation, True,
                          locked=False, actor_id=w.staff.id)
    _set(w, "interop.agent_api_enabled", True)


@pytest.fixture
def world(session: Session, mail: FakeEmailSender) -> World:
    schools = Schools(session, IdentityService(session, mail, get_settings()))
    staff = _user(session, "admin")
    admin, teacher, outsider, parent = (_user(session) for _ in range(4))
    sa = schools.actor(staff)
    nation = schools.create_authority(sa, level=Level.NATION, kind="nation", name="Testland")
    a = schools.create_organisation(sa, name="School A", nation_id=nation.id, region_id=None,
                                    curriculum_type="national", voucher=False,
                                    controller_name="School A LLC")
    b = schools.create_organisation(sa, name="School B", nation_id=nation.id, region_id=None,
                                    curriculum_type="national", voucher=False,
                                    controller_name="School B LLC")
    schools.grant_staff(sa, a.id, admin.email, Role.SCHOOL_ADMIN)
    schools.grant_staff(sa, b.id, outsider.email, Role.SCHOOL_ADMIN)
    aa = schools.actor(admin)
    schools.grant_staff(aa, a.id, teacher.email, Role.TEACHER)
    klass = schools.create_class(aa, a.id, "10A", 10, "2026-2027")
    schools.assign_teacher(aa, klass.id, teacher.email)
    pupils = [p.pupil_id for p in schools.add_generated_pupils(aa, klass.id, 3)]
    schools.link_parent(aa, a.id, parent.email, pupils[0])
    import_data(session, FRAMEWORK, "b10-test")
    pupil = schools.live_pupil(pupils[0])
    assert pupil is not None
    pupil_user = session.get(User, pupil.user_id)
    assert pupil_user is not None
    return World(session, schools, Access(session, schools), a.id, b.id, nation.id, klass.id, admin,
                 teacher, outsider, parent, staff, pupils, pupil_user)


def _actor(w: World, u: User) -> Any:
    return w.schools.actor(u)


# ---- CASE -----------------------------------------------------------------------------------


def test_case_export_is_deterministic_and_placeholders_are_drafts(world: World) -> None:
    ex = framework_export(world.db, FW)
    assert ex is not None
    one = case.build_package(ex, TOOL)
    two = case.build_package(framework_export(world.db, FW) or ex, TOOL)
    assert json.dumps(one, sort_keys=True) == json.dumps(two, sort_keys=True)
    doc = one["CFDocument"]
    assert doc["identifier"] == case.ident(FW)
    assert doc["adoptionStatus"] == "Draft"  # never "Adopted" for placeholder data
    codes = {i.get("humanCodingScheme") for i in one["CFItems"]}
    assert {"B10.01", "B10.02", "B10.03"} <= codes
    kinds = {a["associationType"] for a in one["CFAssociations"]}
    assert "isChildOf" in kinds and "precedes" in kinds
    # Arabic first: the Arabic text is the statement.
    item = next(i for i in one["CFItems"] if i.get("humanCodingScheme") == "B10.01")
    assert item["fullStatement"].startswith("معيار")


def test_case_service_finds_framework_and_logs_downloads(world: World) -> None:
    svc = InteropService(world.db, world.access)
    assert any(e.framework.code == FW for e in svc.case_frameworks())
    ex = svc.case_export(case.ident(FW))
    svc.log_case_download(ex, None)
    with pytest.raises(NotFound):
        svc.case_export(case.ident("nope"))


# ---- QTI ------------------------------------------------------------------------------------


def _choice(ident: str, codes: tuple[str, ...] = ("B10.01",)) -> qti.QtiItemData:
    return qti.QtiItemData(ident, "Item", "ar", "choice", "كم يساوي ٢ + ٢؟",
                           (("A", "3"), ("B", "4")), ("B",), codes, FW)


def test_qti_round_trip_is_deterministic() -> None:
    items = [_choice("q1"), qti.QtiItemData("q2", "Text", "en", "text_entry", "Write four",
                                            (), ("4", "four"), ("B10.02",), FW)]
    pkg = qti.package(items)
    assert pkg == qti.package(items)
    back = qti.read("p.zip", pkg)
    assert not back.errors
    assert back.items == items


def test_qti_reader_refuses_unsafe_packages() -> None:
    bomb = (b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]>'
            b'<qti-assessment-item xmlns="http://www.imsglobal.org/xsd/imsqtiasi_v3p0" '
            b'identifier="x">&a;</qti-assessment-item>')
    res = None
    try:
        res = qti.read("x.xml", bomb)
    except qti.QtiError:
        pass
    assert res is None or not res.items
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for i in range(qti.MAX_FILES + 1):
            z.writestr(f"f{i}.xml", b"<a/>")
    with pytest.raises(qti.QtiError):
        qti.read("many.zip", buf.getvalue())


def test_qti_import_stages_then_needs_standards_to_accept(world: World) -> None:
    svc = InteropService(world.db, world.access)
    teacher = _actor(world, world.teacher)
    pkg = qti.package([_choice("q1"), _choice("q2", ()), _choice("q3", ("NOPE",))])
    run = svc.import_qti(teacher, world.school, "items.zip", pkg)
    assert run.items_staged == 3
    assert any("NOPE" in e["error"] for e in run.errors)
    again = svc.import_qti(teacher, world.school, "items.zip", pkg)
    assert again.items_staged == 0  # idempotent per item content
    staged = {i.identifier: i for i in svc.staged(teacher, world.school)}
    with pytest.raises(Refused):
        svc.review(teacher, staged["q2"].id, accept=True)  # untagged
    known = {StandardTag(fid, c) for fid, c in world.db.execute(
        select(sm.Standard.framework_id, sm.Standard.code))}
    with fake_tag_store(known) as tags:
        accepted = svc.review(teacher, staged["q1"].id, accept=True)
        assert accepted.status == "accepted"
        assert svc.review(teacher, staged["q1"].id, accept=True) is accepted
        svc.set_standards(teacher, staged["q2"].id, FW, ["B10.02"])
        svc.review(teacher, staged["q2"].id, accept=True)
        assert len(tags.tags) >= 2
    exported = qti.read("e.zip", svc.export_school_items(teacher, world.school))
    assert {i.identifier for i in exported.items} == {"q1", "q2"}
    # Another school sees nothing.
    with pytest.raises(NotFound):
        svc.staged(_actor(world, world.outsider), world.school)


def test_qti_import_follows_the_setting(world: World) -> None:
    _set(world, "interop.qti_import_enabled", False)
    with pytest.raises(Refused):
        InteropService(world.db, world.access).import_qti(
            _actor(world, world.teacher), world.school, "i.zip", qti.package([_choice("q1")]))


def test_engine_items_with_keys_leave_only_for_rasikh_staff(world: World) -> None:
    svc = InteropService(world.db, world.access)
    qv = _item(world.db, "engine")
    with pytest.raises(NotFound):
        svc.export_engine_items(_actor(world, world.admin), [qv])
    res = qti.read("e.zip", svc.export_engine_items(_actor(world, world.staff), [qv]))
    assert len(res.items) == 1 and res.items[0].correct


# ---- LTI 1.3 --------------------------------------------------------------------------------


@dataclass
class Lti:
    svc: LtiService
    key: rsa.RSAPrivateKey
    platform_id: uuid.UUID


@pytest.fixture
def lti(world: World) -> Lti:
    _set(world, "interop.lti_enabled", True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    svc = LtiService(world.db, world.access, FakeJwks(key), TOOL, b"test-subject-key")
    p = svc.register_platform(_actor(world, world.admin), world.school, name="School LMS",
                              issuer=ISS, client_id=CLIENT, deployment_ids=[DEPLOY],
                              auth_login_url=f"{ISS}/auth", jwks_url=f"{ISS}/jwks")
    return Lti(svc, key, p.id)


def _token(lti: Lti, nonce: str, sub: str = "u-1", **over: Any) -> str:
    now = datetime.now(UTC)
    claims = {"iss": ISS, "aud": CLIENT, "sub": sub, "nonce": nonce,
              "iat": int(now.timestamp()), "exp": int((now + timedelta(minutes=5)).timestamp()),
              "https://purl.imsglobal.org/spec/lti/claim/deployment_id": DEPLOY,
              "https://purl.imsglobal.org/spec/lti/claim/message_type": "LtiResourceLinkRequest",
              "https://purl.imsglobal.org/spec/lti/claim/version": "1.3.0", **over}
    return jwt.encode(claims, lti.key, algorithm="RS256", headers={"kid": "k1"})


def _login(lti: Lti) -> tuple[str, str]:
    from urllib.parse import parse_qs, urlparse
    r = lti.svc.login({"iss": ISS, "client_id": CLIENT, "login_hint": "h",
                       "target_link_uri": f"{TOOL}/learn"})
    q = parse_qs(urlparse(r.url).query)
    assert q["redirect_uri"] == [f"{TOOL}/api/v1/interop/lti/launch"]
    return q["state"][0], q["nonce"][0]


def test_lti_launch_signs_in_a_linked_person_once(world: World, lti: Lti) -> None:
    lti.svc.link_user(_actor(world, world.admin), lti.platform_id, "u-1", world.teacher)
    state, nonce = _login(lti)
    res = lti.svc.launch(state, _token(lti, nonce))
    assert res.linked
    user, path = lti.svc.open_session(res.handoff)
    assert user is not None and user.id == world.teacher.id and path == "/learn"
    with pytest.raises(NotFound):
        lti.svc.open_session(res.handoff)  # the hand-off code is single use
    with pytest.raises(NotFound):
        lti.svc.launch(state, _token(lti, nonce))  # state is single use
    log = world.db.scalars(select(LtiLaunch)).all()
    assert [r.outcome for r in log] == ["signed_in"]
    assert log[0].subject_hash and "u-1" not in log[0].subject_hash  # keyed hash, not the id


@pytest.mark.parametrize("over", [
    {"nonce": "wrong"},
    {"https://purl.imsglobal.org/spec/lti/claim/deployment_id": "other"},
    {"https://purl.imsglobal.org/spec/lti/claim/version": "1.1"},
    {"https://purl.imsglobal.org/spec/lti/claim/message_type": "LtiDeepLinkingRequest"},
])
def test_lti_launch_refuses_bad_claims(world: World, lti: Lti, over: dict[str, Any]) -> None:
    state, nonce = _login(lti)
    over = dict(over)
    nonce = over.pop("nonce", nonce)
    with pytest.raises(Refused):
        lti.svc.launch(state, _token(lti, nonce, **over))
    assert world.db.scalar(select(LtiLaunch.outcome)) == "refused"


def test_lti_launch_refuses_a_forged_signature(world: World, lti: Lti) -> None:
    state, nonce = _login(lti)
    forged = Lti(lti.svc, rsa.generate_private_key(public_exponent=65537, key_size=2048),
                 lti.platform_id)
    with pytest.raises(Refused):
        lti.svc.launch(state, _token(forged, nonce))


def test_unlinked_launch_links_after_the_person_signs_in(world: World, lti: Lti) -> None:
    state, nonce = _login(lti)
    res = lti.svc.launch(state, _token(lti, nonce, sub="new"))
    assert not res.linked
    assert lti.svc.open_session(res.handoff) == (None, "/learn")
    with pytest.raises(NotFound):
        lti.svc.link_after_sign_in(res.handoff, world.outsider)  # not of this school
    assert lti.svc.link_after_sign_in(res.handoff, world.teacher) == "/learn"
    assert world.db.scalar(select(LtiUserLink.person_id).where(
        LtiUserLink.subject == "new")) == world.teacher.id


INSIDE = ["https://127.0.0.1/jwks", "https://10.0.0.5/keys", "https://169.254.169.254/latest",
          "https://[::1]/jwks", "https://192.168.1.10:8443/k", "https://localhost/jwks",
          "https://db.internal/jwks", "https://2130706433/jwks", "https://0x7f.1/jwks",
          "https://[fd00::1]/jwks", "https://[::ffff:10.0.0.1]/jwks", "https://printer.local/k"]


def test_lti_keys_address_must_be_on_the_public_internet(world: World, lti: Lti) -> None:
    """The server fetches the platform's keys from an address a school admin types. It must
    never be sent to read its own network (the cloud's metadata service, the database)."""
    from app.modules.interop.lti import HttpJwks, leads_outside, named_inside
    for n, url in enumerate(INSIDE):
        with pytest.raises(Refused, match="public internet"):
            lti.svc.register_platform(_actor(world, world.admin), world.school, name="x",
                                      issuer=f"https://lms{n}.example.com", client_id="c",
                                      deployment_ids=["d"], auth_login_url=f"{ISS}/a",
                                      jwks_url=url)
    assert not named_inside("lms.school.qa") and not named_inside("8.8.8.8")

    def dns(answers: list[str]) -> Any:
        return lambda *a, **k: [(2, 1, 6, "", (ip, 443)) for ip in answers]

    assert leads_outside("lms.school.qa", dns(["8.8.8.8"]))
    # A public-looking name that points inside, now or later (checked at every fetch).
    assert not leads_outside("lms.school.qa", dns(["10.1.2.3"]))
    assert not leads_outside("lms.school.qa", dns(["8.8.8.8", "127.0.0.1"]))
    assert not leads_outside("lms.school.qa", dns(["fe80::1%eth0"]))
    assert not leads_outside("lms.school.qa", dns([]))

    def no_such_name(*a: Any, **k: Any) -> Any:
        raise OSError("no such host")
    assert not leads_outside("lms.school.qa", no_such_name)
    with pytest.raises(ValueError, match="public internet"):
        HttpJwks().keys("https://127.0.0.1/jwks")  # refused before any request is made


def test_lti_follows_the_setting_and_https(world: World, lti: Lti) -> None:
    with pytest.raises(Refused):
        lti.svc.register_platform(_actor(world, world.admin), world.school, name="x",
                                  issuer="http://insecure.example.com", client_id="c",
                                  deployment_ids=["d"], auth_login_url=f"{ISS}/a",
                                  jwks_url=f"{ISS}/j")
    _set(world, "interop.lti_enabled", False)
    with pytest.raises(Refused):
        _login(lti)


# ---- Open Badges 3.0 ------------------------------------------------------------------------


@pytest.fixture
def badges(world: World) -> BadgeService:
    _set(world, "interop.badges_enabled", True)
    return BadgeService(world.db, world.access, _throwaway(), TOOL)


def test_badges_need_teacher_checked_evidence_and_never_claim_a_qualification(
        world: World, badges: BadgeService) -> None:
    leader = _actor(world, world.admin)
    for name in ("Maths certificate", "شهادة الجبر", "NQF level 3 award"):
        with pytest.raises(Refused):
            badges.define(leader, world.school, framework_code=FW, standard_code="B10.01",
                          name_ar=None, name_en=name)
    with pytest.raises(NotFound):
        badges.define(_actor(world, world.teacher), world.school, framework_code=FW,
                      standard_code="B10.01", name_ar="الجمع", name_en=None)  # leaders only
    ach = badges.define(leader, world.school, framework_code=FW, standard_code="B10.01",
                        name_ar="الجمع", name_en="Adding")
    teacher = _actor(world, world.teacher)
    with pytest.raises(Refused):
        badges.award(teacher, ach.id, world.pupils[0], evidence_source="practice")
    award = badges.award(teacher, ach.id, world.pupils[0], evidence_source="supervised")
    assert badges.award(teacher, ach.id, world.pupils[0],
                        evidence_source="supervised").id == award.id  # idempotent
    with pytest.raises(NotFound):
        badges.award(_actor(world, world.outsider), ach.id, world.pupils[0],
                     evidence_source="teacher")


def test_credential_verifies_and_carries_no_pupil_identity(
        world: World, badges: BadgeService) -> None:
    ach = badges.define(_actor(world, world.admin), world.school, framework_code=FW,
                        standard_code="B10.02", name_ar="الطرح", name_en=None)
    award = badges.award(_actor(world, world.teacher), ach.id, world.pupils[0],
                         evidence_source="teacher")
    token = badges.credential(world.pupil_user, award.id)
    jwk = jwt.PyJWK.from_dict(badges.keys.badge_public_jwk)
    body = jwt.decode(token, jwk.key, algorithms=["EdDSA"], options={"verify_aud": False})
    assert "OpenBadgeCredential" in body["type"]
    text = json.dumps(body, ensure_ascii=False)
    pupil = world.schools.live_pupil(world.pupils[0])
    assert pupil is not None
    assert str(pupil.id) not in text and pupil.display_name not in text
    assert pupil.username not in text
    assert "qualification" not in body["credentialSubject"]["achievement"]["name"].lower()
    assert badges.status(award.id)["status"] == "valid"
    badges.revoke(_actor(world, world.admin), award.id, "entered in error")
    assert badges.status(award.id)["status"] == "revoked"


def test_passport_is_for_the_pupil_parent_and_staff_and_staff_views_are_logged(
        world: World, badges: BadgeService) -> None:
    ach = badges.define(_actor(world, world.admin), world.school, framework_code=FW,
                        standard_code="B10.03", name_ar="المعادلات", name_en=None)
    badges.award(_actor(world, world.teacher), ach.id, world.pupils[0], evidence_source="oral")
    with fake_access_log() as seen:
        assert len(badges.passport(world.pupil_user, world.pupils[0])) == 1
        assert len(badges.passport(world.parent, world.pupils[0])) == 1
        assert seen == []  # the pupil and their parent are not logged
        badges.passport(world.teacher, world.pupils[0])
        assert [s.what for s in seen] == ["b10.learner_passport"]
        assert seen[0].pupil_ids == (world.pupils[0],)
    with pytest.raises(NotFound):
        badges.passport(world.outsider, world.pupils[0])
    with pytest.raises(NotFound):
        badges.passport(world.pupil_user, world.pupils[1])  # another pupil's passport


# ---- agent API ------------------------------------------------------------------------------


def test_agents_never_get_personal_scopes_and_every_call_is_logged(world: World) -> None:
    svc = AgentService(world.db, world.access)
    admin = _actor(world, world.admin)
    with pytest.raises(Refused):
        svc.register(admin, world.school, name="Bot", purpose="Help", scopes=["standards:read"])
    _permit_agents(world)
    for scope in ("pupils:read", "answers:read", "messages:write"):
        with pytest.raises(Refused):
            svc.register(admin, world.school, name="Bot", purpose="Help", scopes=[scope])
    with pytest.raises(NotFound):
        svc.register(_actor(world, world.teacher), world.school, name="Bot", purpose="Help",
                     scopes=["standards:read"])
    issued = svc.register(admin, world.school, name="Bot", purpose="Plan lessons",
                          scopes=["standards:read"])
    assert issued.client.token_hash != issued.token and issued.token not in json.dumps(
        {"h": issued.client.token_hash})
    auth = f"Bearer {issued.token}"
    assert svc.authenticate(auth, "standards:read", "/standards").id == issued.client.id
    with pytest.raises(AgentDenied) as e1:
        svc.authenticate(auth, "classes:read", "/classes")
    assert e1.value.status == 403
    with pytest.raises(AgentDenied) as e2:
        svc.authenticate("Bearer rsk_deadbeef_nope", "standards:read", "/standards")
    assert e2.value.status == 401
    svc.revoke(admin, issued.client.id)
    with pytest.raises(AgentDenied):
        svc.authenticate(auth, "standards:read", "/standards")
    statuses = [c.status_code for c in svc.calls(admin, issued.client.id)]
    assert sorted(statuses) == [200, 401, 403]
    assert world.db.scalar(select(func.count()).select_from(AgentCall)) == 4
    assert all(not any(w in s for w in ("pupil", "parent", "answer")) for s in SCOPES)


def test_agent_tokens_expire(world: World) -> None:
    _permit_agents(world)
    svc = AgentService(world.db, world.access)
    issued = svc.register(_actor(world, world.admin), world.school, name="Bot", purpose="x",
                          scopes=["items:read"])
    later = AgentService(world.db, world.access,
                         now=lambda: datetime.now(UTC) + timedelta(days=91))
    with pytest.raises(AgentDenied):
        later.authenticate(f"Bearer {issued.token}", "items:read", "/items")


# ---- privacy registry -----------------------------------------------------------------------


def test_every_b10_table_is_classified_and_personal_tables_registered() -> None:
    import app.models  # noqa: F401 - registers every table
    from app.db import Base
    tables = [t for t in Base.metadata.tables
              if t.startswith(("interop_", "exam_prep_"))]
    assert len(tables) >= 12
    assert all(privacy.classification_of(t) is not None for t in tables)
    registered = {r.table for r in privacy.registered()}
    assert {"interop_badge_awards", "interop_lti_user_links",
            "exam_prep_enrolments"} <= registered


def test_badge_keys_come_from_the_environment_outside_development() -> None:
    from app.modules.interop.keys import KeysMissing, keys_for
    settings = get_settings().model_copy(update={"env": "production",
                                                 "interop_lti_private_key": None,
                                                 "interop_badge_private_key": None})
    with pytest.raises(KeysMissing):
        keys_for(settings)
    assert isinstance(_throwaway(), Keys)


# ---- public routes --------------------------------------------------------------------------


def test_public_routes_serve_case_jwks_and_refuse_agents_without_a_token(
        world: World, client: Any) -> None:
    docs = client.get("/ims/case/v1p0/CFDocuments")
    assert docs.status_code == 200
    assert any(d["identifier"] == case.ident(FW) for d in docs.json()["CFDocuments"])
    pkg = client.get(f"/ims/case/v1p0/CFPackages/{case.ident(FW)}")
    assert pkg.status_code == 200 and pkg.json()["CFDocument"]["adoptionStatus"] == "Draft"
    keys = client.get("/api/v1/interop/lti/jwks").json()["keys"]
    assert keys and all("d" not in k for k in keys)  # public halves only
    assert client.get("/api/v1/agent/standards").status_code == 401
    assert world.db.scalar(select(func.count()).select_from(AgentCall)) == 1  # logged


def test_a_class_sees_its_own_badges_and_only_leaders_withdraw(
        world: World, badges: BadgeService) -> None:
    w = world
    ach = badges.define(_actor(w, w.admin), w.school, framework_code=FW,
                        standard_code="B10.01", name_ar=None, name_en="Solves equations")
    badges.award(_actor(w, w.teacher), ach.id, w.pupils[0], evidence_source="oral")
    with fake_access_log() as seen:
        mine = badges.class_awards(_actor(w, w.teacher), w.klass)
    assert [s.what for s in seen] == ["b10.badges_class"]
    assert mine["enabled"] and not mine["can_withdraw"]
    by = {r["pupil_id"]: [b["name_en"] for b in r["badges"]] for r in mine["pupils"]}
    assert by == {str(p): (["Solves equations"] if p == w.pupils[0] else []) for p in w.pupils}
    assert badges.class_awards(_actor(w, w.admin), w.klass)["can_withdraw"]
    with pytest.raises(SchoolsNotFound):
        badges.class_awards(_actor(w, w.outsider), w.klass)
