"""The API image must carry every exam's content, not only SAT's (a past gap)."""

from pathlib import Path

from app.modules.curriculum import exams

DEPLOY = Path(__file__).resolve().parents[2] / "deploy"


def test_api_image_copies_all_content() -> None:
    dockerfile = (DEPLOY / "api.Dockerfile").read_text()
    ignore = (DEPLOY / "api.Dockerfile.dockerignore").read_text().splitlines()
    assert "COPY content/ " in dockerfile
    assert "!content/" in ignore
    # no per-exam allow-list that a new exam could be missing from
    assert not any(line.startswith("!content/") and line != "!content/" for line in ignore)
    for exam in exams.all_exams():
        assert exams.content_dir(exam.id).is_dir(), exam.id
