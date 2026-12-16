"""Standards model (WS2): idempotent import, several standards per published item, coverage by
grade, prerequisites, and the admin read-only view."""

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.email import FakeEmailSender
from app.modules.identity.models import User
from app.modules.policy import loader
from app.modules.policy.registry import REGISTRY, SettingClass
from app.modules.question_bank.models import Question, QuestionVersion
from app.modules.standards import models as m
from app.modules.standards.importer import (
    StandardsImportError,
    import_data,
    import_file,
)
from app.modules.standards.provenance import Provenance
from app.modules.standards.service import LinkError, SqlStandardsService
from tests.test_accounts import sign_in, signup

FIXTURE = Path(__file__).parent / "fixtures/standards-placeholder.json"
OFFICIAL = Path(__file__).resolve().parents[2] / "content/standards/qa-arabic-moehe-2018.json"


def _data() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text())  # type: ignore[no-any-return]


def _qv(session: Session, status: str = "published", qid: str | None = None) -> uuid.UUID:
    qid = qid or f"RA-T-{uuid.uuid4().hex[:8]}"
    session.add(Question(id=qid, exam_code="sat", section="ar_reading", domain="reading",
                         skill_id="AR.G11L.08.03"))
    session.flush()
    qv = QuestionVersion(question_id=qid, version=1, status=status, tier="practice",
                         provenance="test", answer_type="multiple_choice", difficulty=3,
                         difficulty_basis="author", content={"stem": "س"}, content_hash="x")
    session.add(qv)
    session.flush()
    return qv.id


def test_import_is_idempotent_and_keeps_ids_on_change(session: Session) -> None:
    first = import_file(session, FIXTURE)
    assert first.changed and first.standards == 3
    ids = dict(session.execute(select(m.Standard.code, m.Standard.id)).all())
    again = import_file(session, FIXTURE)
    assert not again.changed
    assert session.scalar(select(func.count()).select_from(m.Standard)) == 3
    # A changed file updates in place: same ids, new text, removed standards go.
    data = _data()
    data["standards"][0]["text_ar"] = "نص معدل"
    data["standards"] = data["standards"][:2]
    data["prerequisites"] = []
    import_data(session, data, "changed")
    rows = dict(session.execute(select(m.Standard.code, m.Standard.id)).all())
    assert set(rows) == {"T.G04.01.01", "T.G04.02.01"}
    assert rows["T.G04.01.01"] == ids["T.G04.01.01"]
    fw = session.scalar(select(m.Framework).where(m.Framework.code == "test-arabic-placeholder"))
    assert fw is not None and fw.provenance == "placeholder" and fw.text_status == "placeholder"


def test_import_refuses_bad_files(session: Session) -> None:
    for broken in (
        {k: v for k, v in _data().items() if k != "provenance"},
        {**_data(), "provenance": "official"},  # official without a source
        {**_data(), "prerequisites": [{"standard": "T.G05.01.01", "prerequisite": "NOPE",
                                       "method": "x"}]},
    ):
        with pytest.raises(StandardsImportError):
            import_data(session, broken, "h")


def test_the_official_arabic_file_imports_and_reimports_unchanged(session: Session) -> None:
    raw = OFFICIAL.read_bytes()
    r = import_file(session, OFFICIAL)
    assert r.changed and r.standards > 1000
    assert not import_data(session, json.loads(raw), hashlib.sha256(raw).hexdigest()).changed
    svc = SqlStandardsService(session)
    fw = svc.framework("qa-arabic-moehe-2018")
    assert fw is not None and fw.provenance is Provenance.OFFICIAL
    assert fw.text_status == "machine_extracted"
    g3 = svc.standards_for(fw.id, 3)
    assert len(g3) > 50 and {s.domain for s in g3} == {
        "word_sentence", "listening_speaking", "reading", "writing"}
    assert svc.standards_for(fw.id, 12, "scientific")
    s = svc.standard(fw.id, "AR.G04.01.01")
    assert s is not None and [p.code for p in svc.prerequisites(s.id)]
    assert svc.outcomes(s.id) and svc.competencies(s.id)


def test_a_published_item_can_carry_several_standards(session: Session) -> None:
    import_file(session, FIXTURE)
    svc = SqlStandardsService(session)
    fw = svc.framework("test-arabic-placeholder")
    assert fw is not None
    a, b = svc.standards_for(fw.id, 4)
    qv = _qv(session)
    svc.link_item(qv, [a.id, b.id], primary=b.id)
    svc.link_item(qv, [a.id, b.id], primary=b.id)  # idempotent
    assert [s.code for s in svc.standards_for_item(qv)] == [b.code, a.code]  # primary first
    assert session.scalar(select(func.count()).select_from(m.ItemStandard)) == 2
    svc.link_item(qv, [a.id])
    assert [s.code for s in svc.standards_for_item(qv)] == [a.code]
    with pytest.raises(LinkError):
        svc.link_item(qv, [])
    with pytest.raises(LinkError):
        svc.link_item(qv, [uuid.uuid4()])
    # The published version itself is untouched (invariant 4): links live beside it.
    assert session.get(QuestionVersion, qv).status == "published"  # type: ignore[union-attr]
    svc.set_textbook_ref(qv, "لغتي الجميلة", "الوحدة 2", 34)
    assert svc.textbook_ref(qv) == ("لغتي الجميلة", "الوحدة 2", 34)


def test_coverage_by_grade_counts_only_published_items(session: Session) -> None:
    import_file(session, FIXTURE)
    svc = SqlStandardsService(session)
    fw = svc.framework("test-arabic-placeholder")
    assert fw is not None
    a, b = svc.standards_for(fw.id, 4)
    svc.link_item(_qv(session), [a.id])
    svc.link_item(_qv(session, status="draft"), [b.id])
    cov = {(c.grade, c.stream): (c.standards, c.with_items) for c in svc.coverage_by_grade(fw.id)}
    assert cov == {(4, None): (2, 1), (5, None): (1, 0)}


def test_prerequisite_links_cannot_point_at_themselves(session: Session) -> None:
    import_file(session, FIXTURE)
    sid = session.scalar(select(m.Standard.id).limit(1))
    session.add(m.Prerequisite(standard_id=sid, prerequisite_id=sid, provenance="official",
                               method="x"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_ws2_settings_are_registered_with_the_right_classes() -> None:
    loader.load()
    fw = REGISTRY.get("standards.arabic_framework")
    assert fw.setting_class is SettingClass.MEASUREMENT and fw.default == "qa-arabic-moehe-2018"
    assert REGISTRY.get("standards.show_textbook_refs").setting_class is SettingClass.DISPLAY


def test_admin_view_is_read_only_and_for_staff(client: TestClient, mail: FakeEmailSender,
                                               session: Session) -> None:
    import_file(session, FIXTURE)
    signup(client, mail, "pupil@example.com")
    sign_in(client, "pupil@example.com")
    assert client.get("/api/v1/admin/standards").status_code == 403
    client.cookies.clear()
    signup(client, mail, "staff@example.com")
    session.execute(update(User).where(User.email == "staff@example.com").values(role="admin"))
    sign_in(client, "staff@example.com")
    r = client.get("/api/v1/admin/standards")
    assert r.status_code == 200
    fw = r.json()["frameworks"][0]
    assert fw["code"] == "test-arabic-placeholder" and fw["label"]  # placeholder is labelled
    r = client.get("/api/v1/admin/standards/test-arabic-placeholder/standards?grade=4")
    assert [s["code"] for s in r.json()["standards"]] == ["T.G04.01.01", "T.G04.02.01"]
    r = client.get("/api/v1/admin/standards/test-arabic-placeholder/standards/T.G05.01.01")
    assert r.json()["prerequisites"] == ["T.G04.01.01"]
    assert client.get("/api/v1/admin/standards/test-arabic-placeholder/coverage").status_code == 200
    assert client.get("/api/v1/admin/standards/nope/coverage").status_code == 404
    assert client.post("/api/v1/admin/standards").status_code in (403, 405)
