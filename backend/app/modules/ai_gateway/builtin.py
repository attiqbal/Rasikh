"""The built-in tutor: answers from the human-written material only, with no AI and no network.

It is what students get when no AI provider is configured, when the AI add-on or the guardian's
AI-tutor consent is missing, or when an AI reply fails a check. Every sentence it returns is
copied from reviewed text (the explanation, the solution steps, the choice rationales, the hint
ladder, the lesson notes), so it can never invent a wrong answer. It decides nothing about scores
(invariant 1); it only picks which stored text to show.
"""

import re

BUILTIN_VERSION = "builtin-v1"
MODEL_LABEL = "builtin"

_NAMED = re.compile(r"\b(?:choice|option)\s*\(?([a-d])\)?(?![a-z])|\(([a-d])\)", re.IGNORECASE)
# A bare capital letter. "A" is also an English word, so it counts only before punctuation, the
# end, or a word that judges it ("why is A wrong", "A or C?"); "A number..." is not a choice.
_BARE = re.compile(r"(?<![\w'])(?:([BCD])|\b(?:is|not|about|picked|chose|pick) (A)\b|"
                   r"(A)(?=\s*(?:[?.,!)]|$|(?:or|and|wrong|right|correct|incorrect)\b)))"
                   r"(?![\w'])")
_STOP = frozenset("""a an and are as at be but by can do does did for from get got had has have how
i if in is it its just me my not of on or so that the their them then there this to too was what
when where which who why will with would you your about don't dont understand explain confused
confusing mean means part please help again""".split())
_WORD = re.compile(r"[a-z0-9^/.]+")


def _letter_in(message: str) -> str | None:
    """A choice letter the student points at ("why not B?", "what about choice c", "(a)")."""
    for pattern in (_NAMED, _BARE):
        m = pattern.search(message)
        if m:
            return next(g for g in m.groups() if g).upper()
    return None


def _option_text(options: list[str], letter: str) -> str:
    for opt in options:
        if opt.strip().upper().startswith(f"{letter})") or opt.strip().upper().startswith(
                f"{letter}."):
            return opt.strip()
    return letter


def _wants_steps(message: str) -> bool:
    low = message.lower()
    return any(w in low for w in ("step", "how do", "how to", "start", "method", "work it out",
                                  "show", "solve"))


def explain_reply(*, options: list[str], correct_answer: str, explanation: str,
                  student_answer: str | None, rationales: dict[str, str],
                  steps: tuple[str, ...], hints: tuple[str, ...], message: str) -> str:
    """After the student has answered: pick the stored text that fits what they asked."""
    key = correct_answer.strip()
    is_mc = bool(options)
    picked = (student_answer or "").strip().upper() if is_mc else (student_answer or "").strip()
    asked = _letter_in(message) if (message and is_mc) else None
    parts: list[str] = []

    if asked:
        if asked == key.upper():
            parts.append(f"{_option_text(options, asked)} is the correct answer.")
            parts.append(explanation)
        else:
            why = rationales.get(asked)
            parts.append(f"{_option_text(options, asked)} is not correct"
                         + (f": it is what you get if you {why}." if why else "."))
            parts.append(f"The correct answer is {_option_text(options, key)}. {explanation}")
        return _join(parts)

    if message and _wants_steps(message) and (steps or hints):
        if steps:
            parts.append("Here is the method, one step at a time:")
            parts += [f"{i}. {s}" for i, s in enumerate(steps, 1)]
        else:
            parts.append("Here is how to approach it:")
            parts += [f"{i}. {h}" for i, h in enumerate(hints, 1)]
            parts.append(explanation)
        return _join(parts)

    right = bool(picked) and (picked == key.upper() if is_mc else False)
    if is_mc and picked and not right:
        why = rationales.get(picked)
        parts.append(f"You chose {_option_text(options, picked)}."
                     + (f" That choice is what you get if you {why}." if why else ""))
        parts.append(f"The correct answer is {_option_text(options, key)}.")
    elif is_mc and right:
        parts.append(f"You got it: {_option_text(options, key)} is correct. Here is why.")
    parts.append(explanation)
    if steps:
        parts.append("Step by step:")
        parts += [f"{i}. {s}" for i, s in enumerate(steps, 1)]
    if is_mc and not message:
        parts.append('You can ask about any choice, for example "why not B?", or ask for the '
                     "steps.")
    return _join(parts)


def _words(text: str) -> set[str]:
    return {w.strip(".") for w in _WORD.findall(text.lower())} - _STOP - {""}


def _chunks(text: str) -> list[str]:
    """Paragraphs, and within long paragraphs, sentences."""
    out: list[str] = []
    for para in re.split(r"\n\s*\n|\n(?=[-*•] )", text):
        para = para.strip()
        if not para:
            continue
        if len(para) <= 320:
            out.append(para)
        else:
            out += [s.strip() for s in re.split(r"(?<=[.!?])\s+", para) if s.strip()]
    return out


def lesson_reply(*, title: str, notes: str, current: str, message: str) -> str:
    """Inside a lesson: quote the parts of the notes so far that best match the question."""
    asked = _words(message)
    current_chunks = _chunks(current)
    scored: list[tuple[int, int, str]] = []
    for order, chunk in enumerate(_chunks(notes) + current_chunks):
        overlap = len(asked & _words(chunk))
        if overlap:
            bonus = 1 if chunk in current_chunks else 0
            scored.append((overlap + bonus, -order, chunk))
    scored.sort(reverse=True)
    best = [c for _s, _o, c in scored[:2]]
    if best:
        intro = f'Here is what the lesson "{title}" says about that:'
        return _join([intro] + best + ["If that does not answer it, reread this section slowly "
                                       "and try the checkpoint question."])
    if current.strip():
        return _join([
            "The lesson so far does not mention that directly. The key idea in this section is:",
            current_chunks[0] if current_chunks else current.strip(),
            "Try asking with words from the lesson, or keep going: later sections may cover it."])
    return ("The lesson so far does not cover that yet. Keep going, and try asking again with "
            "words from the lesson.")


def _join(parts: list[str]) -> str:
    return "\n".join(p.strip() for p in parts if p and p.strip())
