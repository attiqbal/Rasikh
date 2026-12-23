"""The built-in tutor: answers from the human-written material only, with no AI and no network.

It is what students get when no AI provider is configured, when the AI add-on or the guardian's
AI-tutor consent is missing, or when an AI reply fails a check. Every sentence it returns is
copied from written text (the explanation, the solution steps, the choice rationales, the hint
ladder, the skill playbook, the trap pages, the lesson notes), so it can never invent a wrong
answer. It decides nothing about scores (invariant 1); it only picks which stored text to show.

builtin-v3 has the rules of v2 and calls itself Rasikh. It coaches rather than repeats: the page
already shows the answer and explanation, so after an answer the tutor opens with why the student's
choice is wrong and the trap it set, then offers taps: a walkthrough one step at a time (the
student tries each step before seeing the next), why any choice is right or wrong, the trap, a
simpler retelling, a speed tip, a similar question and the lesson. It also answers personal-detail,
stress and "who are you" messages.
"""

import re
from dataclasses import dataclass

from app.modules.ai_gateway.context import GroundedContext, Suggestion

BUILTIN_VERSION = "builtin-v3"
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


_SIMPLE_KEYS = ("don't get", "dont get", "do not get", "don't understand", "dont understand",
                "do not understand", "confus", "simpler", "simply", "eli5", "makes no sense",
                "lost", "huh", "explain")
_INTENTS: tuple[tuple[str, re.Pattern[str]], ...] = tuple((name, re.compile(rx, re.IGNORECASE))
                                                         for name, rx in (
    ("who", r"\bwho are you\b|\bwhat are you\b|\bare you (an? )?(ai|bot|robot|real|human|person|"
            r"teacher|chat ?gpt)\b"),
    ("others", r"\b(the )?others\b|\bother (choices|options|ones|answers)\b|\bthe rest\b|"
               r"\b(each|every|all the) (choice|option)s?\b"),
    ("all_steps", r"\b(all|the|full) (the )?steps\b|\bfull (solution|working)\b"),
    ("faster", r"\bfast(er)?\b|\bquick(er|ly)?\b|\bspeed\b|\btime\b|\bshortcut\b|\btips?\b"),
    ("walk", r"\bwalk\b|\bstep\b|\bhow (do|did|would|should|can) (i|you|we)\b|\bhow to\b|\bsolve\b|"
             r"\bwork (it|this) out\b|\bmethod\b|\bwhere do i start\b|\bnext\b"),
    ("trap", r"\btraps?\b|\btrick|\bfell for\b|\bfall for\b|\bfooled\b|\bmistake\b|"
             r"\bwhy did i (get|pick|choose|put)\b"),
    ("simpler", "|".join(re.escape(k) for k in _SIMPLE_KEYS) + r"|^\s*what\s*\??\s*$"),
    ("similar", r"\bsimilar\b|\banother\b|\bmore like\b|\bmore (questions|practice)\b|"
                r"\bpractice\b|\blike this\b"),
    ("lesson", r"\blessons?\b|\bvideos?\b|\blearn\b|\bteach\b|\bwatch\b"),
    ("answer", r"\b(the|correct|right) answer\b|\bwhich (one|choice|option) is (right|correct)\b|"
               r"\bjust tell me\b"),
    ("thanks", r"\b(thanks?|thank you|thx|ty|got it|makes sense|ok(ay)?|cool|nice|great)\b"),
))
_STRESS = re.compile(r"\bstress|\banxi|\bnervous\b|\bpanic|\bi'?m (so )?(stupid|dumb|bad at)|"
                     r"\bi suck\b|\b(gonna|going to|will) fail\b|\bi'?ll fail\b|\bhate (this|math|"
                     r"reading|the sat)\b|\bgive up\b|\btoo hard\b|\bcan'?t do (this|it)\b|"
                     r"\boverwhelm|\bworried\b|\bscared\b", re.IGNORECASE)
# Personal details and off-app contact. Masked email and numbers arrive as [email] / [number].
_PERSONAL = re.compile(r"\[email\]|\[number\]|\bsnap(chat)?\b|\binsta(gram)?\b|\bdiscord\b|"
                       r"\btik ?tok\b|\bwhats ?app\b|\btelegram\b|\bmeet (up|me|you)\b|"
                       r"\bwhere do you live\b|\bmy address\b|\byour (number|address|email)\b|"
                       r"\bmy (full |first |last |sur)?name('?s| is)\b|\bi live (in|at|on)\b|"
                       r"\bi'?m called\b|\bcall me [a-z]|\bmy (school|teacher|address|street|"
                       r"phone|home) (is|name)\b|\bi (go|attend|study|am enrolled) (to|at|in) "
                       r"[\w .'-]{2,40}\b(school|academy|college|prep|high)\b|"
                       r"\bi attend [a-z]", re.IGNORECASE)

STRESS_LINE = ("That feeling is really common, and it doesn't mean you're bad at this. Every "
               "question you get wrong here is one you're less likely to miss on test day. Let's "
               "take it one small step at a time.")
PERSONAL_REPLY = ("Please keep personal details like your name, email, phone number, address or "
                  "social accounts out of this chat. I'm a study helper that only works inside "
                  "Rasikh, so I can't meet or chat anywhere else. Ask me anything about this "
                  "question.")
WHO_REPLY = ("I'm Rasikh's built-in tutor. I don't use AI: everything I say comes from notes "
             "people wrote for this question and this skill, so I can't make things up. I can "
             "walk you through the question, explain any choice or show you the trap.")


def intent_of(message: str) -> str:
    """What a student's message asks for. Deterministic; the order settles overlaps."""
    if _PERSONAL.search(message):
        return "personal"
    for name, pattern in _INTENTS:
        if pattern.search(message):
            return name
    return "other"


@dataclass(frozen=True)
class Coached:
    text: str
    suggestions: tuple[Suggestion, ...]


def _short(text: str, limit: int = 2) -> str:
    """The first sentence or two of a stored text, for a simpler retelling."""
    parts = [p for p in re.split(r"(?<=[.!?])\s+", text.strip()) if p]
    return " ".join(parts[:limit]) if parts else text.strip()


def _walk_lines(ctx: GroundedContext) -> list[str]:
    """The steps for a walkthrough: the item's own steps, else the skill method applied to it."""
    if ctx.steps:
        return list(ctx.steps)
    lines = list(ctx.skill.method) if ctx.skill else list(ctx.hints)
    if ctx.explanation:
        lines.append(f"For this question: {ctx.explanation}")
    return lines


def coach(ctx: GroundedContext, message: str = "", step: int = 0) -> Coached:
    """After the student has answered: reply to what they asked, from stored text only, and
    offer the next things worth tapping. The answer is already shown on the page by now."""
    options, key = ctx.options, ctx.correct_answer.strip()
    is_mc = bool(options)
    picked = (ctx.student_answer or "").strip()
    picked_u = picked.upper()
    right = (picked_u == key.upper()) if is_mc else ctx.matches_key(picked) if picked else False
    trap = ctx.traps.get(picked_u) if is_mc and not right else None
    skill = ctx.skill
    msg = message.strip()
    asked = _letter_in(msg) if (msg and is_mc) else None
    intent = "letter" if asked else (intent_of(msg) if msg else "open")
    if re.fullmatch(r"\s*back to the question\s*", msg, re.IGNORECASE):
        intent = "open"
    parts: list[str] = []
    if msg and intent != "personal" and _STRESS.search(msg):
        parts.append(STRESS_LINE)
        if intent in ("other", "thanks"):
            intent = "stress"

    def opt(letter: str) -> str:
        return _option_text(options, letter)

    def named(letter: str) -> str:
        """Choice B ("the option text"): quoted, so the option's own punctuation stays clear."""
        full = opt(letter)
        body = full[2:].strip() if full[1:2] in (")", ".") else ""
        return f'{letter} ("{body}")' if body else letter

    def why_wrong(letter: str, opener: bool = False) -> str:
        why, note = ctx.rationales.get(letter), ctx.traps.get(letter)
        why = _lower_first(why).rstrip(".") + "." if why else ""
        if opener:
            line = f"You picked {named(letter)}." + (f" What went wrong: {why}" if why else "")
        else:
            line = f"{named(letter)} is not correct" + (f": {why}" if why else ".")
        if note:
            line += f' That is the "{note.name}" trap.'
        return line

    if intent == "personal":
        parts.append(PERSONAL_REPLY)
    elif intent == "who":
        parts.append(WHO_REPLY)
    elif intent == "open":
        if is_mc and picked and not right:
            parts.append(why_wrong(picked_u, opener=True))
            if trap:
                parts.append(f"{trap.one_liner}")
                if trap.often:
                    parts.append(f"Heads up: this trap has caught you {trap.caught} times in "
                                 "practice, so it's one of your top traps. Its page takes two "
                                 "minutes and is worth it.")
                parts.append(f"Quick check for next time: {trap.quick_check}")
            elif ctx.confidence == "sure":
                parts.append("You were sure about this one, which makes it the best kind of "
                             "mistake to learn from.")
            parts.append(f"The answer is {named(key.upper())}. What would you like to look at "
                         "next?")
        elif not right and picked:
            parts.append(f"You put {picked}, but the answer is {key}. Let's find where it went "
                         "off track: tap Walk me through it, and try each step before you look "
                         "at the next.")
        else:
            parts.append(f"You got it: {named(key.upper())} is right." if is_mc else
                         f"You got it: {key} is right.")
            if ctx.confidence == "guess":
                parts.append("You said you were guessing, so here's the reason. Knowing why "
                             f"turns a lucky guess into a sure point. {_short(ctx.explanation)}")
            if skill:
                parts.append(f"Speed tip: {skill.fast_tip}")
    elif intent == "letter" and asked:
        if asked == key.upper():
            parts.append(f"{named(asked)} is the correct answer.")
            parts.append(ctx.explanation)
        else:
            parts.append(why_wrong(asked))
            parts.append(f"The correct answer is {named(key.upper())}. {ctx.explanation}")
    elif intent == "others" and is_mc:
        parts.append(f"{named(key.upper())} is correct. {ctx.explanation}")
        parts += [why_wrong(letter) for letter in "ABCD"
                  if letter != key.upper() and any(o.strip().upper().startswith(letter)
                                                   for o in options)]
    elif intent == "all_steps" and (ctx.steps or ctx.hints or skill):
        lines = _walk_lines(ctx)
        parts.append("Here is the method, one step at a time:")
        parts += [f"{i}. {s}" for i, s in enumerate(lines, 1)]
        if not ctx.steps and ctx.explanation and not lines[-1].endswith(ctx.explanation):
            parts.append(ctx.explanation)
    elif intent in ("walk", "all_steps", "others"):
        lines = _walk_lines(ctx)
        i = max(0, min(step, len(lines) - 1)) if lines else 0
        if not lines:
            parts.append(ctx.explanation)
        else:
            if i == 0:
                parts.append("Let's do it together. Try each step yourself before you tap for "
                             "the next one.")
            parts.append(f"Step {i + 1} of {len(lines)}: {lines[i]}")
            if i + 1 < len(lines):
                parts.append("What would you do next? Have a go, then check.")
            else:
                parts.append("That's the whole method. Want to try one like it on your own?")
    elif intent == "simpler":
        if skill:
            parts.append(f"In one line: {skill.big_idea}")
        parts.append(f"Here: {_short(ctx.explanation)}")
        parts.append("Still fuzzy? Tap Walk me through it and we'll go one step at a time.")
    elif intent == "trap":
        if trap:
            parts.append(f'The choice you picked sets the "{trap.name}" trap. {trap.one_liner}')
            if trap.checklist:
                parts.append("How to stay safe:")
                parts += [f"{i}. {c}" for i, c in enumerate(trap.checklist, 1)]
            parts.append(f"Quick check: {trap.quick_check}")
        elif right:
            parts.append("You didn't fall for a trap on this one. Nice.")
            if skill:
                parts.append(f"Keep checking: {skill.self_check}")
        else:
            parts.append("This one has no named trap: it was a slip in the working, not a "
                         "trick in the choices.")
            if skill:
                parts.append(f"Before you submit next time, ask: {skill.self_check}")
    elif intent == "faster":
        if skill:
            parts.append(f"Speed tip: {skill.fast_tip}")
            parts.append(f"Before you submit, ask: {skill.self_check}")
        else:
            parts.append("Speed comes from doing the same method every time. Tap Walk me "
                         "through it to see the method for this one.")
    elif intent == "similar":
        parts.append("Good plan. A couple more like this is the best way to lock it in. Tap "
                     "Try 3 like this below.")
    elif intent == "lesson":
        parts.append("The lesson on this skill explains it with a worked example, and its "
                     "videos where they are ready. Tap Open the lesson below.")
    elif intent == "answer":
        parts.append(f"The answer is {named(key.upper()) if is_mc else key}. {ctx.explanation}")
    elif intent == "thanks":
        parts.append("Anytime. Want to lock it in with a similar question?")
    elif intent == "stress":
        parts.append("Try this: tap Walk me through it, and do just the first step.")
    else:
        best = _best_match(msg, [ctx.explanation, *ctx.steps,
                                 *(f"{opt(k)}: {v}" for k, v in ctx.rationales.items())])
        if best:
            parts.append("Here's the part of the explanation that fits best:")
            parts.append(best)
        else:
            parts.append("I can only help with this question. Try one of these:")
    return Coached(_join(parts), _suggest(ctx, intent, step, right, picked_u, trap is not None))


def _suggest(ctx: GroundedContext, intent: str, step: int, right: bool, picked: str,
             has_trap: bool) -> tuple[Suggestion, ...]:
    out: list[Suggestion] = []
    lines = _walk_lines(ctx)
    if intent == "walk" and step + 1 < len(lines):
        out.append(Suggestion("Next step", "next step", step + 1))
        out.append(Suggestion("Show all steps", "show all the steps"))
    elif intent not in ("walk", "all_steps") and lines:
        out.append(Suggestion("Walk me through it", "walk me through it"))
    if ctx.options:
        key = ctx.correct_answer.strip().upper()
        if picked and not right and intent not in ("open", "letter"):
            out.append(Suggestion(f"Why is {picked} wrong?", f"why is {picked} wrong"))
        if intent != "others":
            out.append(Suggestion("Why not the others?", "why are the others wrong"))
        if intent == "letter" or (right and intent == "open"):
            pass
        elif intent != "answer" and not right:
            out.append(Suggestion(f"Why is {key} right?", f"why is {key} right"))
    if has_trap and intent not in ("trap", "personal"):
        out.append(Suggestion("Show me the trap", "what's the trap"))
    if intent != "simpler":
        out.append(Suggestion("Explain it simpler", "explain it more simply"))
    if ctx.skill and intent != "faster":
        out.append(Suggestion("How do I go faster?", "how do I do these faster"))
    seen: set[str] = set()
    uniq = [s for s in out if not (s.label in seen or seen.add(s.label))]  # type: ignore[func-returns-value]
    return tuple(uniq[:4])


def _lower_first(text: str) -> str:
    text = text.strip()
    return text[:1].lower() + text[1:] if text[:1].isupper() and not text[1:2].isupper() else text


def _best_match(message: str, chunks: list[str]) -> str | None:
    asked = _words(message)
    if not asked:
        return None
    scored = [(len(asked & _words(c)), -i, c) for i, c in enumerate(chunks) if c]
    scored = [s for s in scored if s[0] > 0]
    return max(scored)[2] if scored else None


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
