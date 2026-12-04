"""Provider adapters behind one interface. The stub is deterministic and needs no network.

`build_provider` returns None when no AI is configured; the gateway then uses the built-in tutor
(`builtin.py`), which answers from the stored, human-written material only.
"""

import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ProviderRequest:
    system: str
    user: str  # material and student message, already masked
    mode: str
    level: int
    max_output_tokens: int = 700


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

    def __init__(self, api_key: str, model: str, timeout_s: float = 8.0) -> None:
        import anthropic  # imported here so the offline paths never need the package loaded

        self._anthropic = anthropic
        # No retry: a slow provider must not hold a request and its DB connection twice.
        self._client = anthropic.Anthropic(api_key=api_key, timeout=timeout_s, max_retries=0)
        self.model = model

    def complete(self, request: ProviderRequest) -> ProviderResult:
        a = self._anthropic
        try:
            msg = self._client.messages.create(
                model=self.model,
                max_tokens=request.max_output_tokens,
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


def build_provider(name: str, api_key: str = "", model: str = "",
                   timeout_s: float = 8.0) -> AIProvider | None:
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
        return AnthropicProvider(api_key, model or DEFAULT_ANTHROPIC_MODEL, timeout_s)
    raise ProviderError(f"unknown AI provider: {name}")


# A small, cheap model: a tutor turn is a short, grounded reply (S5-09). Override with
# EXAMUTOR_AI_MODEL; the code default never silently picks the most expensive model.
DEFAULT_ANTHROPIC_MODEL = "claude-haiku-5-5"


class CircuitBreaker:
    """After `threshold` provider failures in a row the gateway stops calling the provider for
    `cooldown_s` seconds and answers from the built-in tutor (S5-24). Process-local on purpose:
    each worker protects itself and no shared state is needed."""

    def __init__(self, threshold: int = 5, cooldown_s: float = 60.0,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.threshold, self.cooldown_s, self._clock = threshold, cooldown_s, clock
        self._failures = 0
        self._open_until = 0.0

    def is_open(self) -> bool:
        return self._clock() < self._open_until

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.threshold:
            self._open_until = self._clock() + self.cooldown_s
            self._failures = 0
            log.warning("AI provider circuit opened for %ss", self.cooldown_s)

    def record_success(self) -> None:
        self._failures = 0


SHARED_BREAKER = CircuitBreaker()
