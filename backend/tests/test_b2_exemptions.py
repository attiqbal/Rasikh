# ruff: noqa: F811  (fixtures are imported)
"""B2 compulsory-subject exemptions (MOE-3).

Done when: only school leaders and admins record or withdraw an exemption for their own pupils;
no reason is stored (PDPPL Article 16); one active exemption per pupil, subject and year; class
staff see who is exempt from what, nobody else does; the table is classified C3 and registered
for PDPPL export and erase.
"""

import inspect
from datetime import UTC, date, datetime

import pytest
from sqlalchemy.orm import Session

import tests.test_learner_profile_service as base
from app.modules.contracts import privacy
from app.modules.exemptions.models import TABLE, SubjectExemption
from app.modules.exemptions.service import (
    ExemptionsService,
    Forbidden,
    NotFound,
    Refused,
    school_year_of,
)
from tests.b2_support import B2, b2  # noqa: F401
from tests.test_learner_profile_service import world  # noqa: F401

NOW = datetime(2026, 9, 7, 7, 0, tzinfo=UTC)
YEAR = "2026-2027"


def test_leaders_record_and_withdraw_exemptions(b2: B2) -> None:
    ex, w = b2.exemptions, b2.w
    me = w.pupils[0]
    e = ex.record(w.admin, me, subject="qatar_history", academic_year=YEAR,
                  client_key="e-1", ministry_reference="PSD/2026/77",
                  decided_on=date(2026, 8, 30),
                  document=("قرار.pdf", "application/pdf", b"%PDF decision"))
    assert ex.record(w.admin, me, subject="qatar_history", academic_year=YEAR,
                     client_key="e-1").id == e.id  # idempotent
    stored = b2.files.files[e.document_file_id]  # type: ignore[index]
    assert stored.pupil_id == me and stored.purpose == "b2.exemption_decision"
    assert ex.is_exempt(me, "qatar_history", YEAR)
    with pytest.raises(Refused):  # one active exemption per subject and year
        ex.record(b2.leader, me, subject="qatar_history", academic_year=YEAR, client_key="e-2")
    with pytest.raises(Forbidden):  # teachers do not record exemptions
        ex.record(w.teacher, me, subject="arabic", academic_year=YEAR, client_key="e-3")
    with pytest.raises(NotFound):  # another school's admin cannot even find the pupil
        ex.record(w.outsider, me, subject="arabic", academic_year=YEAR, client_key="e-4")
    with pytest.raises(Refused):
        ex.record(w.admin, me, subject="maths", academic_year=YEAR, client_key="e-5")
    with pytest.raises(Refused):
        ex.record(w.admin, me, subject="arabic", academic_year="2026-2028", client_key="e-6")
    assert ex.class_view(w.teacher, base.CLASS, YEAR) == [
        {"pupil_id": str(me), "subject": "qatar_history"}]
    assert b2.access_log[-1].pupil_ids == (me,) and b2.access_log[-1].viewer_id == w.teacher
    with pytest.raises(Forbidden):
        ex.class_view(b2.colleague, base.CLASS, YEAR)
    assert [r.id for r in ex.for_school(b2.leader, base.SCHOOL, YEAR)] == [e.id]
    with pytest.raises(Forbidden):
        ex.for_school(w.teacher, base.SCHOOL, YEAR)
    assert ex.decision_url(w.admin, e.id).startswith("https://")
    ex.withdraw(w.admin, e.id, NOW)
    assert e.status == "withdrawn" and not ex.is_exempt(me, "qatar_history", YEAR)
    ex.record(w.admin, me, subject="qatar_history", academic_year=YEAR, client_key="e-7")


def test_no_reason_is_ever_stored() -> None:
    cols = set(SubjectExemption.__table__.columns.keys())
    assert not cols & {"reason", "religion", "basis", "nationality", "notes"}
    params = set(inspect.signature(ExemptionsService.record).parameters)
    assert not params & {"reason", "religion", "basis", "note"}


def test_the_table_is_classified_and_registered_for_pdppl(session: Session) -> None:
    import app.models  # noqa: F401
    c = privacy.classification_of(TABLE)
    assert c is not None and c.level is privacy.Classification.C3
    entry = privacy.entry_for(TABLE)
    assert entry is not None and entry.pupil_column == "pupil_id"
    for t in ("library_folders", "library_resources", "library_resource_versions",
              "lessons_lessons", "lessons_versions", "lessons_version_resources",
              "lessons_class_plans"):
        assert privacy.classification_of(t) is not None, t


def test_school_year() -> None:
    assert school_year_of(date(2026, 9, 7)) == "2026-2027"
    assert school_year_of(date(2027, 6, 1)) == "2026-2027"
    assert school_year_of(date(2027, 8, 1)) == "2027-2028"
