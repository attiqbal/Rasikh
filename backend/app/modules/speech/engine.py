"""Speech to text for oral checks: a draft transcript that a teacher always confirms (item 33).

One adapter, chosen by the server's configuration (`EXAMUTOR_SPEECH_ENGINE`), never by a school:
- `off` (default): nothing is transcribed; teachers type what the pupil said.
- `whisper`: open-source Whisper (faster-whisper) running on Rasikh's own server. Audio never
  leaves the server. The model weights are fetched once (or placed on disk) by the operator.
- `stub`: tests only.
A hosted engine can be added later as another adapter with `on_premises = False`; callers then
also need the authority's permission to send children's data outside Qatar.

What this module never does: keep audio (it lives in memory and, for Whisper, in a private
temporary file deleted as soon as the call ends), identify a speaker, build a voiceprint, judge
emotion or tone, or decide anything. The transcript is a draft for the teacher, who hears the
pupil in person, edits it and confirms it; it never sets an outcome or a score (invariant 1).
"""

from __future__ import annotations

import importlib
import os
import tempfile
import threading
from dataclasses import dataclass
from typing import Any, Protocol

MAX_AUDIO_BYTES = 6_000_000  # about 3 minutes of browser audio (Opus) with room to spare
MAX_AUDIO_SECONDS = 180
LANGUAGES = ("ar", "en")


class SpeechUnavailable(RuntimeError):
    """No engine is configured on this server, or it could not start."""


class AudioRefused(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str
    seconds: float
    engine: str  # versioned engine and model, stored with the confirmed transcript (inv. 3)


class Transcriber(Protocol):
    engine: str
    on_premises: bool

    def transcribe(self, audio: bytes, language: str) -> Transcript: ...


_MAGIC = (b"\x1a\x45\xdf\xa3", b"OggS", b"fLaC", b"ID3")  # WebM/Matroska, Ogg, FLAC, MP3


def check_audio(audio: bytes) -> None:
    """Refuse anything that is empty, too large or not a known audio container."""
    if not audio:
        raise AudioRefused("audio_empty")
    if len(audio) > MAX_AUDIO_BYTES:
        raise AudioRefused("audio_too_large")
    head = audio[:12]
    wav = head[:4] == b"RIFF" and head[8:12] == b"WAVE"
    mp4 = head[4:8] == b"ftyp"
    if not (wav or mp4 or head.startswith(_MAGIC) or head[:2] in (b"\xff\xfb", b"\xff\xf3")):
        raise AudioRefused("not_audio")


class Off:
    engine = "off"
    on_premises = True

    def transcribe(self, audio: bytes, language: str) -> Transcript:
        raise SpeechUnavailable("no speech engine is set up on this server")


class Stub:
    """Tests: whatever follows b'STUB' in the audio is 'heard' as the pupil's words."""

    engine = "stub-v1"
    on_premises = True

    def __init__(self) -> None:
        self.calls = 0

    def transcribe(self, audio: bytes, language: str) -> Transcript:
        self.calls += 1
        at = audio.find(b"STUB")
        text = audio[at + 4:].decode("utf-8", "replace") if at >= 0 else ""
        return Transcript(text.strip(), language, 12.0, self.engine)


class Whisper:
    """faster-whisper on this server's CPU (int8) or GPU. Loaded on first use, then shared."""

    on_premises = True
    _lock = threading.Lock()
    _models: dict[tuple[str, str], Any] = {}

    def __init__(self, model: str, device: str = "auto", threads: int = 2) -> None:
        self.model_name = model
        self.device = device
        self.threads = threads
        try:
            fw = importlib.import_module("faster_whisper")
        except ImportError as exc:  # the optional `speech` extra is not installed
            raise SpeechUnavailable("faster-whisper is not installed on this server") from exc
        self._fw = fw
        self.engine = f"faster-whisper-{fw.__version__}/{os.path.basename(model)}"[:64]

    def _model(self) -> Any:
        key = (self.model_name, self.device)
        with self._lock:
            if key not in self._models:
                compute = "int8" if self.device in ("cpu", "auto") else "float16"
                try:
                    self._models[key] = self._fw.WhisperModel(
                        self.model_name, device=self.device, compute_type=compute,
                        cpu_threads=self.threads)
                except Exception as exc:  # weights missing, no network, bad path
                    raise SpeechUnavailable("the speech model could not be loaded") from exc
            return self._models[key]

    def transcribe(self, audio: bytes, language: str) -> Transcript:
        model = self._model()
        with tempfile.TemporaryDirectory(prefix="rasikh-speech-") as tmp:
            path = os.path.join(tmp, "a")
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(audio)
            try:
                segments, info = model.transcribe(
                    path, language=language, task="transcribe", beam_size=5, vad_filter=True,
                    condition_on_previous_text=False)
            except Exception as exc:  # undecodable audio
                raise AudioRefused("audio_unreadable") from exc
            if info.duration > MAX_AUDIO_SECONDS:
                raise AudioRefused("audio_too_long")
            text = " ".join(s.text.strip() for s in segments).strip()
        return Transcript(text, language, round(float(info.duration), 1), self.engine)


_cached: Transcriber | None = None


def configured() -> Transcriber:
    """The server's engine from its configuration. Never raises: a broken setup is `Off`."""
    global _cached
    if _cached is None:
        from app.config import get_settings

        s = get_settings()
        name = s.speech_engine.strip().lower()
        try:
            _cached = (Whisper(s.speech_model, s.speech_device, s.speech_threads)
                       if name == "whisper" else Stub() if name == "stub" else Off())
        except SpeechUnavailable:
            _cached = Off()
    return _cached
