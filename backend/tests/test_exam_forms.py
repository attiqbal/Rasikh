"""GRE mock forms are assembled from the GRE structure and bank, never from SAT questions."""
import random

import pytest
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.assessment import forms
from app.modules.assessment.models import FormItem, FormModule
from app.modules.curriculum import exams
from app.modules.question_bank import importer
from app.modules.question_bank.models import QuestionVersion


def _fill_gre(session: Session) -> None:
    """The real GRE bank (seed batch plus generated and written items), marked approved."""
    importer.import_items(session, importer.load_dir(exams.content_dir("gre") / "items"), "gre")
    session.query(QuestionVersion).filter(
        QuestionVersion.question_id.like("GRE-%"),
        QuestionVersion.status != "retired").update({"status": "approved"})
    session.flush()


@pytest.mark.parametrize("seed", range(6))
def test_the_gre_bank_fills_repeated_mock_forms(session: Session, seed: int) -> None:
    _fill_gre(session)
    for n in range(3):  # several forms from one bank, each with the right part sizes
        form = forms.assemble_form(session, Settings(), f"gre-cap-{seed}-{n}",
                                   random.Random(seed * 10 + n), exam="gre")  # noqa: S311
        mods = session.query(FormModule).filter(FormModule.form_id == form.id).all()
        counts = [session.query(FormItem).filter(FormItem.form_module_id == m.id).count()
                  for m in mods]
        assert sorted(counts) == sorted([12, 15, 15, 12, 15, 15])


def test_gre_form_has_the_real_part_sizes_and_only_gre_questions(session: Session) -> None:
    _fill_gre(session)
    form = forms.assemble_form(session, Settings(), "gre-test-1", random.Random(1), exam="gre")  # noqa: S311
    assert form.exam_code == "gre" and form.fully_reviewed
    mods = session.query(FormModule).filter(FormModule.form_id == form.id).all()
    sizes = {}
    for m in mods:
        sizes[(m.section, m.module_no, m.variant)] = (
            session.query(FormItem).filter(FormItem.form_module_id == m.id).count(),
            m.allowed_seconds)
    assert sizes[("verbal_reasoning", 1, "standard")] == (12, 18 * 60)
    assert sizes[("verbal_reasoning", 2, "easier")] == (15, 23 * 60)
    assert sizes[("quantitative_reasoning", 1, "standard")] == (12, 21 * 60)
    assert sizes[("quantitative_reasoning", 2, "harder")] == (15, 26 * 60)
    assert not any(s[0] == "analytical_writing" for s in sizes)
    ids = {r.question_id for r in session.query(QuestionVersion)
           .join(FormItem, FormItem.question_version_id == QuestionVersion.id)
           .filter(FormItem.form_module_id.in_([m.id for m in mods]))}
    assert ids and all(i.startswith("GRE-") for i in ids)
    assert not any(i.is_pretest for i in session.query(FormItem)
                   .filter(FormItem.form_module_id.in_([m.id for m in mods])))


def test_other_question_level_exams_are_not_assembled(
        session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    """Only GMAT has a question-level runner; another such exam must not get a staged form."""
    monkeypatch.setattr(forms, "is_question_adaptive", lambda exam: exam == "gre")
    with pytest.raises(forms.UnsupportedFormat):
        forms.assemble_form(session, Settings(), "gre-q-1", random.Random(1), exam="gre")  # noqa: S311

