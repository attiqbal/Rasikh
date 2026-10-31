"""Provider adapters behind one interface. The stub is deterministic and needs no network."""

import json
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


def build_provider(name: str) -> AIProvider:
    """Only the offline stub exists for now; a real model adapter is added behind this function."""
    if name == "stub":
        return StubProvider()
    raise ProviderError(f"unknown AI provider: {name}")
