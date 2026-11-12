"""Questions are stored and served per exam; GRE and GMAT drafts import and mark correctly."""
import json

import pytest
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.curriculum import exams
from app.modules.question_bank import importer, service
from app.modules.question_bank.models import Question, QuestionVersion
from app.modules.scoring import marking


def _load(exam: str) -> list[dict]:
    return importer.load_dir(exams.content_dir(exam) / "items")


@pytest.mark.parametrize("exam", ["gre", "gmat"])
def test_other_exam_items_import_with_their_exam_code(session: Session, exam: str) -> None:
    items = _load(exam)
    assert importer.import_items(session, items, exam)["new"] == len(items)
    assert importer.import_items(session, items, exam)["unchanged"] == len(items)
    rows = session.query(Question).filter(Question.exam_code == exam).count()
    assert rows == len(items)


def test_selection_never_mixes_exams(session: Session) -> None:
    importer.import_items(session, _load("gre"), "gre")
    session.query(QuestionVersion).filter(
        QuestionVersion.question_id.like("GRE-%"),
        QuestionVersion.status != "retired").update({"status": "approved"})
    session.flush()
    gre_skills = {s["skill_id"] for s in json.loads(
        (exams.content_dir("gre") / "blueprint/skills.json").read_text())["skills"]}
    assert service.count_by_skill(session, Settings()) .keys().isdisjoint(gre_skills)
    got = service._eligible(session, Settings(), service.Selection(exam="gre"))
    live = sum(i["status"] != "retired" for i in _load("gre"))
    assert len(got) == live and {g[3] for g in got} <= gre_skills


@pytest.mark.parametrize("exam", ["gre", "gmat"])
def test_every_seed_key_marks_itself_correct_and_a_wrong_entry_wrong(exam: str) -> None:
    for it in _load(exam):
        t, key = it["answer_type"], it["correct_answer"]
        entry = key
        opts = len(it.get("options") or []) or 5
        parts = len(it.get("blanks") or it.get("statements") or it.get("columns") or []) or 1
        if it.get("blanks"):  # text completion and graphics interpretation: options per blank
            opts = max(len(b["options"]) for b in it["blanks"])
        assert marking.entry_problem(t, entry, opts, parts) is None, it["question_id"]
        assert marking.mark_typed(t, entry, key, it.get("accepted_answers")), it["question_id"]
        assert not marking.mark_typed(t, "Z", key, it.get("accepted_answers")), it["question_id"]


def test_blank_options_are_shown_but_the_key_is_not() -> None:
    it = next(i for i in _load("gre") if i["answer_type"] == "text_completion")
    qv = QuestionVersion(question_id=it["question_id"], version=1, answer_type=it["answer_type"],
                         content=importer.content_of(it))
    view = service.public_view(qv)
    assert [b["options"] for b in view["blanks"]] == [b["options"] for b in it["blanks"]]
    assert "correct_answer" not in view and all("correct" not in b for b in view["blanks"])
    assert service.answer_shape(qv)[1] == len(it["blanks"])


def test_sat_items_still_import_as_sat(session: Session) -> None:
    importer.import_items(session, _load("sat")[:3], "sat")
    assert {q.exam_code for q in session.query(Question)} == {"sat"}
