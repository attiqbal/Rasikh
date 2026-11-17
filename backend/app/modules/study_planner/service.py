"""Study planner service: enrol in a plan, read today's tasks, mark tasks done.

Ownership is checked through identity on every call (invariant 7). Access to a plan is decided by
`app.core.entitlements` on the server (invariant 1). Enrolling in the plan you are already on, or
marking a task done twice, returns the same state instead of failing (invariant 6).
"""

from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.core import entitlements
from app.modules.curriculum import exams, learning_path
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.learn import skills as learn_skills
from app.modules.study_planner import templates
from app.modules.study_planner.models import Enrollment, TaskDone

LEVEL_RANK = {"building": 0, "not_started": 1, "solid": 2, "mastered": 3}
MAX_LEAD_DAYS = 60


class NotFound(Exception):
    pass


class NotEntitled(Exception):
    pass


class BadRequest(ValueError):
    pass


class ConsentRequired(Exception):
    pass


class PlannerService:
    def __init__(self, db: Session, identity: IdentityService, settings: Settings) -> None:
        self.db, self.identity, self.settings = db, identity, settings

    # ---------------------------------------------------------------- helpers
    def _profile_id(self, user: User, student_id: UUID) -> UUID:
        return self.identity.owned_profile(user, student_id).id

    def _active(self, profile_id: UUID, exam: str) -> Enrollment | None:
        return self.db.scalars(select(Enrollment).where(
            Enrollment.student_profile_id == profile_id, Enrollment.exam == exam,
            Enrollment.status == "active")).first()

    def _done(self, enrollment_id: UUID) -> set[str]:
        return set(self.db.scalars(select(TaskDone.task_key).where(
            TaskDone.enrollment_id == enrollment_id)))

    def weakest(self, profile_id: UUID, count: int,
                exam: str = templates.DEFAULT_EXAM) -> list[dict[str, Any]]:
        """Deterministic: lowest mastery level first, then lowest recent accuracy, then skill id.
        Skills with no question sets (an essay skill) are never picked for a practice focus."""
        skip = learning_path.essay_skills(exam)
        skills = [s for s in learn_skills.skill_map(self.db, profile_id, exam)["skills"]
                  if s["skill_id"] not in skip]
        def rank(s: dict[str, Any]) -> tuple[int, float, str]:
            acc = s["recent_accuracy"]
            return LEVEL_RANK.get(s["level"], 9), 0.5 if acc is None else acc, s["skill_id"]

        ranked = sorted(skills, key=rank)
        return [{"skill_id": s["skill_id"], "name": s["name"], "level": s["level"]}
                for s in ranked[:count]]

    # ---------------------------------------------------------------- catalogue
    @staticmethod
    def _exam(exam: str) -> str:
        """A live course's id, or NotFound."""
        try:
            if exams.get(exam).status != "live":
                raise NotFound
        except exams.UnknownExam as exc:
            raise NotFound from exc
        return exam

    def catalogue(self, exam: str = templates.DEFAULT_EXAM) -> dict[str, Any]:
        out = [templates.summary(plan) for plan in templates.load_all(self._exam(exam))
               if plan.status == "approved" or self.settings.serve_unreviewed_items]
        return {"schedule_version": templates.SCHEDULE_VERSION, "exam": exam, "plans": out}

    def _plan(self, plan_id: str, exam: str = templates.DEFAULT_EXAM) -> templates.Plan:
        plan = templates.get(plan_id, self._exam(exam))
        if plan is None or (plan.status != "approved" and not self.settings.serve_unreviewed_items):
            raise NotFound
        return plan

    def preview(self, plan_id: str, exam: str = templates.DEFAULT_EXAM) -> dict[str, Any]:
        """Free preview: the summary, the week outline and the full first week."""
        plan = self._plan(plan_id, exam)
        return {**templates.summary(plan), "outline": templates.outline(plan),
                "preview_days": [plan.day(n) for n in range(1, templates.PREVIEW_DAYS + 1)]}

    # ---------------------------------------------------------------- enrolment
    def enroll(self, user: User, student_id: UUID, plan_id: str, start: date | None,
               test_date: date | None, today: date,
               exam: str = templates.DEFAULT_EXAM) -> tuple[dict[str, Any], bool]:
        profile_id = self._profile_id(user, student_id)
        plan = self._plan(plan_id, exam)
        if not self.identity.has_consent(profile_id, "guardian_consent"):
            raise ConsentRequired
        if not entitlements.has_study_plan(self.settings, profile_id, plan_id, self.db):
            raise NotEntitled
        start = start or today
        if not today <= start <= date.fromordinal(today.toordinal() + MAX_LEAD_DAYS):
            raise BadRequest(
                f"The start date must be between today and {MAX_LEAD_DAYS} days from now.")
        if test_date is not None and test_date < start:
            raise BadRequest("The test date can't be before the start date.")
        current = self._active(profile_id, exam)
        if current is not None:
            if current.plan_id == plan_id:
                return self.state(user, student_id, today, exam), False
            raise BadRequest("You're already on a plan. End it first to switch plans.")
        self.db.add(Enrollment(student_profile_id=profile_id, exam=exam, plan_id=plan.plan_id,
                               plan_version=plan.version,
                               schedule_version=templates.SCHEDULE_VERSION,
                               start_date=start, test_date=test_date))
        self.db.flush()
        return self.state(user, student_id, today, exam), True

    def end(self, user: User, student_id: UUID, today: date,
            exam: str = templates.DEFAULT_EXAM) -> dict[str, Any]:
        profile_id = self._profile_id(user, student_id)
        current = self._active(profile_id, exam)
        if current is not None:
            current.status = "cancelled"
            current.ended_at = datetime.now(UTC)
            self.db.flush()
        return {"enrolled": False}

    # ---------------------------------------------------------------- reading the plan
    def _task_out(self, task: dict[str, Any], done: set[str], profile_id: UUID,
                  catalogue: dict[str, dict[str, Any]],
                  exam: str = templates.DEFAULT_EXAM) -> dict[str, Any]:
        out = {k: v for k, v in task.items()}
        out["done"] = task["key"] in done
        if task["type"] == "video":
            out["skill_id"] = catalogue[task["ref"]]["skill_id"]
        if task["type"] == "focus":
            out["skills"] = self.weakest(profile_id, int(task["count"]), exam)
        return out

    def _day_out(self, plan: templates.Plan, enr: Enrollment, n: int, done: set[str],
                 profile_id: UUID, catalogue: dict[str, dict[str, Any]]) -> dict[str, Any]:
        d = plan.day(n)
        tasks = [self._task_out(t, done, profile_id, catalogue, plan.exam) for t in d["tasks"]]
        return {"day": n, "date": templates.date_of(enr.start_date, n).isoformat(),
                "kind": d["kind"], "minutes": d["minutes"], "tasks": tasks,
                "complete": all(t["done"] for t in tasks)}

    def state(self, user: User, student_id: UUID, today: date,
              exam: str = templates.DEFAULT_EXAM) -> dict[str, Any]:
        profile_id = self._profile_id(user, student_id)
        enr = self._active(profile_id, self._exam(exam))
        if enr is None:
            return {"enrolled": False}
        plan = templates.get(enr.plan_id, exam)
        if plan is None or plan.version != enr.plan_version:
            # A newer template is a new version; the enrolment keeps the one it started on.
            # Only the current version is on disk, so say so rather than guess.
            return {"enrolled": True, "plan_id": enr.plan_id, "plan_version": enr.plan_version,
                    "error": "This plan version is no longer available."}
        done = self._done(enr.id)
        catalogue = templates.video_catalogue(templates.plan_dir(exam))
        n_today = templates.day_number(enr.start_date, today)
        keys_due = [t["key"] for d in plan.all_days()[:max(0, min(n_today - 1, plan.days))]
                    for t in d["tasks"]]
        overdue = [k for k in keys_due if k not in done]
        total = len(plan.task_keys())
        out: dict[str, Any] = {
            "enrolled": True, "plan_id": plan.plan_id, "exam": exam,
            "plan_version": enr.plan_version, "schedule_version": enr.schedule_version,
            "title": plan.title,
            "start_date": enr.start_date.isoformat(),
            "end_date": templates.date_of(enr.start_date, plan.days).isoformat(),
            "test_date": enr.test_date.isoformat() if enr.test_date else None,
            "day": n_today, "days": plan.days,
            "progress": {"done": len(done), "total": total,
                         "percent": round(100 * len(done) / total) if total else 0,
                         "overdue": len(overdue)},
        }
        if n_today < 1:
            out["status"] = "not_started"
            out["today"] = None
        elif n_today > plan.days:
            out["status"] = "finished"
            out["today"] = None
        else:
            out["status"] = "in_progress"
            out["today"] = self._day_out(plan, enr, n_today, done, profile_id, catalogue)
        # Catch-up: the oldest unfinished earlier day, so a missed day is never silently lost.
        first_overdue = next((d["day"] for d in plan.all_days()[:max(0, n_today - 1)]
                              if any(t["key"] not in done for t in d["tasks"])), None)
        out["catch_up"] = (self._day_out(plan, enr, first_overdue, done, profile_id, catalogue)
                           if first_overdue else None)
        return out

    def week(self, user: User, student_id: UUID, week: int,
             exam: str = templates.DEFAULT_EXAM) -> dict[str, Any]:
        profile_id = self._profile_id(user, student_id)
        enr = self._active(profile_id, self._exam(exam))
        plan = templates.get(enr.plan_id, exam) if enr else None
        if enr is None or plan is None or not 1 <= week <= len(plan.raw["weeks"]):
            raise NotFound
        done = self._done(enr.id)
        catalogue = templates.video_catalogue(templates.plan_dir(exam))
        days = [self._day_out(plan, enr, d["day"], done, profile_id, catalogue)
                for d in plan.raw["weeks"][week - 1]["days"]]
        return {"week": week, "skills": plan.raw["weeks"][week - 1]["skills"], "days": days}

    def mark(self, user: User, student_id: UUID, task_key: str, done: bool,
             exam: str = templates.DEFAULT_EXAM) -> dict[str, Any]:
        profile_id = self._profile_id(user, student_id)
        enr = self._active(profile_id, self._exam(exam))
        plan = templates.get(enr.plan_id, exam) if enr else None
        if enr is None or plan is None or task_key not in plan.task_keys():
            raise NotFound
        row = self.db.scalars(select(TaskDone).where(
            TaskDone.enrollment_id == enr.id, TaskDone.task_key == task_key)).first()
        if done and row is None:
            self.db.add(TaskDone(enrollment_id=enr.id, task_key=task_key))
        elif not done and row is not None:
            self.db.delete(row)
        self.db.flush()
        return {"task_key": task_key, "done": done}
