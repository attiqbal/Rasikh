"""Provider adapters behind one interface. The stub is deterministic and needs no network.

`build_provider` returns None when no AI is configured; the gateway then uses the built-in tutor
(`builtin.py`), which answers from the stored, human-written material only.
"""

import json
import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from app.modules.ai_gateway import stub_b9  # B9 stub replies (task hints, lessons, copilot)


@dataclass(frozen=True)
class ProviderRequest:
    system: str
    user: str  # material and student message, already masked
    mode: str
    level: int
    max_output_tokens: int = 700
    # JSON schema the reply must follow; None means the tutor's {"reply", "stated_answer"}.
    schema: dict[str, Any] | None = None
    # Seconds to wait for this call; None uses the provider's default (EXAMUTOR_AI_TIMEOUT_S).
    # Long teacher drafts (copilot plans) need more than a pupil's hint.
    timeout_s: float | None = None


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
        if request.mode == "feedback":
            return _stub_feedback(request, self.model)
        if request.mode.startswith("study_"):
            from app.modules.ai_gateway import notebook  # study space (imports this module)

            out = notebook.stub_reply(request)
            return ProviderResult(out, self.model, len(request.user) // 4, len(out) // 4)
        if request.mode == "prompt_studio":
            from app.modules.ai_gateway import prompt_studio  # imports this module

            out = prompt_studio.stub_reply(request)
            return ProviderResult(out, self.model, len(request.user) // 4, len(out) // 4)
        if request.mode in ("task_hint", "lesson_cite", "copilot"):
            out = stub_b9.reply(request)
            return ProviderResult(out, self.model, len(request.user) // 4, len(out) // 4)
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


def _stub_feedback(request: ProviderRequest, model: str) -> ProviderResult:
    """A deterministic feedback draft for development and tests: quotes the first sentence of the
    pupil's writing and turns the first success criterion into a next step. Same language as
    asked (`LANGUAGE: ar` or `en` in the brief)."""
    user = request.user
    arabic = "LANGUAGE: ar" in user
    work = user.split("<pupil_work>", 1)[-1].split("</pupil_work>", 1)[0].strip()
    first = re.split(r"[.!?\u061f\n]", work, maxsplit=1)[0].strip()[:80] or work[:80]
    crit = user.split("<criteria>", 1)[-1].split("</criteria>", 1)[0].strip().splitlines()
    criterion = crit[0].lstrip("- ").strip() if crit and crit[0].strip() else ""
    if arabic:
        body = {"strengths": [{"comment": "بداية واضحة تشدّ القارئ.", "quote": first}],
                "next_steps": [f"راجع نصّك مرة أخرى في ضوء هذا المعيار: {criterion}".strip()],
                "corrections": [], "question": "ما الجملة التي تريد أن تحسّنها أولًا، ولماذا؟"}
    else:
        body = {"strengths": [{"comment": "A clear opening that draws the reader in.",
                               "quote": first}],
                "next_steps": [f"Read your work again against this criterion: {criterion}"
                               .strip()],
                "corrections": [], "question": "Which sentence would you improve first, and why?"}
    out = json.dumps(body, ensure_ascii=False)
    return ProviderResult(out, model, len(user) // 4, len(out) // 4)


_REPLY_SCHEMA = {
    "type": "object",
    "properties": {"reply": {"type": "string"},
                   "stated_answer": {"type": ["string", "null"]},
                   "risky": {"type": "boolean"}},
    "required": ["reply", "stated_answer", "risky"],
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
        self._timeout_s = timeout_s
        self.model = model

    def complete(self, request: ProviderRequest) -> ProviderResult:
        a = self._anthropic
        try:
            msg = self._client.messages.create(
                model=self.model,
                max_tokens=request.max_output_tokens,
                system=request.system,
                messages=[{"role": "user", "content": request.user}],
                # Off: thinking tokens count towards max_tokens, and with Haiku 5.5's adaptive
                # thinking on, short replies were cut off (real-model test, 22 Dec 2026).
                thinking={"type": "disabled"},
                timeout=request.timeout_s or self._timeout_s,
                output_config={"effort": "low",
                               "format": {"type": "json_schema",
                                          "schema": request.schema or _REPLY_SCHEMA}},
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
