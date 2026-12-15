"""Arabic-English drafts of teachers' and parents' words (translate-v1). Teacher-facing AI only
(contracts.ai_access, feature COPILOT): the teacher reads and approves every translation that a
family will see; a translation a reader asks for is labelled as automatic on screen.

This file turns one short text into a draft in the other language. It keeps no records and
decides nothing. What goes to the model is the text alone, with emails, phone and ID numbers
and links masked, and any name the caller knows (the child's, the teacher's) replaced by a
placeholder that is put back afterwards. Never sent: ids, school, class, marks.
Text that may disclose harm is never sent (the welfare queue has it instead).
"""

import json
import re
from collections.abc import Sequence

from app.modules.ai_gateway.provider import AIProvider, ProviderError, ProviderRequest
from app.modules.comms import screen

PROMPT_VERSION = "translate-v1"
MAX_CHARS = 2000
MAX_OUTPUT_TOKENS = 900
LANGS = {"ar": "Modern Standard Arabic, warm and clear, as a Qatari school writes to families",
         "en": "plain, warm British English"}
SCHEMA = {"type": "object", "properties": {"text": {"type": "string"}},
          "required": ["text"], "additionalProperties": False}

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_URL = re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE)
_NUMBER = re.compile(r"(?<![\d٠-٩])(?:\+?[\d٠-٩][\s().-]?){7,15}(?![\d٠-٩])")
_ARABIC = re.compile(r"[؀-ۿ]")


class TranslateRefused(ValueError):
    pass


def language_of(text: str) -> str:
    letters = [c for c in text if c.isalpha()]
    arabic = sum(1 for c in letters if _ARABIC.match(c))
    return "ar" if letters and arabic * 2 >= len(letters) else "en"


def mask(text: str, names: Sequence[str]) -> tuple[str, dict[str, str]]:
    out = _EMAIL.sub("[email]", text)
    out = _URL.sub("[link]", out)
    out = _NUMBER.sub("[number]", out)
    keep: dict[str, str] = {}
    for i, name in enumerate(n for n in names if n and n.strip()):
        token = f"[NAME{i + 1}]"
        if name in out:
            out = out.replace(name, token)
            keep[token] = name
    return out, keep


def draft(provider: AIProvider, text: str, source: str, target: str,
          names: Sequence[str] = ()) -> str:
    if source == target or {source, target} != {"ar", "en"}:
        raise TranslateRefused("translate between Arabic and English")
    body = (text or "").strip()
    if not body or len(body) > MAX_CHARS:
        raise TranslateRefused("nothing to translate, or too long")
    if screen.concern(body):
        raise TranslateRefused("this text goes to the welfare lead, not to an AI")
    masked, keep = mask(body, names)
    system = (
        "You translate a short message between a school and a family. Translate it into "
        f"{LANGS[target]}. Keep the meaning, tone and any placeholders such as [NAME1], "
        "[email], [link] or [number] exactly as they are. Do not add, explain or summarise. "
        'Reply as JSON: {"text": "..."}.')
    try:
        res = provider.complete(ProviderRequest(system=system, user=masked, mode="translate",
                                                level=1, max_output_tokens=MAX_OUTPUT_TOKENS,
                                                schema=SCHEMA))
        out = str(json.loads(res.text)["text"]).strip()
    except (ProviderError, ValueError, KeyError, TypeError) as e:
        raise TranslateRefused("the translation could not be drafted; write it yourself") from e
    if not out or language_of(out) != target:
        raise TranslateRefused("the draft came back in the wrong language; write it yourself")
    for token, name in keep.items():
        out = out.replace(token, name)
    return out[:MAX_CHARS]
