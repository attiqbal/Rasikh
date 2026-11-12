"""Two mock forms per exam build from approved GRE and GMAT items alone (AI review, 2026-11-11)."""

import random

import pytest
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.assessment import forms
from app.modules.assessment.models import FormItem, FormModule
from app.modules.curriculum import exams
from app.modules.question_bank import importer
from app.modules.question_bank.models import QuestionVersion


@pytest.mark.parametrize("exam", ["gre", "gmat"])
def test_two_disjoint_mock_forms_come_from_approved_items_only(session: Session, exam: str) -> None:
    importer.import_items(session, importer.load_dir(exams.content_dir(exam) / "items"), exam)
    session.flush()
    taken: set[str] = set()
    for n in (1, 2):
        form = forms.assemble_form(session, Settings(), f"{exam}-approved-{n}", random.Random(n),  # noqa: S311
                                   exclude_questions=set(taken), exam=exam)
        assert form.fully_reviewed is True
        rows = (session.query(QuestionVersion.question_id, QuestionVersion.status)
                .join(FormItem, FormItem.question_version_id == QuestionVersion.id)
                .join(FormModule, FormModule.id == FormItem.form_module_id)
                .filter(FormModule.form_id == form.id).all())
        assert rows and {s for _q, s in rows} == {"approved"}
        ids = {q for q, _s in rows}
        assert not ids & taken
        taken |= ids
