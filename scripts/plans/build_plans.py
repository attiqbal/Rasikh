"""Build the three study-plan templates in content/sat/plans/ from the skill list and the video
catalogue. The output is committed so it can be reviewed like any other content; run this again
after changing the rules below and commit the diff.

    python scripts/plans/build_plans.py

Rules (plan-template-v1):
- Every plan covers all 30 skills, mixing Reading and Writing with Math so no week is one-sided.
- A skill is taught in this order: concept video(s) -> reading -> practice -> worked video ->
  practice -> traps video -> spot-the-trap -> mixed review. Short plans skip some steps.
- Full mocks sit on fixed days, and each one is followed by a mistake-review task.
- Study days the teaching does not fill become "focus" days. The server picks the student's
  weakest skills for them at read time, using the mastery model (never an AI).
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content/sat/plans"
SKILLS = json.loads((ROOT / "content/sat/blueprint/skills.json").read_text())["skills"]
VIDEOS = json.loads((OUT / "video_catalogue.json").read_text())["videos"]
VID = {v["label"]: v for v in VIDEOS}

MATH = ["MATH-ALG-01", "MATH-ALG-02", "MATH-ALG-03", "MATH-ALG-04", "MATH-ALG-05",
        "MATH-ADV-01", "MATH-ADV-02", "MATH-ADV-03", "MATH-PSD-01", "MATH-PSD-02",
        "MATH-PSD-03", "MATH-PSD-04", "MATH-PSD-05", "MATH-PSD-06", "MATH-PSD-07",
        "MATH-GEO-01", "MATH-GEO-02", "MATH-GEO-03", "MATH-GEO-04"]
RW = ["RW-SEC-01", "RW-SEC-02", "RW-EOI-01", "RW-IAI-01", "RW-CAS-01", "RW-IAI-02",
      "RW-IAI-03", "RW-IAI-04", "RW-CAS-02", "RW-CAS-03", "RW-EOI-02"]
NAME = {s["skill_id"]: s["name"] for s in SKILLS}
MOCK_MIN = 145  # 134 minutes of testing plus the 10-minute break


def order() -> list[str]:
    """Interleave the sections in proportion (19 Math, 11 R&W) so each week has both."""
    out, m, r = [], 0, 0
    while m < len(MATH) or r < len(RW):
        if r < len(RW) and (m >= len(MATH) or r / len(RW) <= m / len(MATH)):
            out.append(RW[r]); r += 1
        else:
            out.append(MATH[m]); m += 1
    return out


def video(label: str) -> dict:
    v = VID[label]
    return {"type": "video", "ref": label, "title": v["title"], "minutes": -(-v["seconds"] // 60)}


def videos_of(skill: str, kind: str) -> list[dict]:
    return [video(v["label"]) for v in VIDEOS if v["skill_id"] == skill and v["kind"] == kind]


def practice(skill: str, n: int, timed: bool = False) -> dict:
    per = 1.6 if skill.startswith("MATH") else 1.2
    return {"type": "practice", "skill_id": skill, "questions": n, "timed": timed,
            "title": f"{'Timed' if timed else 'Practice'}: {NAME[skill]} ({n} questions)",
            "minutes": round(n * per)}


def reading(skill: str) -> dict:
    return {"type": "reading", "skill_id": skill, "title": f"Read: {NAME[skill]} notes", "minutes": 10}


def spot(skill: str) -> dict:
    return {"type": "spot_trap", "skill_id": skill, "title": f"Spot the trap: {NAME[skill]}", "minutes": 6}


def flashcards() -> dict:
    return {"type": "flashcards", "title": "Flashcards due today", "minutes": 8}


def mock(n: int) -> dict:
    return {"type": "mock", "number": n, "title": f"Full mock exam {n} (timed, with break)",
            "minutes": MOCK_MIN}


def mock_review(n: int) -> dict:
    return {"type": "mock_review", "number": n,
            "title": f"Review mock {n}: sort every miss into its bin and redo it cold", "minutes": 40}


def focus(k: int, n: int) -> dict:
    return {"type": "focus", "choose": "weakest_skills", "count": k, "questions": n,
            "title": f"Focus: your {k} weakest skills ({n} questions each)",
            "minutes": round(k * n * 1.4)}


ORIENT = {i: video(f"ORIENT_intro-0{i}") for i in range(1, 6)}


def bundle(plan: str, skill: str) -> list[list[dict]]:
    """The study days one skill takes in a plan, as a list of days (each a list of tasks)."""
    c, w, t = videos_of(skill, "concept"), videos_of(skill, "worked"), videos_of(skill, "traps")
    if plan == "crash-30":   # half a day per skill: watch, then drill
        return [[*c, *w, *t, practice(skill, 12)]]
    if plan == "prep-90":    # two days per skill: learn it, then sharpen it
        return [[*c, reading(skill), practice(skill, 15)],
                [*w, *t, spot(skill), practice(skill, 15, timed=True), flashcards()]]
    # complete-180: three days per skill: learn, apply, sharpen
    return [[*c, reading(skill), practice(skill, 10)],
            [*w, practice(skill, 15), flashcards()],
            [*t, spot(skill), practice(skill, 12, timed=True), flashcards()]]


SPEC = {
    "crash-30": dict(
        title="30-day crash course", days=30, week_rest=(), minutes=75,
        summary="One month, every day, about 75 minutes a day. Two skills a day with the "
                "concept, worked and trap videos, four full mocks, and the last days spent on your weakest skills.",
        best_for="Your test is 4 to 6 weeks away and you want a structured sprint.",
        mocks={1: 1, 10: 2, 19: 3, 27: 4}, pair=True,
        start=[[ORIENT[1], ORIENT[2], ORIENT[5]]],
        end_light=[30]),
    "prep-90": dict(
        title="3-month prep course", days=91, week_rest=(7,), minutes=45,
        summary="Thirteen weeks, six days a week, about 45 minutes a day. Every skill gets a learn day "
                "and a sharpen day with all three videos, readings and timed practice. Five full mocks.",
        best_for="Your test is about 3 months away: the standard full preparation.",
        mocks={2: 1, 30: 2, 51: 3, 72: 4, 86: 5}, pair=False,
        start=[[ORIENT[1], ORIENT[2], ORIENT[5]]],
        end_light=[91]),
    "complete-180": dict(
        title="6-month complete course", days=182, week_rest=(6, 7), minutes=35,
        summary="Twenty-six weeks, five days a week, about 35 minutes a day. A full lecture course: "
                "every skill over three days (learn, apply, sharpen), readings, spaced flashcards, "
                "then a second mastery pass on your weakest skills. Seven full mocks.",
        best_for="Your test is 5 to 7 months away, or you want to build the foundations properly.",
        mocks={2: 1, 36: 2, 64: 3, 92: 4, 120: 5, 148: 6, 172: 7}, pair=False,
        start=[[ORIENT[1], ORIENT[2], ORIENT[5]]],
        end_light=[182]),
}


def build(plan_id: str) -> dict:
    s = SPEC[plan_id]
    teach: list[list[dict]] = []
    seq = order()
    if s["pair"]:
        for i in range(0, len(seq), 2):
            teach.append([t for sk in seq[i:i + 2] for day in bundle(plan_id, sk) for t in day])
    else:
        for sk in seq:
            teach.extend(bundle(plan_id, sk))
    queue = list(s["start"]) + teach
    # ORIENT_intro-03 (pacing) right before mock 2, intro-04 (learning from mistakes) with review 1
    days = []
    review_due: int | None = None
    for d in range(1, s["days"] + 1):
        weekday = (d - 1) % 7 + 1
        if d in s["mocks"]:
            n = s["mocks"][d]
            # mock 1 is the diagnostic: orientation videos first when it falls on day 1
            tasks = ([*queue.pop(0)] if d == 1 else []) + [mock(n)]
            kind, review_due = "mock", n
        elif d in s["end_light"]:
            tasks, kind = [ORIENT[3], flashcards()], "light"
        elif weekday in s["week_rest"]:
            tasks, kind = [], "rest"
        elif review_due is not None:
            n, review_due = review_due, None
            tasks = [mock_review(n)] + ([ORIENT[4]] if n == 1 else []) + [flashcards()]
            kind = "review"
        elif queue:
            tasks, kind = queue.pop(0), "learn"
        else:
            tasks, kind = [focus(3, 8), flashcards()], "focus"
        if kind == "learn" and d % 7 == 6 and plan_id == "crash-30":
            tasks = tasks + [flashcards()]
        days.append({"day": d, "kind": kind, "tasks": tasks})
    # pacing video goes on the day before mock 2
    pre = min(k for k, v in s["mocks"].items() if v == 2) - 1
    days[pre - 1]["tasks"].insert(0, ORIENT[3])
    assert not queue, f"{plan_id}: {len(queue)} teaching days did not fit"
    for d in days:
        d["tasks"] = [{**t, "key": f"d{d['day']:03d}-{i + 1}"} for i, t in enumerate(d["tasks"])]
        d["minutes"] = sum(t["minutes"] for t in d["tasks"])
    weeks = []
    for w in range(0, len(days), 7):
        chunk = days[w:w + 7]
        skills = []
        for d in chunk:
            for t in d["tasks"]:
                sk = t.get("skill_id") or VID.get(t.get("ref", ""), {}).get("skill_id")
                if sk and sk not in skills and d["kind"] == "learn":
                    skills.append(sk)
        weeks.append({"week": w // 7 + 1, "skills": skills, "days": chunk})
    return {
        "plan_id": plan_id, "version": 1, "template_method": "plan-template-v1",
        "status": "draft", "title": s["title"], "days": s["days"],
        "target_minutes_per_day": s["minutes"], "summary": s["summary"], "best_for": s["best_for"],
        "mocks": len(s["mocks"]), "video_catalogue": "series-v1", "weeks": weeks}


if __name__ == "__main__":
    for pid in SPEC:
        plan = build(pid)
        (OUT / f"{pid}.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n")
        n = sum(1 for w in plan["weeks"] for d in w["days"] for _ in d["tasks"])
        kinds: dict[str, int] = {}
        for w in plan["weeks"]:
            for d in w["days"]:
                kinds[d["kind"]] = kinds.get(d["kind"], 0) + 1
        mins = [d["minutes"] for w in plan["weeks"] for d in w["days"] if d["kind"] == "learn"]
        print(pid, "tasks", n, kinds, "learn-day minutes", min(mins), "-", max(mins),
              "avg", round(sum(mins) / len(mins)))
