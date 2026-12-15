"""OneRoster import: preview, then apply (B4).

Two steps so nothing is created by surprise: the school admin uploads the zip and sees counts
and problems (preview); applying creates classes, teacher accounts and roles, pupils (with
their sign-in slips, shown once) and guardian links. Every write goes through the schools and
identity services, so their rules hold: real pupils only where the authority permits and the
school has switched it on, pupil names minimised, a pupil cannot sign in until a linked parent
consents (PDPPL Article 17), only school admins grant roles.

Re-importing next term's file reuses the links from sourcedId to Rasikh ids, so nothing is
duplicated. Nothing is deleted by an import: a pupil missing from the new file is reported for
the school to act on (leavers are a school decision, with its retention rules).
"""

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.admin_audit import service as audit
from app.modules.contracts.files import FileError, FileNotFound, FileScope, file_store
from app.modules.contracts.privacy import log_access
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService, InvalidInput
from app.modules.identity.sso_service import StaffSignIn
from app.modules.roster_import import oneroster
from app.modules.roster_import.models import ImportLink, ImportRun
from app.modules.schools import models as school_models
from app.modules.schools import service as schools
from app.modules.schools.access import Actor
from app.modules.schools.settings import REAL_PUPILS_ENABLED
from app.modules.schools.store import chain_for
from app.modules.tenancy.memberships import Role
from app.modules.tenancy.scopes import Level

KEEP_FILE_DAYS = 7
PURPOSE = "b4.oneroster"


class NotFound(Exception):
    pass


class Invalid(ValueError):
    pass


def now() -> datetime:
    return datetime.now(UTC)


@dataclass
class Preview:
    run: ImportRun | None
    schools: list[oneroster.School]


class RosterImport:
    def __init__(self, db: Session, identity: IdentityService, settings: Settings) -> None:
        self.db = db
        self.schools = schools.Schools(db, identity)
        self.accounts = StaffSignIn(db, identity, settings)

    def _admin(self, user: User, org_id: UUID) -> Actor:
        actor = self.schools.actor(user)
        if self.db.get(school_models.Organisation, org_id) is None \
                or not actor.manages_school(org_id):
            raise NotFound
        return actor

    def _links(self, org_id: UUID, kind: str) -> dict[str, UUID]:
        rows = self.db.execute(select(ImportLink.sourced_id, ImportLink.target_id).where(
            ImportLink.organisation_id == org_id, ImportLink.kind == kind))
        return {sid: target for sid, target in rows}

    def _real_pupils_on(self, org_id: UUID) -> bool:
        chain = chain_for(self.db, Level.SCHOOL, org_id)
        return self.schools.store.resolve(REAL_PUPILS_ENABLED.key, chain).value is True

    # ---- preview ------------------------------------------------------------------------
    def preview(self, user: User, org_id: UUID, data: bytes, school_sourced_id: str | None,
                default_year: str) -> Preview:
        self._admin(user, org_id)
        try:
            found = oneroster.schools_in(data)
            if school_sourced_id is None:
                if len(found) != 1:
                    return Preview(None, found)
                school_sourced_id = found[0].sourced_id
            plan = oneroster.plan_for(data, school_sourced_id, default_year)
        except oneroster.RosterError as exc:
            raise Invalid(str(exc)) from exc
        counts = plan.counts() | self._already(org_id, plan) | {
            "skipped_roles": dict(sorted(plan.skipped_roles.items()))}
        issues = [i.as_dict() for i in plan.issues]
        if plan.pupils and not self._real_pupils_on(org_id):
            issues.insert(0, {"file": "", "row": 0, "code": "real_pupils_not_enabled"})
        try:
            stored = file_store(self.db).put(
                organisation_id=org_id, owner_id=user.id, filename="oneroster.zip",
                content_type="application/zip", data=data, scope=FileScope.SCHOOL,
                purpose=PURPOSE, retention_days=KEEP_FILE_DAYS)
        except FileError as exc:
            raise Invalid(str(exc)) from exc
        run = ImportRun(organisation_id=org_id, started_by=user.id,
                        school_sourced_id=school_sourced_id, default_year=default_year,
                        file_sha256=hashlib.sha256(data).hexdigest(), file_id=stored.id,
                        status="previewed", counts=counts, issues=issues)
        self.db.add(run)
        self.db.flush()
        audit.record(self.db, user.id, "roster_import_previewed", "roster_import_run",
                     str(run.id), {"counts": plan.counts()})
        return Preview(run, found)

    def _already(self, org_id: UUID, plan: oneroster.Plan) -> dict[str, int]:
        out = {}
        for kind, items in (("class", plan.classes), ("teacher", plan.teachers),
                            ("pupil", plan.pupils), ("guardian", plan.guardians)):
            have = self._links(org_id, kind)
            out[f"{kind}_already_imported"] = sum(1 for x in items if x.sourced_id in have)
        have_pupils = self._links(org_id, "pupil")
        in_file = {p.sourced_id for p in plan.pupils}
        out["imported_pupils_not_in_file"] = sum(1 for s in have_pupils if s not in in_file)
        return out

    def run(self, user: User, org_id: UUID, run_id: UUID) -> ImportRun:
        self._admin(user, org_id)
        row = self.db.scalar(select(ImportRun).where(ImportRun.id == run_id,
                                                     ImportRun.organisation_id == org_id))
        if row is None:
            raise NotFound
        return row

    # ---- apply --------------------------------------------------------------------------
    def apply(self, user: User, org_id: UUID, run_id: UUID) -> dict[str, Any]:
        """Returns the result with new pupils' sign-in slips. The slips are shown only in this
        answer; a second apply of the same run is refused (409), never repeated."""
        actor = self._admin(user, org_id)
        run = self.db.scalar(select(ImportRun).where(
            ImportRun.id == run_id, ImportRun.organisation_id == org_id).with_for_update())
        if run is None:
            raise NotFound
        if run.status != "previewed":
            raise Invalid("This import was already applied. Upload the file again to re-run it.")
        if run.created_at + timedelta(days=KEEP_FILE_DAYS) <= now() or run.file_id is None:
            run.status = "expired"
            raise Invalid("This preview has expired. Upload the file again.")
        store = file_store(self.db)
        try:
            data = store.read(run.file_id, organisation_id=org_id)
        except FileNotFound as exc:
            run.status = "expired"
            raise Invalid("This preview has expired. Upload the file again.") from exc
        if hashlib.sha256(data).hexdigest() != run.file_sha256:
            raise Invalid("The stored file changed. Upload it again.")
        plan = oneroster.plan_for(data, run.school_sourced_id, run.default_year)
        if plan.pupils and not self._real_pupils_on(org_id):
            raise Invalid("This school does not enrol real pupils yet. Its authority must "
                          "permit it and the school must switch it on.")
        result = _Apply(self, actor, user, run).go(plan)
        # The answer shows the new pupils' names and sign-in slips to this admin.
        log_access(self.db, viewer_id=user.id, organisation_id=org_id, object_id=run.id,
                   what="b4.roster_import_sign_in_slips",
                   pupil_ids=[UUID(s["pupil_id"]) for s in result["sign_ins"]])
        store.delete(run.file_id, organisation_id=org_id, actor_id=user.id)
        run.file_id, run.status, run.applied_at, run.applied_by = None, "applied", now(), user.id
        run.result = {k: v for k, v in result.items() if k != "sign_ins"}
        run.issues = run.issues + result["issues"]
        audit.record(self.db, user.id, "roster_import_applied", "roster_import_run",
                     str(run.id), {"result": result["counts"]})
        self.db.flush()
        return result


class _Apply:
    def __init__(self, svc: RosterImport, actor: Actor, user: User,
                 run: ImportRun) -> None:
        self.svc, self.actor, self.user, self.run = svc, actor, user, run
        self.db, self.org = svc.db, run.organisation_id
        self.counts: dict[str, int] = {}
        self.issues: list[dict[str, Any]] = []

    def _count(self, key: str, n: int = 1) -> None:
        self.counts[key] = self.counts.get(key, 0) + n

    def _issue(self, file: str, code: str) -> None:
        self.issues.append({"file": file, "row": 0, "code": code})

    def _link(self, kind: str, sourced_id: str, target: UUID) -> None:
        self.db.add(ImportLink(organisation_id=self.org, kind=kind, sourced_id=sourced_id,
                               target_id=target, first_run_id=self.run.id))
        self.db.flush()

    def go(self, plan: oneroster.Plan) -> dict[str, Any]:
        classes = self._classes(plan)
        self._teachers(plan, classes)
        sign_ins, pupils = self._pupils(plan, classes)
        self._guardians(plan, pupils)
        return {"counts": self.counts, "issues": self.issues, "sign_ins": sign_ins}

    def _classes(self, plan: oneroster.Plan) -> dict[str, UUID]:
        have = self.svc._links(self.org, "class")
        out = {}
        for c in plan.classes:
            if c.sourced_id in have:
                out[c.sourced_id] = have[c.sourced_id]
                self._count("classes_existing")
                continue
            try:
                with self.db.begin_nested():
                    made = self.svc.schools.create_class(self.actor, self.org, c.title, c.grade,
                                                         c.academic_year)
            except schools.Invalid:
                self._issue("classes.csv", "class_refused")
                continue
            self._link("class", c.sourced_id, made.id)
            out[c.sourced_id] = made.id
            self._count("classes_created")
        return out

    def _account(self, kind: str, sourced_id: str, email: str) -> User | None:
        have = self.svc._links(self.org, kind)
        if sourced_id in have:
            user = self.db.get(User, have[sourced_id])
            if user is not None and user.status == "active":
                return user
        try:
            with self.db.begin_nested():
                user, created = self.svc.accounts.provision_account(self.user.id, email, kind)
        except InvalidInput:
            self._issue("users.csv", f"{kind}_email_refused")
            return None
        if created:
            self._count(f"{kind}_accounts_created")
        if sourced_id not in have:
            self._link(kind, sourced_id, user.id)
        return user

    def _teachers(self, plan: oneroster.Plan, classes: dict[str, UUID]) -> None:
        for t in plan.teachers:
            user = self._account("teacher", t.sourced_id, t.email)
            if user is None:
                continue
            try:
                with self.db.begin_nested():
                    self.svc.schools.grant_staff(self.actor, self.org, user.email, Role.TEACHER)
                    for cid in t.class_ids:
                        if cid in classes:
                            self.svc.schools.assign_teacher(self.actor, classes[cid], user.email)
                            self._count("teacher_class_assignments")
            except (schools.Invalid, schools.NotFound):
                self._issue("enrollments.csv", "teacher_role_refused")
                continue
            self._count("teachers")

    def _pupils(self, plan: oneroster.Plan, classes: dict[str, UUID]
                ) -> tuple[list[dict[str, Any]], dict[str, UUID]]:
        have = self.svc._links(self.org, "pupil")
        pupils: dict[str, UUID] = {}
        new_by_class: dict[UUID, list[oneroster.PlannedPupil]] = {}
        for p in plan.pupils:
            in_classes = [classes[c] for c in p.class_ids if c in classes]
            if not in_classes:
                self._issue("enrollments.csv", "pupil_without_imported_class")
                continue
            if p.sourced_id in have:
                pupils[p.sourced_id] = have[p.sourced_id]
                self._count("pupils_existing")
            else:
                new_by_class.setdefault(in_classes[0], []).append(p)
        sign_ins: list[dict[str, Any]] = []
        for class_id, group in new_by_class.items():
            for i in range(0, len(group), schools.MAX_GENERATED):
                chunk = group[i:i + schools.MAX_GENERATED]
                try:
                    with self.db.begin_nested():
                        issued = self.svc.schools.add_pupils(self.actor, class_id,
                                                             [p.display_name for p in chunk])
                except (schools.Invalid, schools.NotYet):
                    self._issue("users.csv", "pupils_refused")
                    continue
                for p, s in zip(chunk, issued, strict=True):
                    self._link("pupil", p.sourced_id, s.pupil_id)
                    pupils[p.sourced_id] = s.pupil_id
                    sign_ins.append({"pupil_id": str(s.pupil_id), "display_name": s.display_name,
                                     "username": s.username, "secret": s.secret,
                                     "class_id": str(class_id)})
                    self._count("pupils_created")
        for p in plan.pupils:
            if p.sourced_id not in pupils:
                continue
            for cid in p.class_ids:
                if cid in classes and self.svc.schools.enrol_pupil(
                        self.actor, classes[cid], pupils[p.sourced_id]):
                    self._count("pupil_class_enrolments")
        return sign_ins, pupils

    def _guardians(self, plan: oneroster.Plan, pupils: dict[str, UUID]) -> None:
        emails = {g.sourced_id: g.email for g in plan.guardians}
        accounts: dict[str, User] = {}
        for p in plan.pupils:
            if p.sourced_id not in pupils:
                continue
            for gid in p.guardian_ids:
                if gid not in accounts:
                    user = self._account("guardian", gid, emails[gid])
                    if user is None:
                        continue
                    accounts[gid] = user
                try:
                    with self.db.begin_nested():
                        self.svc.schools.link_parent(self.actor, self.org, accounts[gid].email,
                                                     pupils[p.sourced_id])
                except (schools.Invalid, schools.NotFound):
                    self._issue("users.csv", "guardian_link_refused")
                    continue
                self._count("guardian_links_confirmed")
