"""B0: every table is classified, every pupil table is in PDPPL export and erase, and erasing a
pupil removes their rows (including ones whose foreign keys used to block the delete) and files.
"""

import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.db import Base
from app.modules.contracts.files import FileScope
from app.modules.contracts.privacy import classification_of, entry_for, log_access
from app.modules.files.backends import LocalDisk
from app.modules.files.models import StoredObject
from app.modules.files.service import DbFileStore
from app.modules.identity.models import User
from app.modules.privacy import access, breaches, engine, permits
from app.modules.privacy.models import PrivacyJob
from app.modules.readiness.models import Interest
from app.modules.schools import models as schools
from app.modules.schools import retention

PUPIL_COLUMNS = ("pupil_id",)


def test_every_table_has_a_classification_and_retention_rule() -> None:
    missing = sorted(t for t in Base.metadata.tables if classification_of(t) is None)
    assert missing == [], f"classify() these tables next to their models: {missing}"


def _pupil_columns() -> list[tuple[str, str, str]]:
    """(table, column, ondelete) for columns that hold a pupil (schools_pupils.id or a pupil's
    user id under a pupil_* name)."""
    out = []
    for t in Base.metadata.tables.values():
        if t.name == "schools_pupils":
            continue
        for c in t.columns:
            fks = [fk for fk in c.foreign_keys if fk.column.table.name == "schools_pupils"]
            if fks or c.name in PUPIL_COLUMNS:
                out.append((t.name, c.name, (fks[0].ondelete or "").upper() if fks else ""))
    return out


def test_every_pupil_table_is_in_export_and_erase() -> None:
    missing = [f"{t}.{c}" for t, c, ondelete in _pupil_columns()
               if ondelete != "CASCADE" and entry_for(t) is None]
    assert missing == [], f"register_personal_data() these: {missing}"


@pytest.fixture
def blobs(tmp_path: Path) -> LocalDisk:
    return LocalDisk(str(tmp_path), "", "test-key")


def _school(session: Session) -> tuple[schools.Organisation, schools.SchoolClass]:
    nation = schools.Authority(level=1, kind="nation", name="Test nation")
    session.add(nation)
    session.flush()
    org = schools.Organisation(name="School", nation_id=nation.id, curriculum_type="national",
                               controller_name="School LLC")
    session.add(org)
    session.flush()
    klass = schools.SchoolClass(organisation_id=org.id, name="3B", grade=3,
                                academic_year="2026-2027")
    session.add(klass)
    session.flush()
    return org, klass


def _pupil(session: Session, org: schools.Organisation) -> schools.Pupil:
    name = uuid.uuid4().hex[:10]
    user = User(email=f"{name}@pupils.rasikh.invalid", role="student", account_type="learner",
                status="active")
    session.add(user)
    session.flush()
    pupil = schools.Pupil(organisation_id=org.id, user_id=user.id, username=name,
                          display_name="Noor K.", grade=3, generated=False,
                          consent_status="withdrawn", left_at=datetime.now(UTC))
    session.add(pupil)
    session.flush()
    return pupil


def test_erasing_a_pupil_removes_blocking_rows_files_and_access_log(
        session: Session, blobs: LocalDisk) -> None:
    org, _ = _school(session)
    pupil = _pupil(session, org)
    other = _pupil(session, org)
    session.add(Interest(organisation_id=org.id, pupil_id=pupil.id, pathway_id="engineering",
                         chosen_at=datetime.now(UTC)))
    store = DbFileStore(session, blobs)
    f = store.put(organisation_id=org.id, owner_id=None, filename="../../رسم.png",
                  content_type="image/png", data=b"\x89PNG", scope=FileScope.PRIVATE,
                  purpose="b5.portfolio", pupil_id=pupil.id)
    kept = store.put(organisation_id=org.id, owner_id=None, filename="b.png",
                     content_type="image/png", data=b"\x89PNG", scope=FileScope.PRIVATE,
                     purpose="b5.portfolio", pupil_id=other.id)
    assert f.filename == "رسم.png"
    log_access(session, viewer_id=uuid.uuid4(), pupil_ids=[pupil.id, other.id],
               what="b3.gradebook", organisation_id=org.id)
    session.add(schools.PupilConsent(pupil_id=pupil.id, organisation_id=org.id,
                                     action="withdrawn", method="parent_in_app",
                                     actor_id=uuid.uuid4()))
    session.flush()

    exported = engine.export_pupil(session, pupil.id)
    assert len(exported["readiness_interests"]) == 1
    assert exported["files_objects"][0]["purpose"] == "b5.portfolio"
    assert "schools_pupils" in exported and "secret" not in str(exported["schools_pupils"])

    pid, fid, kid, oid = pupil.id, f.id, kept.id, org.id
    import app.modules.files.service as files_service
    files_service.backend.cache_clear()
    original = files_service.backend
    files_service.backend = lambda: blobs  # type: ignore[assignment]
    try:
        out = retention.purge_pupils(session, datetime.now(UTC) + timedelta(days=1))
    finally:
        files_service.backend = original  # type: ignore[assignment]
    assert out["consent_withdrawn"] == 2
    session.expire_all()
    assert session.get(schools.Pupil, pid) is None
    assert session.scalars(select(Interest).where(Interest.pupil_id == pid)).all() == []
    assert session.get(StoredObject, fid) is None and session.get(StoredObject, kid) is None
    assert not (Path(blobs.root) / f"{oid}/{fid}").exists()
    assert access.for_pupil(session, pid) == []
    # The consent evidence is kept; the job is logged with counts only.
    assert session.scalars(select(schools.PupilConsent).where(
        schools.PupilConsent.pupil_id == pid)).all()
    job = session.scalar(select(PrivacyJob).where(PrivacyJob.subject_id == pid))
    assert job is not None and job.kind == "erase" and job.counts["readiness_interests"] == 1


def test_access_log_folds_repeat_views_within_an_hour(session: Session) -> None:
    org, _ = _school(session)
    pupil = _pupil(session, org)
    viewer = uuid.uuid4()
    for _ in range(3):
        log_access(session, viewer_id=viewer, pupil_ids=[pupil.id], what="b3.gradebook")
    rows = access.for_pupil(session, pupil.id)
    assert len(rows) == 1 and rows[0].count == 3


def test_permit_covers_platform_authority_or_school_until_revoked_or_expired(
        session: Session) -> None:
    org, _ = _school(session)
    actor = uuid.uuid4()
    assert permits.covering(session, org.id, org.nation_id, None) is None
    p = permits.record(session, actor_id=actor, reference="NCSA-2027-001", holder="School LLC",
                       categories="children's data", granted_on=date(2026, 1, 1),
                       expires_on=date(2027, 1, 1), organisation_id=org.id)
    assert permits.covering(session, org.id, org.nation_id, None, on=date(2026, 6, 1)) == p
    assert permits.covering(session, org.id, org.nation_id, None, on=date(2027, 2, 1)) is None
    permits.revoke(session, p.id, actor_id=actor, reason="withdrawn by NCSA")
    assert permits.covering(session, org.id, org.nation_id, None, on=date(2026, 6, 1)) is None
    with pytest.raises(permits.PermitError):
        permits.record(session, actor_id=actor, reference="X-1", holder="h", categories="c",
                       granted_on=date(2026, 1, 1), authority_id=org.nation_id,
                       organisation_id=org.id)


def test_breach_clock_flags_missing_notices_before_72_hours(session: Session) -> None:
    actor = uuid.uuid4()
    found = datetime(2026, 12, 1, 9, tzinfo=UTC)
    b = breaches.open_breach(session, actor_id=actor, discovered_at=found,
                             summary="Export link sent to the wrong school admin",
                             data_categories="pupil names, marks", organisations=[],
                             severity="medium")
    assert breaches.overdue(session, found + timedelta(hours=10)) == []
    late = breaches.overdue(session, found + timedelta(hours=50))
    assert late[0]["missing"] == ["assessment", "controllers_told"]
    assert not late[0]["past_deadline"]
    breaches.assess(session, b.id, actor_id=actor, serious_harm_likely=True,
                    assessment="Names and marks of 30 children reached an unauthorised person.")
    breaches.mark(session, b.id, actor_id=actor, step="controllers_told")
    late = breaches.overdue(session, found + timedelta(hours=73))
    assert late[0]["missing"] == ["ncsa_notified", "people_notified"]
    assert late[0]["past_deadline"]
