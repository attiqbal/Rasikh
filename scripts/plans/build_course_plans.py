"""Build the Sprint, Prep and Mastery study-plan templates for the GRE and the GMAT, in
content/<exam>/plans/. The output is committed so it can be reviewed like any other content; run
this again after changing the rules below and commit the diff.

    python scripts/plans/build_course_plans.py            write the plans
    python scripts/plans/build_course_plans.py --check    exit 1 if a committed plan is stale

Rules (course-plan-template-v1):
- A plan follows the course's learning path (content/<exam>/learning_path.json): the units of each
  section in teaching order, with the sections interleaved so no week is one-sided.
- A skill is taught as lesson -> practice -> timed practice. Longer plans add an "apply" day and
  flashcards. When every skill of a unit has been taught, the unit check follows.
- The essay skill (GRE Analyze an Issue) is taught as lesson -> timed essay; it has no question sets.
- Full mocks sit on fixed days, each followed by a mistake-review task.
- Study days the teaching does not fill are the second pass: they alternate between a focus day
  (the server picks the student's weakest skills at read time, from the mastery model, never an
  AI) and a timed mixed set on one section.
- These plans schedule no videos: the lessons carry the teaching. A later version can add the
  lecture videos once their audio is signed off.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METHOD = "course-plan-template-v1"
# GMAT plans are at version 2 (2026-12-04): two critical reasoning skills joined the path (GM-VR-06, GM-VR-07)
# and the summary says that day 1 is a full mock. A changed plan goes back to draft until it is released again.
PLAN_VERSION = {"gre": 1, "gmat": 2}
DAY_ONE_NOTE = {"gmat": " Day 1 is a full 145-minute mock to set your baseline, so keep the first day free; "
                        "the daily target applies from day 2."}

EXAMS = {
    "gre": dict(
        name="GRE", mock_minutes=90,
        mock_title="Full mock exam {n}: Verbal and Quant, two timed parts each",
        sections={"verbal_reasoning": "Verbal Reasoning", "quantitative_reasoning": "Quantitative Reasoning"}),
    "gmat": dict(
        name="GMAT", mock_minutes=145,
        mock_title="Full mock exam {n} (three timed sections, with the break)",
        sections={"quantitative_reasoning": "Quantitative Reasoning", "verbal_reasoning": "Verbal Reasoning",
                  "data_insights": "Data Insights"}),
}

SPEC = {
    "sprint": dict(
        title="Sprint: 30-day crash course", days=30, week_rest=(), minutes=70, pair=True,
        mocks={1: 1, 10: 2, 19: 3, 27: 4}, end_light=[30],
        summary="One month, every day, about 70 minutes a day. Two skills a day: the lesson and a "
                "practice set, then a timed set on each skill, a unit check for every unit and "
                "four full mocks.",
        best_for="Your test is 4 to 6 weeks away and you want a structured sprint."),
    "prep": dict(
        title="Prep: 3-month course", days=91, week_rest=(7,), minutes=45, pair=False,
        mocks={1: 1, 30: 2, 51: 3, 72: 4, 86: 5}, end_light=[91],
        summary="Thirteen weeks, six days a week, about 45 minutes a day. Every skill gets a learn day "
                "and a sharpen day, every unit ends with a unit check, then a second pass on your "
                "weakest skills. Five full mocks.",
        best_for="Your test is about 3 months away: the standard full preparation."),
    "mastery": dict(
        title="Mastery: 6-month course", days=182, week_rest=(6, 7), minutes=35, pair=False,
        mocks={1: 1, 36: 2, 64: 3, 92: 4, 120: 5, 148: 6, 172: 7}, end_light=[182],
        summary="Twenty-six weeks, five days a week, about 35 minutes a day. Every skill over three "
                "days (learn, apply, sharpen) with spaced flashcards, a unit check after every unit, "
                "then a long second pass on your weakest skills. Seven full mocks.",
        best_for="Your test is 5 to 7 months away, or you want to build the foundations properly."),
}


class Course:
    def __init__(self, exam: str) -> None:
        self.exam = exam
        self.cfg = EXAMS[exam]
        d = ROOT / "content" / exam
        self.out = d / "plans"
        skills = json.loads((d / "blueprint/skills.json").read_text())["skills"]
        self.name = {s["skill_id"]: s["name"] for s in skills}
        self.section = {s["skill_id"]: s["section"] for s in skills}
        structure = json.loads((d / "blueprint/test_structure.json").read_text())
        # Minutes a question takes on the real test, per section.
        self.per = {s["section"]: s["minutes"] / s["questions"] for s in structure["sections"] if s.get("questions")}
        path = json.loads((d / "learning_path.json").read_text())
        self.subjects = [[u for u in s["units"]] for s in path["subjects"]]
        self.essay = {k for s in path["subjects"] for u in s["units"] if u.get("check") is False for k in u["skills"]}
        self.unit_of = {k: u for s in path["subjects"] for u in s["units"] for k in u["skills"]}

    # ------------------------------------------------------------------ order
    def order(self) -> list[str]:
        """Skills in path order within a section, sections interleaved in proportion."""
        lists = [[k for u in units for k in u["skills"]] for units in self.subjects]
        pos = [0] * len(lists)
        out: list[str] = []
        while any(p < len(lst) for p, lst in zip(pos, lists)):
            i = min((i for i, lst in enumerate(lists) if pos[i] < len(lst)),
                    key=lambda i: (pos[i] / len(lists[i]), i))
            out.append(lists[i][pos[i]])
            pos[i] += 1
        return out

    # ------------------------------------------------------------------ tasks
    def practice(self, skill: str, n: int, timed: bool = False) -> dict:
        return {"type": "practice", "skill_id": skill, "questions": n, "timed": timed,
                "title": f"{'Timed' if timed else 'Practice'}: {self.name[skill]} ({n} questions)",
                "minutes": round(n * self.per[self.section[skill]])}

    def section_set(self, section: str, n: int) -> dict:
        return {"type": "practice", "section": section, "questions": n, "timed": True,
                "title": f"Timed mixed set: {self.cfg['sections'][section]} ({n} questions)",
                "minutes": round(n * self.per[section])}

    def reading(self, skill: str) -> dict:
        return {"type": "reading", "skill_id": skill, "title": f"Lesson: {self.name[skill]}", "minutes": 12}

    def essay_task(self, skill: str) -> dict:
        return {"type": "essay", "skill_id": skill, "title": "Write a timed Issue essay (30 minutes), then check it against the list",
                "minutes": 35}

    def unit_check(self, unit: dict) -> dict:
        k = len(unit["skills"])
        per = min(max(2, -(-10 // k)), 20 // k)  # same rule as unit-check-v1
        mins = sum(per * self.per[self.section[s]] for s in unit["skills"])
        return {"type": "unit_check", "unit_id": unit["id"], "questions": per * k,
                "title": f"Unit check: {unit['title']} ({per * k} mixed questions)", "minutes": round(mins)}

    @staticmethod
    def flashcards() -> dict:
        return {"type": "flashcards", "title": "Flashcards due today", "minutes": 8}

    def mock(self, n: int) -> dict:
        return {"type": "mock", "number": n, "title": self.cfg["mock_title"].format(n=n),
                "minutes": self.cfg["mock_minutes"]}

    @staticmethod
    def mock_review(n: int) -> dict:
        return {"type": "mock_review", "number": n,
                "title": f"Review mock {n}: sort every miss into its bin and redo it cold", "minutes": 40}

    def focus(self, k: int, n: int) -> dict:
        per = sum(self.per.values()) / len(self.per)
        return {"type": "focus", "choose": "weakest_skills", "count": k, "questions": n,
                "title": f"Focus: your {k} weakest skills ({n} questions each)", "minutes": round(k * n * per)}

    # ------------------------------------------------------------------ days
    def bundle(self, plan: str, skill: str) -> list[list[dict]]:
        """The study days one skill takes in a plan (each a list of tasks)."""
        if skill in self.essay:
            if plan == "sprint":
                return [[self.reading(skill), self.essay_task(skill)]]
            if plan == "prep":
                return [[self.reading(skill), self.essay_task(skill)], [self.essay_task(skill), self.flashcards()]]
            return [[self.reading(skill), self.flashcards()], [self.essay_task(skill)],
                    [self.essay_task(skill), self.flashcards()]]
        if plan == "sprint":
            return [[self.reading(skill), self.practice(skill, 10)]]
        if plan == "prep":
            return [[self.reading(skill), self.practice(skill, 15)],
                    [self.practice(skill, 15, timed=True), self.flashcards()]]
        return [[self.reading(skill), self.practice(skill, 10)],
                [self.practice(skill, 15), self.flashcards()],
                [self.practice(skill, 12, timed=True), self.flashcards()]]

    def teaching(self, plan_id: str, pair: bool) -> list[list[dict]]:
        seq = self.order()
        days: list[list[dict]] = []
        taught: set[str] = set()
        checked: set[str] = set()

        def unit_days(skills: list[str]) -> list[list[dict]]:
            out = []
            for sk in skills:
                taught.add(sk)
                u = self.unit_of[sk]
                if u.get("check") is not False and u["id"] not in checked and set(u["skills"]) <= taught:
                    checked.add(u["id"])
                    out.append([self.unit_check(u), self.flashcards()])
            return out

        if pair:
            for i in range(0, len(seq), 2):
                days.append([t for sk in seq[i:i + 2] for day in self.bundle(plan_id, sk) for t in day])
            # Second pass in the sprint: a timed set on each skill, two skills a day, and the unit
            # checks as the units complete.
            waiting: list[list[dict]] = []
            for i in range(0, len(seq), 2):
                pair_skills = seq[i:i + 2]
                tasks = [self.essay_task(sk) if sk in self.essay else self.practice(sk, 12, timed=True)
                         for sk in pair_skills]
                waiting.extend(unit_days(pair_skills))
                # At most one unit check a day, so no day runs long; the rest wait their turn.
                check = [waiting.pop(0)[0]] if waiting else []
                days.append(tasks + check + [self.flashcards()])
            days.extend(waiting)
        else:
            for sk in seq:
                days.extend(self.bundle(plan_id, sk))
                days.extend(unit_days([sk]))
        return days

    def second_pass(self, i: int) -> list[dict]:
        """Day i (from 0) of the second pass: focus days and timed section sets take turns."""
        if i % 2 == 0:
            return [self.focus(3, 8), self.flashcards()]
        sections = list(self.cfg["sections"])
        tasks = [self.section_set(sections[(i // 2) % len(sections)], 15), self.flashcards()]
        if self.essay and (i // 2) % 4 == 3:
            tasks = [self.essay_task(sorted(self.essay)[0]), self.flashcards()]
        return tasks

    def build(self, plan_id: str) -> dict:
        s = SPEC[plan_id]
        queue = self.teaching(plan_id, s["pair"])
        days = []
        review_due: int | None = None
        spare = 0
        for d in range(1, s["days"] + 1):
            weekday = (d - 1) % 7 + 1
            if d in s["mocks"]:
                n = s["mocks"][d]
                tasks, kind, review_due = [self.mock(n)], "mock", n
            elif d in s["end_light"]:
                tasks, kind = [self.flashcards()], "light"
            elif weekday in s["week_rest"]:
                tasks, kind = [], "rest"
            elif review_due is not None:
                n, review_due = review_due, None
                tasks, kind = [self.mock_review(n), self.flashcards()], "review"
            elif queue:
                tasks, kind = queue.pop(0), "learn"
            else:
                tasks, kind = self.second_pass(spare), "focus"
                spare += 1
            days.append({"day": d, "kind": kind, "tasks": tasks})
        assert not queue, f"{self.exam} {plan_id}: {len(queue)} teaching days did not fit"
        for d in days:
            d["tasks"] = [{**t, "key": f"d{d['day']:03d}-{i + 1}"} for i, t in enumerate(d["tasks"])]
            d["minutes"] = sum(t["minutes"] for t in d["tasks"])
        weeks = []
        for w in range(0, len(days), 7):
            chunk = days[w:w + 7]
            skills: list[str] = []
            for d in chunk:
                for t in d["tasks"]:
                    sk = t.get("skill_id")
                    if sk and sk not in skills and d["kind"] == "learn":
                        skills.append(sk)
            weeks.append({"week": w // 7 + 1, "skills": skills, "days": chunk})
        return {
            "plan_id": plan_id, "exam": self.exam, "version": PLAN_VERSION[self.exam], "template_method": METHOD,
            "status": "draft", "title": s["title"], "days": s["days"],
            "target_minutes_per_day": s["minutes"], "summary": s["summary"] + DAY_ONE_NOTE.get(self.exam, ""), "best_for": s["best_for"],
            "mocks": len(s["mocks"]), "weeks": weeks}


def merge_review(new: dict, path: Path) -> dict:
    """Keep the review fields of a committed plan when its content has not changed."""
    if not path.is_file():
        return new
    old = json.loads(path.read_text())
    review = {k: old[k] for k in ("status", "reviewer", "review_date", "review_method") if k in old}
    same = {k: v for k, v in old.items() if k not in review or k == "status"} | {"status": "draft"} == new
    return {**new, **review} if same else new


if __name__ == "__main__":
    check = "--check" in sys.argv
    stale = []
    for exam in EXAMS:
        course = Course(exam)
        course.out.mkdir(exist_ok=True)
        for pid in SPEC:
            path = course.out / f"{pid}.json"
            plan = merge_review(course.build(pid), path)
            text = json.dumps(plan, indent=1, ensure_ascii=False) + "\n"
            if check:
                if not path.is_file() or path.read_text() != text:
                    stale.append(str(path.relative_to(ROOT)))
                continue
            path.write_text(text)
            kinds: dict[str, int] = {}
            for w in plan["weeks"]:
                for d in w["days"]:
                    kinds[d["kind"]] = kinds.get(d["kind"], 0) + 1
            mins = [d["minutes"] for w in plan["weeks"] for d in w["days"] if d["kind"] in ("learn", "focus")]
            print(exam, pid, kinds, "study-day minutes", min(mins), "-", max(mins), "avg", round(sum(mins) / len(mins)))  # noqa: T201
    if stale:
        sys.exit("stale plans, run scripts/plans/build_course_plans.py: " + ", ".join(stale))
