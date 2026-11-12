"""The lecture video series and the practice set that goes with each video.

Two committed files are the source of truth, so people can review them like questions:

- `content/sat/plans/video_catalogue.json`: every video (label, skill, kind, title, length).
- `content/sat/exercises/video-exercises.json`: the practice set for each video. A set is a rule
  (skill, number of questions, preferred difficulty band), not a fixed list; questions are drawn
  and marked by the normal practice engine, so approval gating and marking stay server-side.

The video files themselves are not in the repo. They are served from `video_base_url` as
`<label>.mp4` with captions `<label>.vtt`. With `video_dir` set, only labels whose file exists
there count as ready; with no base URL every video shows as "coming".
"""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import Settings
from app.modules.curriculum import exams

ROOT = exams.content_dir("sat")
CATALOGUE = ROOT / "plans/video_catalogue.json"
# Series 2 and 3. The study plans read only CATALOGUE, so this file is kept apart from plans/.
EXTRA = ROOT / "videos/video_catalogue_extra.json"
EXERCISES = ROOT / "exercises/video-exercises.json"
KIND_ORDER = {"intro": 0, "concept": 1, "words": 2, "worked": 3, "hard": 4, "traps": 5}
# Library groups for videos that belong to no one skill, in the order the Learn page shows them.
GROUPS = ("start", "test_day", "basics", "trap", "app", "promo")


@dataclass(frozen=True)
class ExerciseSet:
    exercise_id: str
    video: str
    skill_id: str
    purpose: str
    questions: int
    difficulty_min: int
    difficulty_max: int


@dataclass(frozen=True)
class Video:
    label: str
    skill_id: str | None
    kind: str
    title: str
    seconds: int
    order: int
    exercise: ExerciseSet | None
    group: str = "skill"
    draft: bool = False
    exam: str = exams.DEFAULT_EXAM


@lru_cache
def catalogue() -> tuple[Video, ...]:
    videos = json.loads(CATALOGUE.read_text())["videos"]
    videos = [{**v, "group": "skill" if v["skill_id"] else "start"} for v in videos]
    videos += json.loads(EXTRA.read_text())["videos"]
    # Other exams keep their own catalogue beside their lessons (content/<exam>/videos/). Their
    # files are all drafts until audio is signed off, and the study plans never read them.
    for e in exams.all_exams():
        extra = exams.content_dir(e.id) / "videos/video_catalogue.json"
        if e.id != exams.DEFAULT_EXAM and extra.is_file():
            videos += [{**v, "exam": e.id, "draft": True}
                       for v in json.loads(extra.read_text())["videos"]]
    rows = {r["video"]: r for r in json.loads(EXERCISES.read_text())["exercises"]}
    out = []
    for v in videos:
        row = rows.get(v["label"], {})
        ex = row.get("exercise")
        out.append(Video(
            v["label"], v["skill_id"], v["kind"], v["title"], int(v["seconds"]),
            int(row.get("order", 999)),
            ExerciseSet(ex["id"], v["label"], v["skill_id"], ex["purpose"], int(ex["questions"]),
                        int(ex["difficulty_min"]), int(ex["difficulty_max"])) if ex else None,
            v["group"], bool(v.get("draft", False)), v.get("exam", exams.DEFAULT_EXAM)))
    return tuple(sorted(out, key=lambda x: x.order))


def for_skill(skill_id: str) -> list[Video]:
    return sorted((v for v in catalogue() if v.skill_id == skill_id),
                  key=lambda v: (KIND_ORDER.get(v.kind, 9), v.label))


def orientation(exam: str = exams.DEFAULT_EXAM) -> list[Video]:
    return [v for v in catalogue() if v.group == "start" and v.exam == exam]


def library(exam: str = exams.DEFAULT_EXAM) -> dict[str, list[Video]]:
    """One exam's videos that belong to no skill (strategy, basics, app guides), by group."""
    return {g: [v for v in catalogue() if v.group == g and v.exam == exam]
            for g in GROUPS if g != "start"}


def trap_short(code: str) -> Video | None:
    """The short film for a trap page: code `m-sign` is the video TRAP-M-SIGN_short-01."""
    label = f"TRAP-{code.upper()}_short-01"
    return next((v for v in catalogue() if v.label == label), None)


def exercise(exercise_id: str) -> ExerciseSet | None:
    return next((v.exercise for v in catalogue()
                 if v.exercise and v.exercise.exercise_id == exercise_id), None)


def is_ready(settings: Settings, label: str) -> bool:
    if not settings.video_base_url:
        return False
    if settings.video_dir:
        return (Path(settings.video_dir) / f"{label}.mp4").is_file()
    return True


def public(video: Video, settings: Settings) -> dict[str, Any]:
    ready = is_ready(settings, video.label)
    base = settings.video_base_url.rstrip("/")
    out: dict[str, Any] = {
        "label": video.label, "skill_id": video.skill_id, "kind": video.kind,
        "exam": video.exam, "title": video.title, "seconds": video.seconds,
        "group": video.group, "draft": video.draft,
        "status": "ready" if ready else "coming",
        "src": f"{base}/{video.label}.mp4" if ready else None,
        "captions": f"{base}/{video.label}.vtt" if ready else None,
        "exercise": None}
    if video.exercise:
        ex = video.exercise
        out["exercise"] = {"exercise_id": ex.exercise_id, "purpose": ex.purpose,
                           "questions": ex.questions}
    return out
