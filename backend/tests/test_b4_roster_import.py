"""B4: OneRoster 1.2 CSV import. Reads only what Rasikh needs (no demographics, no pupil
emails), previews before it writes, keeps guardian links so parents can consent (PDPPL Art. 17),
never duplicates on re-import, and only a school's own admin can run it (invariant 7)."""

import io
import uuid
import zipfile
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.contracts import testing
from app.modules.contracts.privacy import entry_for
from app.modules.identity import security
from app.modules.identity.models import User
from app.modules.roster_import import oneroster
from app.modules.roster_import.models import ImportLink
from app.modules.schools import service as schools_service
from app.modules.schools.models import MembershipRow, ParentLink, Pupil, RosterEntry, SchoolClass

S = "/api/v1/schools"
PASSWORD = "correct horse battery staple"  # noqa: S105 - test password

FILES = {
    "manifest.csv": "propertyName,value\nmanifest.version,1.0\noneroster.version,1.2\n",
    "orgs.csv": "sourcedId,status,name,type\nS1,active,Al Noor School,school\n"
                "S2,active,Other School,school\nD1,active,District,district\n",
    "academicSessions.csv": "sourcedId,title,type,startDate,endDate,schoolYear\n"
                            "Y1,2026-27,schoolYear,2026-09-01,2027-06-30,2027\n",
    "classes.csv": "sourcedId,status,title,grades,classType,schoolSourcedId,termSourcedIds\n"
                   "C1,active,Grade 4 Arabic,04,scheduled,S1,Y1\n"
                   "C2,active,KG Blue,KG,homeroom,S1,\n"
                   "C3,active,Infants,IT,homeroom,S1,\n"
                   "C9,active,Elsewhere,05,scheduled,S2,Y1\n",
    "users.csv": "sourcedId,status,enabledUser,username,givenName,familyName,preferredGivenName,"
                 "email,agentSourcedIds,primaryOrgSourcedId,phone\n"
                 "T1,active,true,t1,Huda,Saleh,,huda@alnoor.example.qa,,S1,555\n"
                 "T2,active,true,t2,No,Email,,,,S1,\n"
                 "P1,active,true,p1,Mariam,Al-Kuwari,Maryam,mariam@kids.example.qa,G1,S1,555\n"
                 "P2,active,true,p2,Omar,Haddad,,,,S1,\n"
                 "P3,active,true,p3,X1,Y,,,,S1,\n"
                 "G1,active,true,g1,Fatima,Al-Kuwari,,fatima@home.example.qa,P1,S1,555\n"
                 "G2,active,true,g2,Ahmed,Haddad,,ahmed@home.example.qa,P2,S1,\n"
                 "A1,active,true,a1,Admin,Person,,admin@alnoor.example.qa,,S1,\n",
    "roles.csv": "sourcedId,status,userSourcedId,roleType,role,orgSourcedId\n"
                 "R1,active,T1,primary,teacher,S1\nR2,active,T2,primary,teacher,S1\n"
                 "R3,active,P1,primary,student,S1\nR4,active,P2,primary,student,S1\n"
                 "R5,active,P3,primary,student,S1\nR6,active,G1,primary,guardian,S1\n"
                 "R7,active,G2,primary,parent,S1\nR8,active,A1,primary,administrator,S1\n",
    "enrollments.csv": "sourcedId,status,classSourcedId,schoolSourcedId,userSourcedId,role\n"
                       "E1,active,C1,S1,T1,teacher\nE2,active,C1,S1,T2,teacher\n"
                       "E3,active,C1,S1,P1,student\nE4,active,C2,S1,P1,student\n"
                       "E5,active,C1,S1,P2,student\nE6,active,C1,S1,P3,student\n"
                       "E7,active,C3,S1,P2,student\nE8,active,C1,S1,A1,administrator\n",
    "demographics.csv": "sourcedId,birthDate,sex\nP1,2017-01-01,female\n",
}


def make_zip(files: dict[str, str] = FILES) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, text in files.items():
            z.writestr(name, text)
    return buf.getvalue()


# ---- pure: the parser ----------------------------------------------------------------------

def test_plan_reads_only_what_is_needed_and_reports_problems_without_values() -> None:
    data = make_zip()
    assert [s.sourced_id for s in oneroster.schools_in(data)] == ["S1", "S2"]
    plan = oneroster.plan_for(data, "S1", "2026-2027")
    assert [(c.sourced_id, c.grade, c.academic_year) for c in plan.classes] == [
        ("C2", 0, "2026-2027"), ("C1", 4, "2026-2027")]
    assert [t.email for t in plan.teachers] == ["huda@alnoor.example.qa"]
    names = {p.sourced_id: p.display_name for p in plan.pupils}
    assert names == {"P1": "Maryam A.", "P2": "Omar H."}  # preferred name, family initial
    assert {p.sourced_id: p.guardian_ids for p in plan.pupils} == {"P1": ("G1",),
                                                                   "P2": ("G2",)}
    assert sorted(g.email for g in plan.guardians) == ["ahmed@home.example.qa",
                                                       "fatima@home.example.qa"]
    codes = {(i.file, i.code) for i in plan.issues}
    assert ("demographics.csv", "not_read_by_design") in codes
    assert ("classes.csv", "grade_not_k12") in codes
    assert ("users.csv", "teacher_without_email") in codes
    assert ("users.csv", "pupil_name_unusable") in codes
    assert plan.skipped_roles["administrator"] == 2  # the enrolment and the role
    report = repr([i.as_dict() for i in plan.issues])
    for value in ("Mariam", "mariam@", "Kuwari", "2017", "555"):
        assert value not in report
    # Pupils' own emails are never carried into the plan.
    assert "mariam@kids.example.qa" not in repr(plan)


def test_grades_and_bad_files() -> None:
    assert oneroster.grade_of("KG,01") == 0
    assert oneroster.grade_of("12") == 12
    assert oneroster.grade_of("13") is None
    with pytest.raises(oneroster.RosterError):
        oneroster.open_zip(b"not a zip")
    with pytest.raises(oneroster.RosterError):
        oneroster.open_zip(make_zip({"orgs.csv": "sourcedId\n"}))


# ---- API ----------------------------------------------------------------------------------

def _user(session: Session, email: str, role: str = "guardian") -> User:
    u = User(email=email, password_hash=security.hash_password(PASSWORD), role=role,
             account_type="parent", status="active", email_verified_at=schools_service._now())
    session.add(u)
    session.flush()
    return u


def login(client: TestClient, email: str) -> dict[str, str]:
    client.cookies.clear()
    r = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"X-CSRF-Token": r.json()["csrf_token"]}


@pytest.fixture
def files() -> Iterator[testing.FakeFileStore]:
    with testing.fake_file_store() as store:
        yield store


@pytest.fixture
def seen() -> Iterator[list[testing.LoggedAccess]]:
    with testing.fake_access_log() as log:
        yield log


@pytest.fixture
def school(client: TestClient, session: Session) -> tuple[str, str]:
    for email, role in [("staff@rasikh.example.com", "admin"), ("ministry@gov.example.com",
                                                                 "guardian"),
                        ("admin.a@a.example.com", "guardian"),
                        ("admin.b@b.example.com", "guardian")]:
        _user(session, email, role)
    h = login(client, "staff@rasikh.example.com")
    idem = {**h, "Idempotency-Key": uuid.uuid4().hex}
    nation = client.post(f"{S}/admin/authorities", headers=idem, json={
        "level": "nation", "kind": "nation", "name": "Qatar"}).json()["id"]
    orgs = []
    for n in ("A", "B"):
        org = client.post(f"{S}/admin/organisations", headers={
            **h, "Idempotency-Key": uuid.uuid4().hex}, json={
            "name": f"School {n}", "nation_id": nation, "curriculum_type": "national",
            "controller_name": f"School {n} LLC"}).json()["id"]
        assert client.put(f"{S}/orgs/{org}/staff", headers=h, json={
            "email": f"admin.{n.lower()}@{n.lower()}.example.com",
            "role": "school_admin"}).status_code == 200
        orgs.append(org)
    client.put(f"{S}/admin/authorities/{nation}/admins", headers=h,
               json={"email": "ministry@gov.example.com"})
    # B0 hard gate: the NCSA special-nature permit is on record for the nation.
    assert client.post("/api/v1/privacy/permits", headers={
        **h, "Idempotency-Key": uuid.uuid4().hex}, json={
        "reference": "NCSA-TEST-B4", "holder": "Ministry pilot", "granted_on": "2026-01-01",
        "authority_id": nation}).status_code == 201
    h = login(client, "ministry@gov.example.com")
    assert client.put(f"{S}/settings/nation/{nation}/pupils.real_pupils_permitted", headers=h,
                      json={"value": True, "reason": "PDPPL permission"}).status_code == 200
    client.cookies.clear()
    return orgs[0], orgs[1]


def upload(client: TestClient, h: dict[str, str], org: str, data: bytes,
           school: str | None = "S1") -> dict[str, object]:
    q = "?year=2026-2027" + (f"&school={school}" if school else "")
    r = client.post(f"{S}/orgs/{org}/roster-imports{q}", headers={
        **h, "Content-Type": "application/zip"}, content=data)
    assert r.status_code == 200, r.text
    return dict(r.json())


@pytest.mark.usefixtures("files")
def test_preview_then_apply_creates_classes_staff_pupils_and_guardian_links(
        client: TestClient, session: Session, school: tuple[str, str],
        seen: list[testing.LoggedAccess]) -> None:
    a, b = school
    hb = login(client, "admin.b@b.example.com")
    assert client.post(f"{S}/orgs/{a}/roster-imports?year=2026-2027&school=S1", headers={
        **hb, "Content-Type": "application/zip"}, content=make_zip()).status_code == 404

    h = login(client, "admin.a@a.example.com")
    assert upload(client, h, a, make_zip(), school=None)["choose_school"] == [
        {"sourced_id": "S1", "name": "Al Noor School"},
        {"sourced_id": "S2", "name": "Other School"}]
    prev = upload(client, h, a, make_zip())
    assert prev["status"] == "previewed"
    assert prev["issues"][0]["code"] == "real_pupils_not_enabled"  # type: ignore[index]
    r = client.post(f"{S}/orgs/{a}/roster-imports/{prev['id']}/apply", headers=h)
    assert r.status_code == 409  # pupils need the school's switch first
    assert session.scalar(select(SchoolClass).where(SchoolClass.organisation_id == a)) is None

    assert client.put(f"{S}/settings/school/{a}/pupils.real_pupils_enabled", headers=h,
                      json={"value": True}).status_code == 200
    prev = upload(client, h, a, make_zip())
    counts = prev["counts"]
    assert counts["classes"] == 2 and counts["pupils"] == 2  # type: ignore[index]
    assert counts["guardian_links"] == 2  # type: ignore[index]
    r = client.post(f"{S}/orgs/{a}/roster-imports/{prev['id']}/apply", headers=h)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["counts"]["classes_created"] == 2
    assert out["counts"]["pupils_created"] == 2
    assert out["counts"]["teacher_accounts_created"] == 1
    assert out["counts"]["guardian_links_confirmed"] == 2
    assert {s["display_name"] for s in out["sign_ins"]} == {"Maryam A.", "Omar H."}
    assert len(seen) == 1 and len(seen[0].pupil_ids) == 2  # access to pupil data is logged

    pupils = session.scalars(select(Pupil).where(Pupil.organisation_id == a)).all()
    assert {p.consent_status for p in pupils} == {"pending"}  # no sign-in before consent
    maryam = next(p for p in pupils if p.display_name == "Maryam A.")
    assert len(session.scalars(select(RosterEntry).where(
        RosterEntry.pupil_id == maryam.id)).all()) == 2  # Grade 4 Arabic and KG Blue
    parent = session.scalar(select(User).where(User.email == "fatima@home.example.qa"))
    assert parent is not None and parent.password_hash is None
    assert session.scalar(select(ParentLink).where(ParentLink.pupil_id == maryam.id,
                                                   ParentLink.parent_user_id == parent.id))
    teacher = session.scalar(select(User).where(User.email == "huda@alnoor.example.qa"))
    assert teacher is not None
    roles = {(m.role, m.scope_level) for m in session.scalars(select(MembershipRow).where(
        MembershipRow.person_id == teacher.id, MembershipRow.revoked_at.is_(None)))}
    assert roles == {("teacher", 3), ("teacher", 4)}  # the school and the class
    # Nobody was made an admin from the file; the pupil's own email went nowhere.
    assert session.scalar(select(User).where(User.email == "admin@alnoor.example.qa")) is None
    assert session.scalar(select(User).where(User.email == "mariam@kids.example.qa")) is None

    # Applying twice is refused and repeats nothing (sign-in secrets are never shown again).
    again = client.post(f"{S}/orgs/{a}/roster-imports/{prev['id']}/apply", headers=h)
    assert again.status_code == 409
    run = client.get(f"{S}/orgs/{a}/roster-imports/{prev['id']}", headers=h).json()
    assert run["status"] == "applied" and "secret" not in repr(run)

    # Next term's file: nothing is duplicated.
    prev2 = upload(client, h, a, make_zip())
    assert prev2["counts"]["pupil_already_imported"] == 2  # type: ignore[index]
    out2 = client.post(f"{S}/orgs/{a}/roster-imports/{prev2['id']}/apply", headers=h).json()
    assert out2["counts"].get("pupils_created", 0) == 0
    assert out2["counts"]["classes_existing"] == 2 and out2["sign_ins"] == []
    assert len(session.scalars(select(Pupil).where(Pupil.organisation_id == a)).all()) == 2


@pytest.mark.usefixtures("files")
@pytest.mark.usefixtures("seen")
def test_pupil_erase_removes_their_import_links(
        client: TestClient, session: Session, school: tuple[str, str]) -> None:
    a, _ = school
    h = login(client, "admin.a@a.example.com")
    client.put(f"{S}/settings/school/{a}/pupils.real_pupils_enabled", headers=h,
               json={"value": True})
    prev = upload(client, h, a, make_zip())
    out = client.post(f"{S}/orgs/{a}/roster-imports/{prev['id']}/apply", headers=h).json()
    pupil_id = uuid.UUID(out["sign_ins"][0]["pupil_id"])
    entry = entry_for("roster_import_links")
    assert entry is not None and entry.erase_fn is not None and entry.export_fn is not None
    assert entry.export_fn(session, pupil_id)[0]["source"] == "OneRoster import"
    assert entry.erase_fn(session, pupil_id) == 1
    assert session.scalar(select(ImportLink).where(ImportLink.target_id == pupil_id)) is None
