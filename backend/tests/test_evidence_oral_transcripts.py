# ruff: noqa: F811  (fixtures are imported)
"""B7 oral-check transcripts (item 33): the class teacher confirms what a pupil said, typed or
from a speech-to-text draft made on Rasikh's own server. Drafts need B9's `oral_transcribe` gate
for every pupil, audio is never stored, an unconfirmed draft leaves nothing behind, and a
transcript never changes an outcome or a score."""
from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.contracts.ai_access import AiDecision, AiFeature, AiRefusal
from app.modules.contracts.testing import LoggedAccess, fake_access_log, fake_ai_access
from app.modules.evidence_pack.models import CheckResult, OralTranscript
from app.modules.evidence_pack.oral import OralTranscripts, SpeechRefused
from app.modules.evidence_pack.outcomes import Kind, Outcome
from app.modules.evidence_pack.service import Forbidden, NotFound, Refused
from app.modules.speech import engine as speech
from app.modules.tenancy.scopes import Level
from tests.test_evidence_pack_service import T0, World, _check, world  # noqa: F401

SAID = "الكاتب يقصد أن الصبر مفتاح الفرج"


@pytest.fixture(autouse=True)
def seen() -> Iterator[list[LoggedAccess]]:
    with fake_access_log() as log:
        yield log


def _oral(w: World) -> tuple[uuid.UUID, uuid.UUID]:
    out = _check(w, {w.pupils[0]: Outcome.DEVELOPING, w.pupils[1]: Outcome.SECURE},
                 kind=Kind.ORAL)
    return uuid.UUID(str(out["check_id"])), w.pupils[0]


class Hosted(speech.Stub):
    engine = "hosted-v1"
    on_premises = False


def test_a_teacher_types_a_transcript_with_no_engine_and_saving_twice_changes_nothing(
        world: World, session: Session, seen: list[LoggedAccess]) -> None:
    w = world
    check, pupil = _oral(w)
    oral = OralTranscripts(w.svc, speech.Off())
    status = oral.status(w.teacher, check)
    assert status["engine"] == "off"
    assert {p["draft_reason"] for p in status["pupils"]} == {"no_engine"}
    first = oral.confirm(w.teacher, check, pupil, text=f" {SAID} ", language="ar",
                         engine="typed", edited=False, now=T0)
    again = oral.confirm(w.teacher, check, pupil, text=SAID, language="ar", engine="typed",
                         edited=False, now=T0)
    assert first == again and first["text"] == SAID and first["method_version"]
    assert session.scalar(select(func.count()).select_from(OralTranscript)) == 1
    with pytest.raises(SpeechRefused, match="no_engine"):
        oral.draft(w.teacher, check, pupil, audio=b"OggSSTUBhello", language="ar")
    assert any(a.what == "b7.oral_transcripts" for a in seen)


def test_only_the_class_teacher_and_only_pupils_on_a_live_oral_check(world: World) -> None:
    w = world
    check, pupil = _oral(w)
    oral = OralTranscripts(w.svc, speech.Stub())
    with pytest.raises(Forbidden):
        oral.status(w.other_teacher, check)
    with pytest.raises(NotFound):
        oral.confirm(w.teacher, check, w.pupils[5], text="x", language="en", engine="typed",
                     edited=False, now=T0)
    written = _check(w, {pupil: Outcome.SECURE})
    with pytest.raises(NotFound):
        oral.status(w.teacher, uuid.UUID(str(written["check_id"])))
    w.svc.void_check(w.teacher, check, "wrong class", T0)
    with pytest.raises(NotFound):
        oral.status(w.teacher, check)


def test_a_draft_needs_b9s_gate_for_each_pupil_and_stores_nothing(
        world: World, session: Session, seen: list[LoggedAccess]) -> None:
    w = world
    check, pupil = _oral(w)
    stub = speech.Stub()
    oral = OralTranscripts(w.svc, stub)
    no = AiDecision(False, AiRefusal.NO_PARENT_CONSENT)
    with fake_ai_access(rules={AiFeature.ORAL_TRANSCRIBE: no}) as gate:
        with pytest.raises(SpeechRefused, match="no_parent_consent"):
            oral.draft(w.teacher, check, pupil, audio=b"OggSSTUB" + SAID.encode(), language="ar")
        assert gate.asked[-1][1:] == (pupil, AiFeature.ORAL_TRANSCRIBE)
        assert oral.status(w.teacher, check)["pupils"][0]["draft_reason"] == "no_parent_consent"
    assert stub.calls == 0
    with fake_ai_access():
        out = oral.draft(w.teacher, check, pupil, audio=b"OggSSTUB" + SAID.encode(), language="ar")
    assert out["draft"] == SAID and out["engine"] == "stub-v1" and stub.calls == 1
    assert session.scalar(select(func.count()).select_from(OralTranscript)) == 0
    assert [a.pupil_ids for a in seen if a.what == "b7.oral_draft"] == [(pupil,)]
    kept = oral.confirm(w.teacher, check, pupil, text=SAID + ".", language="ar",
                        engine="stub-v1", edited=True, now=T0)
    assert kept["engine"] == "stub-v1" and kept["edited"] is True
    with pytest.raises(Refused, match="unknown engine"):
        oral.confirm(w.teacher, check, pupil, text=SAID, language="ar", engine="some-cloud",
                     edited=False, now=T0)


@pytest.mark.parametrize(("audio", "code"), [
    (b"", "audio_empty"), (b"hello world, not sound", "not_audio"),
    (b"\x1a\x45\xdf\xa3" + b"0" * speech.MAX_AUDIO_BYTES, "audio_too_large"),
])
def test_audio_is_checked_before_any_engine_hears_it(audio: bytes, code: str) -> None:
    with pytest.raises(speech.AudioRefused, match=code):
        speech.check_audio(audio)


def test_too_long_or_unreadable_audio_is_refused_with_a_code(world: World) -> None:
    w = world
    check, pupil = _oral(w)

    class Long(speech.Stub):
        def transcribe(self, audio: bytes, language: str) -> speech.Transcript:
            raise speech.AudioRefused("audio_too_long")

    with fake_ai_access():
        with pytest.raises(SpeechRefused, match="audio_too_long"):
            OralTranscripts(w.svc, Long()).draft(w.teacher, check, pupil,
                                                 audio=b"OggS" + b"0" * 40, language="en")
        with pytest.raises(SpeechRefused, match="not_audio"):
            OralTranscripts(w.svc, speech.Stub()).draft(w.teacher, check, pupil,
                                                        audio=b"plain text", language="en")


def test_an_engine_outside_rasikhs_servers_needs_the_transfer_permission(world: World) -> None:
    w = world
    check, pupil = _oral(w)
    oral = OralTranscripts(w.svc, Hosted())
    with fake_ai_access():
        with pytest.raises(SpeechRefused, match="no_transfer_permission"):
            oral.draft(w.teacher, check, pupil, audio=b"OggSSTUBhi", language="en")
        chain = w.svc.directory.scope_chain(w.klass)
        w.schools.store.write("feedback.ai_transfer_permitted", Level.NATION,
                              chain.nation, True, locked=False, actor_id=w.admin)
        assert oral.draft(w.teacher, check, pupil, audio=b"OggSSTUBhi", language="en")["draft"]


def test_a_transcript_never_changes_outcomes_and_is_erased_with_the_pupil(
        world: World, session: Session) -> None:
    w = world
    check, pupil = _oral(w)
    before = sorted((r.pupil_id, r.outcome, r.score) for r in session.scalars(
        select(CheckResult).where(CheckResult.check_id == check)))
    oral = OralTranscripts(w.svc, speech.Off())
    oral.confirm(w.teacher, check, pupil, text="I think it means patience pays off.",
                 language="en", engine="typed", edited=False, now=T0)
    after = sorted((r.pupil_id, r.outcome, r.score) for r in session.scalars(
        select(CheckResult).where(CheckResult.check_id == check)))
    assert before == after
    entries = w.svc.profile_entries(w.org, w.klass, pupil, "arabic", "pupil")
    assert "patience" not in repr(entries)
    oral.remove(w.teacher, check, pupil)
    assert oral.status(w.teacher, check)["pupils"][0]["transcript"] is None


def test_the_server_engine_falls_back_to_off_when_whisper_is_not_installed(
        monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import get_settings

    monkeypatch.setattr(speech, "_cached", None)
    monkeypatch.setattr(get_settings(), "speech_engine", "whisper")
    monkeypatch.setattr(speech.importlib, "import_module",
                        lambda name: (_ for _ in ()).throw(ImportError(name)))
    assert speech.configured().engine == "off"
    monkeypatch.setattr(speech, "_cached", None)
