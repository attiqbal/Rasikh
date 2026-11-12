"""Lecture videos: catalogue integrity, lesson links, "coming" vs ready, and video practice sets."""

import json
from collections.abc import Iterator
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.main import app
from app.modules.assessment.models import PracticeItem, PracticeSet
from app.modules.curriculum import videos
from app.modules.learn import lessons, skills
from app.modules.question_bank.models import Question, QuestionVersion
from tests.test_practice import bank, consented_student, new_set  # noqa: F401


def test_every_video_is_in_the_exercise_file_and_every_skill_has_videos() -> None:
    known = {s.skill_id for s in skills.catalogue()}
    all_found = videos.catalogue()
    assert len({v.label for v in all_found}) == len(all_found) == 216 + 56  # + 31 GRE, 25 GMAT
    found = tuple(v for v in all_found if v.exam == "sat")
    assert len(found) == 216  # series 1 (102) + series 2 and 3 (102) + 12 series 4 hard
    raw = json.loads(videos.EXERCISES.read_text())["exercises"]
    assert {r["video"] for r in raw} == {v.label for v in found}
    for v in found:
        if v.skill_id is None:
            assert v.group != "skill" and v.exercise is None
        elif v.kind == "words":
            assert v.skill_id in known and v.exercise is None
        else:
            assert v.skill_id in known and v.exercise is not None
            assert v.exercise.skill_id == v.skill_id and 1 <= v.exercise.questions <= 20
            assert 1 <= v.exercise.difficulty_min <= v.exercise.difficulty_max <= 7
    assert len(videos.orientation()) == 5
    lib = videos.library()
    assert {g: len(vs) for g, vs in lib.items()} == {
        "test_day": 9, "basics": 12, "trap": 34, "app": 14, "promo": 3}
    assert all(v.draft for vs in lib.values() for v in vs)  # not signed off yet
    # every trap short belongs to a real trap page
    from app.modules.learn import traps
    codes = {t.code for t in traps.visible(Settings(serve_unreviewed_items=True))}
    assert all(videos.trap_short(c) is not None for c in codes if c.startswith("m-") or c in codes
               and c not in {"rw-routine", "math-routine"})
    for lesson in lessons.load_all():
        kinds = [v.kind for v in videos.for_skill(lesson.skill_id)]
        assert kinds[0] == "concept" and "worked" in kinds and "traps" in kinds


def test_videos_are_coming_until_a_host_is_configured(tmp_path: Path) -> None:
    v = videos.for_skill("MATH-ALG-01")[0]
    coming = videos.public(v, Settings())
    assert coming["status"] == "coming" and coming["src"] is None and coming["captions"] is None
    ready = videos.public(v, Settings(video_base_url="https://cdn.example/v/"))
    assert ready["status"] == "ready"
    assert ready["src"] == f"https://cdn.example/v/{v.label}.mp4"
    assert ready["captions"] == f"https://cdn.example/v/{v.label}.vtt"
    # with a local folder, only files that are really there count as ready
    local = Settings(video_base_url="/videos", video_dir=str(tmp_path))
    assert videos.public(v, local)["status"] == "coming"
    (tmp_path / f"{v.label}.mp4").write_bytes(b"x")
    assert videos.public(v, local)["status"] == "ready"


@pytest.fixture
def private_test() -> Iterator[None]:
    settings = Settings(serve_unreviewed_items=True)
    app.dependency_overrides[get_settings] = lambda: settings
    yield
    app.dependency_overrides.pop(get_settings, None)


@pytest.mark.usefixtures("bank", "private_test")
def test_lessons_and_skill_map_link_videos_and_question_counts(
    client: TestClient, mail: FakeEmailSender
) -> None:
    sid, _csrf = consented_student(client, mail)
    listed = client.get(f"/api/v1/students/{sid}/lessons").json()
    assert len(listed["orientation"]) == 5
    alg = next(x for x in listed["lessons"] if x["skill_id"] == "MATH-ALG-01")
    assert alg["section"] == "math" and alg["videos"] == 4 and alg["videos_ready"] == 0
    assert alg["questions"] == 40  # the test bank holds 40 questions for this skill
    detail = client.get(f"/api/v1/students/{sid}/lessons/{alg['lesson_id']}").json()
    assert [v["kind"] for v in detail["videos"]] == ["concept", "concept", "worked", "traps"]
    assert all(v["status"] == "coming" and v["exercise"] for v in detail["videos"])
    row = next(s for s in client.get(f"/api/v1/students/{sid}/skills").json()["skills"]
               if s["skill_id"] == "MATH-ALG-01")
    assert row["lesson_id"] == alg["lesson_id"] and row["questions"] == 40 and row["videos"] == 4


@pytest.mark.usefixtures("bank")
def test_a_video_practice_set_is_decided_by_the_server(
    client: TestClient, mail: FakeEmailSender, session: Session
) -> None:
    sid, csrf = consented_student(client, mail)
    ex = videos.for_skill("MATH-ALG-01")[0].exercise
    assert ex is not None
    # the client's skill and count are ignored: the exercise file decides
    pset = new_set(client, sid, csrf, exercise_id=ex.exercise_id, skill_id="RW-SEC-01", count=20)
    items = pset["items"]
    assert isinstance(items, list) and len(items) == ex.questions
    row = session.get(PracticeSet, UUID(str(pset["id"])))
    assert row is not None and row.selection["exercise_id"] == ex.exercise_id
    picked = set(session.scalars(
        select(Question.skill_id)
        .join(QuestionVersion, QuestionVersion.question_id == Question.id)
        .join(PracticeItem, PracticeItem.question_version_id == QuestionVersion.id)
        .where(PracticeItem.practice_set_id == row.id)))
    assert picked == {"MATH-ALG-01"}
    # questions inside the difficulty band come first when the band has enough
    diffs = list(session.scalars(
        select(QuestionVersion.difficulty)
        .join(PracticeItem, PracticeItem.question_version_id == QuestionVersion.id)
        .where(PracticeItem.practice_set_id == row.id)))
    in_band = sum(ex.difficulty_min <= d <= ex.difficulty_max for d in diffs)
    bank_diffs = session.scalars(
        select(QuestionVersion.difficulty)
        .join(Question, Question.id == QuestionVersion.question_id)
        .where(Question.skill_id == "MATH-ALG-01"))
    available = sum(ex.difficulty_min <= d <= ex.difficulty_max for d in bank_diffs)
    assert in_band == min(len(diffs), available)
    r = client.post(f"/api/v1/students/{sid}/practice-sets", json={"exercise_id": "EXSET-NOPE"},
                    headers={"Idempotency-Key": "video-set-unknown", **csrf})
    assert r.status_code == 404


@pytest.mark.parametrize(("exam", "total", "starts", "test_day"),
                         [("gre", 31, 1, 3), ("gmat", 25, 1, 2)])
def test_gre_and_gmat_videos_are_listed_per_exam(exam: str, total: int, starts: int,
                                                 test_day: int) -> None:
    mine = [v for v in videos.catalogue() if v.exam == exam]
    assert len(mine) == total and all(v.draft for v in mine)
    skill_ids = {s.skill_id for s in skills.catalogue(exam)}
    assert all(v.skill_id in skill_ids for v in mine if v.skill_id)
    assert len(videos.orientation(exam)) == starts
    assert len(videos.library(exam)["test_day"]) == test_day
    # no mixing: SAT lists hold no GRE/GMAT video and the reverse
    sat_labels = {v.label for v in videos.orientation()} | {
        v.label for vs in videos.library().values() for v in vs}
    other = {v.label for v in videos.orientation(exam)} | {
        v.label for vs in videos.library(exam).values() for v in vs}
    assert not sat_labels & other
    assert all(v.skill_id is None or videos.for_skill(v.skill_id) for v in mine)
    assert videos.public(mine[0], Settings())["exam"] == exam


def test_lessons_endpoint_returns_only_the_chosen_exams_videos(
    client: TestClient, mail: FakeEmailSender
) -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(serve_unreviewed_items=True)
    sid, _csrf = consented_student(client, mail)
    for exam, own in (("gre", "GRE-"), ("gmat", "GM"), ("sat", "")):
        body = client.get(f"/api/v1/students/{sid}/lessons?exam={exam}").json()
        shown = body["orientation"] + [v for vs in body["library"].values() for v in vs]
        assert shown
        if own:
            assert all(v["label"].startswith(own) and v["draft"] for v in shown)
        else:
            assert not any(v["label"].startswith(("GRE-", "GM")) for v in shown)
    lessons_gre = client.get(f"/api/v1/students/{sid}/lessons?exam=gre").json()["lessons"]
    assert any(x["videos"] > 0 for x in lessons_gre)
    one = next(x for x in lessons_gre if x["videos"] > 0)
    detail = client.get(f"/api/v1/students/{sid}/lessons/{one['lesson_id']}").json()
    assert detail["videos"] and all(v["exam"] == "gre" for v in detail["videos"])
