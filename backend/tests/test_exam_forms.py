"""GRE mock forms are assembled from the GRE structure and bank, never from SAT questions."""
import copy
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
    """Enough approved GRE-shaped questions for a form, cloned from the seed items."""
    seed = importer.load_dir(exams.content_dir("gre") / "items")
    items = []
    for n in range(8):
        for it in seed:
            c = copy.deepcopy(it)
            c["question_id"] = f"{it['question_id']}-c{n}"
            tag = "".join(chr(97 + (len(items) // 26 ** k) % 26) for k in range(3))
            c["stem"] = f"{it['stem']} Form note {tag}."  # unique wording: clones are skipped
            c["difficulty_initial"] = 1 + (n * 3 + len(items)) % 7
            items.append(c)
    importer.import_items(session, items, "gre")
    session.query(QuestionVersion).filter(
        QuestionVersion.question_id.like("GRE-%")).update({"status": "approved"})
    session.flush()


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


def test_gmat_forms_wait_for_question_level_routing(session: Session) -> None:
    with pytest.raises(forms.UnsupportedFormat):
        forms.assemble_form(session, Settings(), "gmat-test-1", random.Random(1), exam="gmat")  # noqa: S311

