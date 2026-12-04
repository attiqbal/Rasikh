"""Schema tests: migrations, the importer, and the database-level guards for the invariants."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.models import IdempotencyKey
from app.db import Base
from app.modules.admin_audit.models import AuditEvent
from app.modules.assessment.models import (
    ExamAttempt,
    ExamForm,
    FormItem,
    FormModule,
    ModuleAttempt,
    Response,
    ResponseEvent,
)
from app.modules.identity.models import ConsentRecord, StudentProfile, User
from app.modules.question_bank.importer import (
    DEFAULT_DIR,
    ImmutableVersionError,
    import_items,
    load_dir,
)
from app.modules.question_bank.models import Question, QuestionVersion
from app.modules.scoring.models import ItemParameterSet
from tests.conftest import _alembic


def make_user(session: Session, email: str = "g@example.com", role: str = "guardian") -> User:
    user = User(email=email, role=role)
    session.add(user)
    session.flush()
    return user


def make_version(
    session: Session, status: str = "draft", qid: str = "EX-T-0001"
) -> QuestionVersion:
    if session.get(Question, qid) is None:
        session.add(Question(id=qid, section="math", domain="Algebra", skill_id="MATH-ALG-01"))
        session.flush()
    qv = QuestionVersion(
        question_id=qid, version=1, status=status, tier="drill", provenance="test",
        answer_type="multiple_choice", difficulty=3, difficulty_basis="author",
        content={"stem": "1+1?", "correct_answer": "A"}, content_hash="h",
    )
    session.add(qv)
    session.flush()
    return qv


def test_migrations_round_trip_and_match_models(db_url: str, engine: Engine) -> None:
    cfg = _alembic(db_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == [], f"models and migrations differ: {diff}"


def test_importer_loads_every_item_and_is_idempotent(session: Session) -> None:
    items = load_dir(DEFAULT_DIR)
    first = import_items(session, items)
    assert first["new"] == len(items) and first["updated"] == 0
    again = import_items(session, items)
    assert again == {"new": 0, "updated": 0, "unchanged": len(items)}
    n = session.scalar(select(text("count(*)")).select_from(QuestionVersion))
    assert n == len(items)


def test_a_new_version_can_move_a_question_to_another_skill(session: Session) -> None:
    item = load_dir(DEFAULT_DIR)[0]
    import_items(session, [item])
    moved = {**item, "version": item["version"] + 1, "status": "draft",
             "skill_id": "MATH-ALG-02", "domain": "Algebra"}
    import_items(session, [moved])
    q = session.get(Question, item["question_id"])
    assert q is not None and q.skill_id == "MATH-ALG-02"


def test_importer_refuses_to_change_a_frozen_version(session: Session) -> None:
    items = load_dir(DEFAULT_DIR)[:1]
    import_items(session, items)
    qv = session.scalar(select(QuestionVersion))
    assert qv is not None
    qv.status = "published"
    session.flush()
    changed = [{**items[0], "stem": items[0]["stem"] + " (edited)"}]
    with pytest.raises(ImmutableVersionError):
        import_items(session, changed)


def test_published_question_version_is_immutable_in_the_database(session: Session) -> None:
    qv = make_version(session, status="published")
    with pytest.raises(DBAPIError, match="immutable"), session.begin_nested():
        session.execute(
            text("update question_bank_question_versions set content = '{}' where id = :i"),
            {"i": qv.id},
        )
    with pytest.raises(DBAPIError, match="immutable"), session.begin_nested():
        session.execute(
            text("delete from question_bank_question_versions where id = :i"), {"i": qv.id}
        )
    with pytest.raises(DBAPIError, match="cannot move back"), session.begin_nested():
        session.execute(
            text("update question_bank_question_versions set status = 'draft' where id = :i"),
            {"i": qv.id},
        )


def test_draft_version_may_change_and_can_be_published(session: Session) -> None:
    qv = make_version(session)
    session.execute(
        text(
            "update question_bank_question_versions set content = cast(:c as jsonb) where id = :i"
        ),
        {"c": '{"a": 1}', "i": qv.id},
    )
    session.execute(
        text("update question_bank_question_versions set status = 'published' where id = :i"),
        {"i": qv.id},
    )


def test_audit_events_and_consent_history_are_append_only(session: Session) -> None:
    user = make_user(session)
    session.add(AuditEvent(actor_user_id=user.id, action="x", target_type="t", target_id="1"))
    session.add(
        ConsentRecord(guardian_user_id=user.id, kind="terms", document_version="v1",
                      granted=True, method="in_app")
    )
    session.flush()
    for table in ("admin_audit_events", "identity_consent_records"):
        with pytest.raises(DBAPIError, match="append-only"), session.begin_nested():
            session.execute(text(f"delete from {table}"))  # noqa: S608
        with pytest.raises(DBAPIError, match="append-only"), session.begin_nested():
            session.execute(text(f"update {table} set id = id"))  # noqa: S608


def test_email_is_unique_ignoring_case(session: Session) -> None:
    make_user(session, "Same@Example.com")
    with pytest.raises(IntegrityError), session.begin_nested():
        make_user(session, "same@example.com")


def test_student_profile_needs_an_owner_and_valid_age_band(session: Session) -> None:
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(StudentProfile(nickname="x", age_band="13-15"))
        session.flush()
    g = make_user(session)
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(StudentProfile(guardian_user_id=g.id, nickname="x", age_band="9-12"))
        session.flush()


def _attempt(session: Session) -> tuple[ModuleAttempt, QuestionVersion]:
    g = make_user(session)
    sp = StudentProfile(guardian_user_id=g.id, nickname="s", age_band="16-17")
    form = ExamForm(key=f"f-{uuid.uuid4().hex[:6]}", spec_version="cb-test")
    session.add_all([sp, form])
    session.flush()
    fm = FormModule(form_id=form.id, section="math", module_no=1, variant="standard",
                    allowed_seconds=2100)
    qv = make_version(session, qid=f"EX-T-{uuid.uuid4().hex[:6]}")
    ea = ExamAttempt(student_profile_id=sp.id, form_id=form.id, mode="mock")
    session.add_all([fm, ea])
    session.flush()
    session.add(FormItem(form_module_id=fm.id, position=1, question_version_id=qv.id))
    ma = ModuleAttempt(exam_attempt_id=ea.id, form_module_id=fm.id, section="math", module_no=1,
                       deadline_at=datetime.now(UTC) + timedelta(seconds=2100))
    session.add(ma)
    session.flush()
    return ma, qv


def test_module_clock_is_set_by_the_database_and_deadline_must_follow(session: Session) -> None:
    ma, _ = _attempt(session)
    session.refresh(ma)
    assert ma.started_at is not None and ma.deadline_at > ma.started_at
    with pytest.raises(IntegrityError), session.begin_nested():
        session.execute(
            text("update assessment_module_attempts set deadline_at = started_at where id = :i"),
            {"i": ma.id},
        )


def test_one_response_row_per_question_in_a_module(session: Session) -> None:
    ma, qv = _attempt(session)
    session.add(Response(module_attempt_id=ma.id, question_version_id=qv.id, answer="A"))
    session.flush()
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(Response(module_attempt_id=ma.id, question_version_id=qv.id, answer="B"))
        session.flush()


def test_response_events_cannot_be_edited_but_can_be_erased(session: Session) -> None:
    ma, qv = _attempt(session)
    session.add(ResponseEvent(module_attempt_id=ma.id, question_version_id=qv.id, revision=1,
                              answer="A", accepted=True))
    session.flush()
    with pytest.raises(DBAPIError, match="cannot be updated"), session.begin_nested():
        session.execute(text("update assessment_response_events set answer = 'B'"))
    session.execute(text("delete from assessment_response_events"))  # privacy erasure


def test_deleting_a_student_removes_their_exam_data(session: Session) -> None:
    ma, qv = _attempt(session)
    session.add(Response(module_attempt_id=ma.id, question_version_id=qv.id, answer="A"))
    session.flush()
    ea = session.get(ExamAttempt, ma.exam_attempt_id)
    assert ea is not None
    session.execute(
        text("delete from identity_student_profiles where id = :i"), {"i": ea.student_profile_id}
    )
    left = session.scalar(text("select count(*) from assessment_responses"))
    assert left == 0


def test_only_one_active_parameter_set_and_it_needs_an_approver(session: Session) -> None:
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(ItemParameterSet(version="v-noapprover", status="active", source="x"))
        session.flush()
    admin = make_user(session, "a@example.com", "admin")
    now = datetime.now(UTC)
    session.add(ItemParameterSet(version="v1", status="active", source="band_anchor",
                                 approved_by=admin.id, approved_at=now))
    session.flush()
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(ItemParameterSet(version="v2", status="active", source="calibration_run",
                                     approved_by=admin.id, approved_at=now))
        session.flush()


def test_idempotency_key_is_unique_per_user(session: Session) -> None:
    u = make_user(session)
    exp = datetime.now(UTC) + timedelta(days=1)
    row = dict(user_id=u.id, key="k1", method="PUT", path="/p", request_hash="h", expires_at=exp)
    session.add(IdempotencyKey(**row))
    session.flush()
    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(IdempotencyKey(**row))
        session.flush()
