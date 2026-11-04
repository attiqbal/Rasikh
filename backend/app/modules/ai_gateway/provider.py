"""Provider adapters behind one interface. The stub is deterministic and needs no network.

`build_provider` returns None when no AI is configured; the gateway then uses the built-in tutor
(`builtin.py`), which answers from the stored, human-written material only.
"""

import json
import logging
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProviderRequest:
    system: str
    user: str  # material and student message, already masked
    mode: str
    level: int
    max_output_tokens: int = 400


@dataclass(frozen=True)
class ProviderResult:
    text: str  # expected to be JSON: {"reply": ..., "stated_answer": ...}
    model: str
    tokens_in: int
    tokens_out: int


class ProviderError(RuntimeError):
    pass


class AIProvider(Protocol):
    def complete(self, request: ProviderRequest) -> ProviderResult: ...


class StubProvider:
    """Repeats the stored explanation or a fixed nudge. For development and tests."""

    model = "stub-1"

    def complete(self, request: ProviderRequest) -> ProviderResult:
        if request.mode == "hint":
            reply = {1: "What is the question really asking you to find?",
                     2: "Name the method that fits this kind of question, then set it up.",
                     3: "Write the first step of the method and see what is left to find."
                     }[request.level]
            body = {"reply": reply, "stated_answer": None}
        elif request.mode == "lesson":
            idx = request.user.find("CURRENT:")
            current = request.user[idx + 8:].split("</material>", 1)[0].strip() if idx >= 0 else ""
            body = {"reply": ("From this part of the lesson: " + current[:240]).strip(),
                    "stated_answer": None}
        else:
            marker = "EXPLANATION:"
            idx = request.user.find(marker)
            text = request.user[idx + len(marker):].split("\n", 1)[0].strip() if idx >= 0 else ""
            key = ""
            kidx = request.user.find("KEY:")
            if kidx >= 0:
                key = request.user[kidx + 4:].split("\n", 1)[0].strip()
            body = {"reply": text or "See the written explanation.", "stated_answer": key or None}
        out = json.dumps(body)
        return ProviderResult(out, self.model, len(request.user) // 4, len(out) // 4)


_REPLY_SCHEMA = {
    "type": "object",
    "properties": {"reply": {"type": "string"},
                   "stated_answer": {"type": ["string", "null"]}},
    "required": ["reply", "stated_answer"],
    "additionalProperties": False,
}


class AnthropicProvider:
    """Claude through the official SDK. The key comes only from the environment
    (EXAMUTOR_AI_API_KEY); it is never logged or sent anywhere but the API."""

    def __init__(self, api_key: str, model: str, timeout_s: float = 20.0) -> None:
        import anthropic  # imported here so the offline paths never need the package loaded

        self._anthropic = anthropic
        self._client = anthropic.Anthropic(api_key=api_key, timeout=timeout_s, max_retries=1)
        self.model = model

    def complete(self, request: ProviderRequest) -> ProviderResult:
        a = self._anthropic
        try:
            msg = self._client.messages.create(
                model=self.model,
                max_tokens=max(request.max_output_tokens, 1024),
                system=request.system,
                messages=[{"role": "user", "content": request.user}],
                output_config={"effort": "low",
                               "format": {"type": "json_schema", "schema": _REPLY_SCHEMA}},
            )
        except (a.APIStatusError, a.APIConnectionError) as exc:
            # The gateway falls back to stored text; only the error type is recorded.
            raise ProviderError(type(exc).__name__) from exc
        if msg.stop_reason != "end_turn":  # refusal, max_tokens...: show the written text instead
            raise ProviderError(f"stop_reason={msg.stop_reason}")
        text = "".join(b.text for b in msg.content if b.type == "text")
        return ProviderResult(text, self.model, msg.usage.input_tokens, msg.usage.output_tokens)


log = logging.getLogger(__name__)
NO_AI = ("", "builtin", "none", "off")


def build_provider(name: str, api_key: str = "", model: str = "") -> AIProvider | None:
    """The configured AI, or None for the built-in tutor (no AI). A real provider without a key
    also gives None, so a half-finished setup still works instead of erroring."""
    if name in NO_AI:
        return None
    if name == "stub":
        return StubProvider()
    if name == "anthropic":
        if not api_key:
            log.warning("EXAMUTOR_AI_PROVIDER=anthropic but EXAMUTOR_AI_API_KEY is empty: "
                        "using the built-in tutor")
            return None
        return AnthropicProvider(api_key, model or DEFAULT_ANTHROPIC_MODEL)
    raise ProviderError(f"unknown AI provider: {name}")


DEFAULT_ANTHROPIC_MODEL = "claude-opus-5-5"
