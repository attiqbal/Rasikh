"""B0 contracts: the shapes other 2031 streams code against, and their safe placeholders."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.modules import contracts
from app.modules.contracts import (
    ai_access,
    evidence,
    meetings,
    notify,
    privacy,
    safeguarding,
    testing,
)
from app.modules.contracts._binding import NotBound, Slot
from app.modules.contracts.files import FileError, FileNotFound, FileScope, file_store

ORG = uuid.uuid4()
NOW = datetime(2026, 12, 15, 9, tzinfo=UTC)


def test_practice_is_never_reported_evidence() -> None:
    e = evidence.EvidenceEvent(uuid.uuid4(), "AR.G03.09.02", evidence.EvidenceSource.PRACTICE,
                               0.8, NOW)
    assert not e.reported
    assert not evidence.is_reported_evidence("practice")
    for source in ("teacher", "supervised", "oral", "project"):
        assert evidence.is_reported_evidence(source)


def test_evidence_score_is_a_share() -> None:
    with pytest.raises(ValueError):
        evidence.EvidenceEvent(uuid.uuid4(), "X", evidence.EvidenceSource.TEACHER, 1.5, NOW)


def test_ai_is_refused_until_b9_binds_its_gate() -> None:
    # B9 binds its gate when its module is imported; check the placeholder itself here.
    with ai_access.ACCESS.override(ai_access._NotYetBound()):
        decision = ai_access.ai_allowed(None, uuid.uuid4(), uuid.uuid4(), "task_tutor")  # type: ignore[arg-type]
        assert not decision
        assert decision.reason is ai_access.AiRefusal.NOT_AVAILABLE
        assert "ai_access" in contracts.unbound()
    with testing.fake_ai_access(allow=True) as fake:
        assert ai_access.ai_allowed(None, None, None, ai_access.AiFeature.COPILOT)  # type: ignore[arg-type]
        assert fake.asked[0][2] is ai_access.AiFeature.COPILOT


def test_safeguarding_flags_are_never_silently_dropped() -> None:
    # B6 binds the real queue when app.modules.safeguarding is imported; unbind it here.
    with safeguarding.QUEUE.override(None):  # type: ignore[arg-type]
        with pytest.raises(NotBound):
            safeguarding.raise_flag(None, safeguarding.FlagSource.TEACHER, [uuid.uuid4()],  # type: ignore[arg-type]
                                    safeguarding.FlagReason.DISTRESS, None, organisation_id=ORG)
        assert "safeguarding" in contracts.unbound()
    ref = safeguarding.ExcerptRef("b5.message", uuid.uuid4())
    with testing.fake_safeguarding() as raised:
        first = safeguarding.raise_flag(None, "message", [uuid.uuid4()], "bullying", ref,  # type: ignore[arg-type]
                                        organisation_id=ORG)
        again = safeguarding.raise_flag(None, "message", [uuid.uuid4()], "bullying", ref,  # type: ignore[arg-type]
                                        organisation_id=ORG)
    assert again.duplicate and again.flag_id == first.flag_id and len(raised) == 1


def test_notifications_dedupe_and_placeholder_drops() -> None:
    # B5 binds the real notifier when its module is imported; check the placeholder here.
    with notify.NOTIFIER.override(notify._NotYetBound):
        receipt = notify.notifier(None).send(uuid.uuid4(), "b3.assignment_set", {"n": 1})  # type: ignore[arg-type]
        assert receipt.id is None
    who = uuid.uuid4()
    with testing.fake_notifier() as sent:
        n = notify.notifier(None)  # type: ignore[arg-type]
        n.send(who, "b3.assignment_set", {"n": 1}, dedupe_key="a1")
        assert n.send(who, "b3.assignment_set", {"n": 1}, dedupe_key="a1").duplicate
    assert len(sent) == 1 and sent[0].urgency is notify.Urgency.ROUTINE


def test_manual_meeting_link_only_from_known_providers() -> None:
    p = meetings.provider("manual")
    spec = meetings.SessionSpec("Arabic 3B", NOW, NOW + timedelta(hours=1), ORG,
                                join_url="https://us02web.zoom.us/j/123")
    s = p.create_session(spec)
    assert s.join_url == "https://us02web.zoom.us/j/123"
    assert meetings.Capability.ATTENDANCE not in p.capabilities
    for bad in ("http://zoom.us/j/1", "https://zoom.us.evil.example/j/1", "javascript:alert(1)"):
        with pytest.raises(meetings.MeetingError):
            p.create_session(meetings.SessionSpec("x", NOW, NOW, ORG, join_url=bad))


def test_fake_file_store_keeps_the_contract_rules() -> None:
    with testing.fake_file_store():
        store = file_store(None)  # type: ignore[arg-type]
        f = store.put(organisation_id=ORG, owner_id=None, filename="a.pdf",
                      content_type="application/pdf", data=b"%PDF", scope=FileScope.CLASS,
                      purpose="b2.resource")
        v2 = store.put(organisation_id=ORG, owner_id=None, filename="a.pdf",
                       content_type="application/pdf", data=b"%PDF2", scope=FileScope.CLASS,
                       purpose="b2.resource", replaces=f.id)
        assert v2.version == 2
        with pytest.raises(FileNotFound):
            store.get(f.id, organisation_id=uuid.uuid4())
        with pytest.raises(FileError):
            store.put(organisation_id=ORG, owner_id=None, filename="e", content_type="text/plain",
                      data=b"", scope=FileScope.PRIVATE, purpose="t")


def test_privacy_registration_is_idempotent_and_consistent() -> None:
    privacy.register_personal_data("b0_test_table", "pupil_id")
    privacy.register_personal_data("b0_test_table", "pupil_id")
    with pytest.raises(ValueError):
        privacy.register_personal_data("b0_test_table", "other_id")
    privacy._REGISTRY.pop("b0_test_table")


def test_slot_without_binding_raises_and_override_restores() -> None:
    slot: Slot[int] = Slot("x")
    with pytest.raises(NotBound):
        slot.get()
    with slot.override(1):
        assert slot.get() == 1
    assert not slot.is_bound()


def test_fake_tag_store_replaces_the_set() -> None:
    from app.modules.contracts.standards_tags import (
        StandardTag,
        UnknownStandard,
        tag_object,
        tag_store,
    )

    fw = uuid.uuid4()
    a, b = StandardTag(fw, "AR.G03.09.02"), StandardTag(fw, "AR.G03.09.03")
    oid = uuid.uuid4()
    with testing.fake_tag_store(known={a, b}):
        tag_object(None, "b2.lesson", oid, [b, a, a], organisation_id=ORG)  # type: ignore[arg-type]
        assert tag_store(None).tags_for("b2.lesson", oid) == [a, b]  # type: ignore[arg-type]
        tag_object(None, "b2.lesson", oid, [b])  # type: ignore[arg-type]
        assert tag_store(None).objects_tagged("b2.lesson", a) == []  # type: ignore[arg-type]
        with pytest.raises(UnknownStandard):
            tag_object(None, "b2.lesson", oid, [StandardTag(fw, "NOPE")])  # type: ignore[arg-type]


def test_classification_needs_a_retention_rule() -> None:
    privacy.classify("b0_test_c", privacy.Classification.C3, "erased with the pupil")
    assert privacy.classification_of("b0_test_c").level == "C3"  # type: ignore[union-attr]
    with pytest.raises(ValueError):
        privacy.classify("b0_test_c", privacy.Classification.C1, "erased with the pupil")
    with pytest.raises(ValueError):
        privacy.classify("b0_test_d", privacy.Classification.C1, " ")
    privacy._CLASSES.pop("b0_test_c")


def test_access_log_records_who_saw_which_pupils() -> None:
    viewer, pupil = uuid.uuid4(), uuid.uuid4()
    with testing.fake_access_log() as seen:
        privacy.log_access(None, viewer_id=viewer, pupil_ids=[pupil], what="b3.gradebook")  # type: ignore[arg-type]
        privacy.log_access(None, viewer_id=viewer, pupil_ids=[], what="b3.gradebook")  # type: ignore[arg-type]
    assert seen == [testing.LoggedAccess(viewer, (pupil,), "b3.gradebook", None)]
