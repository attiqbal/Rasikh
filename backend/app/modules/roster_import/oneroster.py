"""Reading a OneRoster 1.2 bulk CSV export (a zip) into a plan for one school. Pure code.

What is read, and only that (data minimisation, PDPPL):
- orgs.csv: which schools the file holds (the admin picks theirs).
- academicSessions.csv: the school year of each class.
- classes.csv: title, grades, school, terms.
- users.csv: sourcedId, enabledUser, given/preferred/family names, email (staff and guardians
  only), agentSourcedIds (pupil <-> guardian links), role (1.1 files) and primaryOrgSourcedId.
- roles.csv (1.2): each user's role at each org.
- enrollments.csv: who is in which class, as student or teacher.

Never read: demographics.csv (birth dates, sex, ethnicity: special-nature data with no purpose
here), passwords, phone numbers, user ids from other systems, pupils' emails. A pupil becomes a
first name and the initial of the family name, as everywhere in Rasikh.

Problems are reported by file, row number and a code, never with the row's values, so an
import report can be kept without holding personal data.
"""

import csv
import io
import re
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field

MAX_ZIP_BYTES = 10 * 1024 * 1024
MAX_FILE_BYTES = 30 * 1024 * 1024  # one CSV, uncompressed (zip-bomb guard)
MAX_ROWS = 50_000
REQUIRED = ("orgs.csv", "classes.csv", "users.csv", "enrollments.csv")
NEVER_READ = ("demographics.csv",)
STUDENT = "student"
TEACHER = "teacher"
GUARDIAN_ROLES = frozenset({"guardian", "parent", "relative"})
# Roles that are never granted from a file: a school admin grants them by hand.
NOT_IMPORTED_ROLES = frozenset({"administrator", "districtadministrator", "principal",
                                "siteadministrator", "systemadministrator", "proctor", "aide"})
YEAR = re.compile(r"^\d{4}$")


class RosterError(ValueError):
    """The file cannot be read at all (not a zip, a required CSV missing, too large)."""


@dataclass(frozen=True)
class Issue:
    file: str
    row: int  # 1-based data row (the header is row 0); 0 = the whole file
    code: str

    def as_dict(self) -> dict[str, object]:
        return {"file": self.file, "row": self.row, "code": self.code}


@dataclass(frozen=True)
class School:
    sourced_id: str
    name: str


@dataclass(frozen=True)
class PlannedClass:
    sourced_id: str
    title: str
    grade: int
    academic_year: str


@dataclass(frozen=True)
class PlannedTeacher:
    sourced_id: str
    email: str
    class_ids: tuple[str, ...]


@dataclass(frozen=True)
class PlannedPupil:
    sourced_id: str
    display_name: str  # first name + family initial
    class_ids: tuple[str, ...]
    guardian_ids: tuple[str, ...]


@dataclass(frozen=True)
class PlannedGuardian:
    sourced_id: str
    email: str


@dataclass
class Plan:
    school: School
    classes: list[PlannedClass] = field(default_factory=list)
    teachers: list[PlannedTeacher] = field(default_factory=list)
    pupils: list[PlannedPupil] = field(default_factory=list)
    guardians: list[PlannedGuardian] = field(default_factory=list)
    skipped_roles: dict[str, int] = field(default_factory=dict)
    issues: list[Issue] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        return {"classes": len(self.classes), "teachers": len(self.teachers),
                "pupils": len(self.pupils), "guardians": len(self.guardians),
                "guardian_links": sum(len(p.guardian_ids) for p in self.pupils),
                "issues": len(self.issues)}


@dataclass
class _User:
    row: int
    given: str
    preferred: str
    family: str
    email: str
    enabled: bool
    agents: tuple[str, ...]
    roles: set[tuple[str, str]]  # (role, org sourcedId or "")


def _rows(z: zipfile.ZipFile, name: str) -> Iterator[tuple[int, dict[str, str]]]:
    info = next((i for i in z.infolist() if i.filename.rsplit("/", 1)[-1].lower() == name),
                None)
    if info is None:
        return
    if info.file_size > MAX_FILE_BYTES:
        raise RosterError(f"{name} is too large")
    text = z.read(info).decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    for n, row in enumerate(reader, start=1):
        if n > MAX_ROWS:
            raise RosterError(f"{name} has more than {MAX_ROWS} rows")
        yield n, {(k or "").strip(): (v or "").strip() for k, v in row.items()
                  if isinstance(v, str)}


def _active(row: dict[str, str]) -> bool:
    return row.get("status", "").lower() not in ("tobedeleted", "inactive")


def _split(value: str) -> tuple[str, ...]:
    return tuple(x.strip() for x in value.split(",") if x.strip())


def grade_of(codes: str) -> int | None:
    """OneRoster (CEDS) grade codes to Rasikh's 0 (KG) to 12. The lowest grade wins for a
    mixed class. IT/PR (infant, preschool), 13, PS, UG and Other have no Rasikh grade."""
    found = []
    for code in _split(codes):
        c = code.upper()
        if c in ("PK", "TK", "KG"):
            found.append(0)
        elif c.isdigit() and 1 <= int(c) <= 12:
            found.append(int(c))
    return min(found) if found else None


def _year_of(session: dict[str, str]) -> str | None:
    sy = session.get("schoolYear", "")
    if YEAR.match(sy):
        return f"{int(sy) - 1}-{sy}"
    start, end = session.get("startDate", "")[:4], session.get("endDate", "")[:4]
    if YEAR.match(start) and YEAR.match(end) and int(end) - int(start) in (0, 1):
        return f"{start}-{int(start) + 1}"
    return None


def pupil_name(given: str, preferred: str, family: str) -> str | None:
    first = (preferred or given).split()
    if not first:
        return None
    name = first[0] + (f" {family.strip()[0]}." if family.strip() else "")
    if any(c.isdigit() for c in name) or "@" in name or len(name) > 30:
        return None
    return name


def open_zip(data: bytes) -> zipfile.ZipFile:
    if len(data) > MAX_ZIP_BYTES:
        raise RosterError("The file is larger than 10 MB.")
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise RosterError("This is not a zip file. Export OneRoster CSV as a zip.") from exc
    names = {i.filename.rsplit("/", 1)[-1].lower() for i in z.infolist()}
    missing = [n for n in REQUIRED if n not in names]
    if missing:
        raise RosterError("Missing from the zip: " + ", ".join(missing))
    return z


def schools_in(data: bytes) -> list[School]:
    z = open_zip(data)
    return [School(r["sourcedId"], r.get("name", "")) for _, r in _rows(z, "orgs.csv")
            if _active(r) and r.get("type", "school").lower() == "school" and r.get("sourcedId")]


def plan_for(data: bytes, school_sourced_id: str, default_year: str) -> Plan:
    z = open_zip(data)
    schools = {s.sourced_id: s for s in schools_in(data)}
    if school_sourced_id not in schools:
        raise RosterError("That school is not in the file.")
    plan = Plan(schools[school_sourced_id])
    issue = plan.issues.append
    present = {i.filename.rsplit("/", 1)[-1].lower() for i in z.infolist()}
    for skipped in NEVER_READ:
        if skipped in present:
            issue(Issue(skipped, 0, "not_read_by_design"))

    years = {r["sourcedId"]: _year_of(r) for _, r in _rows(z, "academicsessions.csv")
             if r.get("sourcedId")}

    classes: dict[str, PlannedClass] = {}
    for n, r in _rows(z, "classes.csv"):
        if not _active(r) or r.get("schoolSourcedId") != school_sourced_id:
            continue
        sid, title = r.get("sourcedId", ""), " ".join(r.get("title", "").split())[:80]
        grade = grade_of(r.get("grades", ""))
        year = next((y for t in _split(r.get("termSourcedIds", "")) if (y := years.get(t))),
                    default_year)
        if not sid or not title:
            issue(Issue("classes.csv", n, "missing_id_or_title"))
        elif grade is None:
            issue(Issue("classes.csv", n, "grade_not_k12"))
        else:
            classes[sid] = PlannedClass(sid, title, grade, year)

    users: dict[str, _User] = {}
    for n, r in _rows(z, "users.csv"):
        sid = r.get("sourcedId", "")
        if not sid or not _active(r):
            continue
        role = r.get("role", "").lower()  # OneRoster 1.1 files carry the role here
        users[sid] = _User(n, r.get("givenName", ""), r.get("preferredGivenName", ""),
                           r.get("familyName", ""), r.get("email", "").lower(),
                           r.get("enabledUser", "true").lower() != "false",
                           _split(r.get("agentSourcedIds", "")),
                           {(role, r.get("primaryOrgSourcedId", ""))} if role else set())
    for _, r in _rows(z, "roles.csv"):  # OneRoster 1.2
        u = users.get(r.get("userSourcedId", ""))
        if u is not None and _active(r):
            u.roles.add((r.get("role", "").lower(), r.get("orgSourcedId", "")))

    in_class: dict[str, dict[str, list[str]]] = {STUDENT: {}, TEACHER: {}}
    for n, r in _rows(z, "enrollments.csv"):
        cid, uid, role = r.get("classSourcedId", ""), r.get("userSourcedId", ""), \
            r.get("role", "").lower()
        if not _active(r) or cid not in classes:
            continue
        if role not in in_class:
            plan.skipped_roles[role or "unknown"] = plan.skipped_roles.get(role or "unknown",
                                                                         0) + 1
            continue
        if uid not in users:
            issue(Issue("enrollments.csv", n, "unknown_user"))
            continue
        in_class[role].setdefault(uid, []).append(cid)

    plan.classes = sorted(classes.values(), key=lambda c: (c.grade, c.title))
    for uid, cids in sorted(in_class[TEACHER].items()):
        u = users[uid]
        if not u.enabled:
            continue
        if "@" not in u.email:
            issue(Issue("users.csv", u.row, "teacher_without_email"))
            continue
        plan.teachers.append(PlannedTeacher(uid, u.email, tuple(sorted(set(cids)))))

    wanted_guardians: set[str] = set()
    for uid, cids in sorted(in_class[STUDENT].items()):
        u = users[uid]
        if not u.enabled:
            continue
        name = pupil_name(u.given, u.preferred, u.family)
        if name is None:
            issue(Issue("users.csv", u.row, "pupil_name_unusable"))
            continue
        guardians = tuple(a for a in u.agents if a in users and any(
            role in GUARDIAN_ROLES for role, _ in users[a].roles))
        # Links can be written on either side: the guardian's agentSourcedIds may name the pupil.
        guardians += tuple(g for g, gu in users.items() if uid in gu.agents and g not in guardians
                           and any(role in GUARDIAN_ROLES for role, _ in gu.roles))
        wanted_guardians.update(guardians)
        plan.pupils.append(PlannedPupil(uid, name, tuple(sorted(set(cids))), guardians))

    for gid in sorted(wanted_guardians):
        g = users[gid]
        if "@" not in g.email:
            issue(Issue("users.csv", g.row, "guardian_without_email"))
            continue
        plan.guardians.append(PlannedGuardian(gid, g.email))
    usable = {g.sourced_id for g in plan.guardians}
    plan.pupils = [PlannedPupil(p.sourced_id, p.display_name, p.class_ids,
                                tuple(g for g in p.guardian_ids if g in usable))
                   for p in plan.pupils]

    for u in users.values():
        for role, org in u.roles:
            if role in NOT_IMPORTED_ROLES and org in ("", school_sourced_id):
                plan.skipped_roles[role] = plan.skipped_roles.get(role, 0) + 1
    return plan
