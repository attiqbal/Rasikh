"""What a school-written question may hold, checked in one place for the form, the spreadsheet
import and QTI. Two answer types only, both marked by plain code (invariant 1): one right choice
out of two to six, and a typed number. Pure: no database."""

import csv
import io
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from app.modules.scoring import marking

MAX_STEM, MAX_PASSAGE, MAX_OPTION, MAX_EXPLANATION, MAX_HINT = 2000, 8000, 500, 2000, 500
MAX_HINTS, MAX_ROWS, MAX_BYTES, MAX_STANDARDS = 3, 500, 5_000_000, 5
LEVELS = {"easy": 2, "medium": 4, "hard": 6}  # the bank's 1-7 difficulty scale
LETTERS = "ABCDEF"
OPTION_COLUMNS = ("a", "b", "c", "d", "e", "f")
COLUMNS = ("standard", "question", *OPTION_COLUMNS, "answer", "explanation", "level", "language",
           "use", "passage", "hint")


class Invalid(ValueError):
    """`code` picks the sentence the screen shows; the message is the English of it."""

    def __init__(self, code: str, message: str, **detail: Any) -> None:
        super().__init__(message)
        self.code, self.detail = code, detail


@dataclass(frozen=True)
class Draft:
    stem: str
    options: tuple[str, ...]  # empty for a typed number
    answers: tuple[str, ...]  # one option letter, or the accepted numbers
    language: str = "ar"
    level: str = "medium"
    use: str = "practice"
    passage: str | None = None
    explanation: str | None = None
    hints: tuple[str, ...] = ()

    @property
    def answer_type(self) -> str:
        return "multiple_choice" if self.options else "numeric_entry"

    def content(self) -> dict[str, Any]:
        out: dict[str, Any] = {"stem": self.stem, "lang": self.language,
                               "correct_answer": self.answers[0]}
        if self.options:
            out["options"] = list(self.options)
        else:
            out["accepted_answers"] = list(self.answers)
        for key, value in (("stimulus", self.passage), ("explanation", self.explanation),
                           ("hints", list(self.hints))):
            if value:
                out[key] = value
        return out


def clean(d: Draft) -> Draft:
    """The draft with its text tidied, or Invalid with the first thing to put right."""
    stem = d.stem.strip()
    if not stem or len(stem) > MAX_STEM:
        raise Invalid("question_text", f"Write the question, in up to {MAX_STEM} characters")
    options = tuple(o.strip() for o in d.options)
    while options and not options[-1]:
        options = options[:-1]
    if d.language not in ("ar", "en"):
        raise Invalid("language", "The language is ar or en")
    if d.level not in LEVELS:
        raise Invalid("level", "The level is easy, medium or hard")
    if d.use not in ("practice", "check"):
        raise Invalid("use", "The use is practice or check")
    if options:
        if len(options) < 2 or any(not o or len(o) > MAX_OPTION for o in options):
            raise Invalid("options", f"Give two to six choices with no gaps, each up to "
                                     f"{MAX_OPTION} characters")
        if len(options) > len(LETTERS):
            raise Invalid("options", "A question has at most six choices")
        if len({o.casefold() for o in options}) != len(options):
            raise Invalid("same_options", "Two of the choices are the same")
        answers = tuple(a.strip().upper() for a in d.answers if a.strip())
        if len(answers) != 1 or answers[0] not in LETTERS[:len(options)]:
            raise Invalid("one_right", "Mark one of the choices as right")
    else:
        answers = tuple(dict.fromkeys(_number(a) for a in d.answers if a.strip()))
        if not answers or any(marking.entry_problem("numeric_entry", a) for a in answers):
            raise Invalid("number", "The answer is a number, such as 12, 3.5 or 3/4")
    passage, explanation = (d.passage or "").strip(), (d.explanation or "").strip()
    hints = tuple(h.strip() for h in d.hints if h.strip())
    if len(passage) > MAX_PASSAGE or len(explanation) > MAX_EXPLANATION or \
            len(hints) > MAX_HINTS or any(len(h) > MAX_HINT for h in hints):
        raise Invalid("too_long", "The passage, explanation or hints are too long")
    return replace(d, stem=stem, options=options, answers=answers, passage=passage or None,
                   explanation=explanation or None, hints=hints)


_ARABIC = str.maketrans("٠١٢٣٤٥٦٧٨٩٫−", "0123456789.-")


def _number(raw: str) -> str:
    return raw.strip().translate(_ARABIC).replace(" ", "")


# ---- spreadsheet import ------------------------------------------------------------------------

@dataclass(frozen=True)
class Row:
    line: int
    codes: tuple[str, ...]
    draft: Draft


@dataclass
class Parsed:
    rows: list[Row] = field(default_factory=list)
    errors: list[dict[str, Any]] = field(default_factory=list)  # {line, code, message}

    def fail(self, line: int | str, exc: Invalid) -> None:
        self.errors.append({"line": line, "code": exc.code, "message": str(exc), **exc.detail})


def _decode(data: bytes) -> str:
    """UTF-8, or the encoding Excel uses for a CSV on an Arabic Windows computer."""
    for enc in ("utf-8-sig", "cp1256"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise Invalid("file", "The file could not be read. Save it as CSV UTF-8")


def _split(raw: str, seps: str) -> tuple[str, ...]:
    for s in seps[1:]:
        raw = raw.replace(s, seps[0])
    return tuple(p.strip() for p in raw.split(seps[0]) if p.strip())


def read_csv(data: bytes) -> Parsed:
    """Questions from a spreadsheet saved as CSV. A row that cannot be used is reported with its
    line number and what is wrong; the others go in."""
    text = _decode(data)
    first = text.splitlines()[0] if text.strip() else ""
    sep = max((",", ";", "\t"), key=first.count)
    reader = csv.DictReader(io.StringIO(text), delimiter=sep)
    names = {(n or "").strip().casefold(): n for n in reader.fieldnames or []}
    if missing := [c for c in ("standard", "question", "answer") if c not in names]:
        raise Invalid("columns", f"The file has no column named {', '.join(missing)}",
                      columns=missing)
    out = Parsed()
    for n, raw in enumerate(reader):
        if n >= MAX_ROWS:
            raise Invalid("too_many", f"A file holds at most {MAX_ROWS} questions")
        line = reader.line_num
        cell = {c: str(raw.get(names[c]) or "").strip() for c in COLUMNS if c in names}
        if not any(cell.values()):
            continue
        get = cell.get
        try:
            codes = _split(get("standard", ""), ";,،")
            if not codes:
                raise Invalid("standard", "Give the standard's code")
            options = tuple(get(c, "") for c in OPTION_COLUMNS)
            stem = get("question", "")
            out.rows.append(Row(line, codes, clean(Draft(
                stem=stem, options=options if any(options) else (),
                answers=_split(get("answer", ""), "|"),
                language=(get("language") or _language(stem)).lower(),
                level=(get("level") or "medium").lower(),
                use=(get("use") or "practice").lower(), passage=get("passage"),
                explanation=get("explanation"), hints=_split(get("hint", ""), "|")))))
        except Invalid as exc:
            out.fail(line, exc)
    return out


def _language(text: str) -> str:
    return "ar" if any("\u0600" <= ch <= "\u06ff" for ch in text) else "en"


def template() -> bytes:
    """An empty spreadsheet with the column names and two example rows, readable by Excel."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(COLUMNS)
    w.writerow(["MA.G05.01.01", "كم يساوي 7 × 8؟", "54", "56", "58", "64", "", "", "B",
                "7 × 8 = 56", "easy", "ar", "practice", "", "فكّر في 7 × 4 ثم ضاعف الناتج"])
    w.writerow(["MA.G05.01.01", "What is 3/4 as a decimal?", "", "", "", "", "", "", "0.75",
                "3 ÷ 4 = 0.75", "medium", "en", "check", "", ""])
    return b"\xef\xbb\xbf" + buf.getvalue().encode()


def from_qti(stem: str, options: Sequence[tuple[str, str]], correct: Sequence[str],
             language: str | None) -> Draft:
    ids = [i for i, _ in options]
    answers = (LETTERS[ids.index(correct[0])],) if options and ids.index(correct[0]) < 6 \
        else tuple(correct)
    lang = (language or "")[:2].lower()
    return clean(Draft(stem=stem, options=tuple(t for _, t in options), answers=answers,
                       language=lang if lang in ("ar", "en") else _language(stem)))
