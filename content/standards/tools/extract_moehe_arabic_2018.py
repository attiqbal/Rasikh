"""Extract the 2018 MoEHE Arabic KG-12 standards into a Rasikh standards file.

Input: the text copy in the project's Qatar education library (a PDF-to-text conversion of
"معايير المناهج التعليمية لدولة قطر: اللغة العربية", MoEHE 2018, hosted by ABEGS). Output:
content/standards/qa-arabic-moehe-2018.json, loaded by `python -m app.modules.standards.importer`.

    python -I content/standards/tools/extract_moehe_arabic_2018.py SOURCE.md OUT.json

What is official and what is not:
- Structure, codes, standard statements, outcomes and competencies come from the document.
  The text is machine-extracted from a PDF whose Arabic fonts map some letters wrongly, so a
  dictionary repair runs and every row keeps `text_status: machine_extracted` until a person
  proof-reads it against the PDF.
- Domain weights (Appendix A) are official. Per-standard weights split a domain's weight equally
  between its standards; they are Rasikh's derivation (`unofficial_mapping`).
- Prerequisite links are Rasikh's derivation (`unofficial_mapping`): see `prerequisites()`.

Codes in the PDF are written right to left: "3.1.2" in the text is strand 2, standard 1,
outcome 3. Rasikh codes are AR.<grade>.<strand>.<standard>[.<outcome>], e.g. AR.G03.09.02.

The published file was corrected against the PDF on 23 December 2026. Running this over it
would undo the corrections: write to another path and compare.
"""

import hashlib
import json
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

SOURCE_URL = ("https://cdn-files.abegs.org/abegs-marsad-prod/uploads/"
              "e1ca06ba-b795-4594-a0fa-37569520204b.pdf")

# (grade label, grade number, stream, first page, last page) in the source PDF.
GRADES = [
    ("KG", 0, None, 82, 90), ("G01", 1, None, 91, 102), ("G02", 2, None, 103, 115),
    ("G03", 3, None, 116, 135), ("G04", 4, None, 136, 150), ("G05", 5, None, 151, 166),
    ("G06", 6, None, 167, 182), ("G07", 7, None, 183, 202), ("G08", 8, None, 203, 221),
    ("G09", 9, None, 222, 243), ("G10", 10, None, 244, 260),
    ("G11L", 11, "literary", 261, 278), ("G11S", 11, "scientific", 279, 295),
    ("G12L", 12, "literary", 296, 314), ("G12S", 12, "scientific", 315, 333),
]

DOMAINS = [
    ("word_sentence", "الكلمة والجملة", "Word and sentence"),
    ("listening_speaking", "الاستماع والتحدث", "Listening and speaking"),
    ("reading", "القراءة", "Reading"),
    ("writing", "الكتابة", "Writing"),
]

# Strands per band, from the domain tables in section 4 of the document (pages 8-9).
# (number, domain, Arabic name, English name, weight pools)
# Weight pools say which Appendix A column(s) a strand's standards draw their weight from.
WS, LS, RD, WR = "word_sentence", "listening_speaking", "reading", "writing"
STRANDS = {
    "KG-3": [
        (1, WS, "تنمية المهارات الصوتية", "Developing phonological skills", ("embedded",)),
        (2, WS, "الأبجدية", "The alphabet", ("embedded",)),
        (3, WS, "المفردات", "Vocabulary", ("embedded",)),
        (4, WS, "تنمية معرفته بالأنماط اللغوية والتراكيب",
         "Language patterns and structures", ("embedded",)),
        (5, LS, "تنمية إستراتيجيات الاستماع والتحدث", "Listening and speaking strategies",
         ("listening", "speaking")),
        (6, LS, "تنمية مهارات الاستماع", "Listening skills", ("listening",)),
        (7, LS, "التحدث بغرض التواصل", "Speaking to communicate", ("speaking",)),
        (8, RD, "تنمية إستراتيجيات القراءة", "Reading strategies", ("reading",)),
        (9, RD, "تنمية مهارات القراءة للفهم", "Reading for understanding", ("reading",)),
        (10, WR, "تنمية مهارات الكتابة", "Writing skills", ("writing",)),
        (11, WR, "كتابة النص", "Writing texts", ("writing",)),
    ],
    "4-6": [
        (1, WS, "تعزيز مهارة التهجئة", "Spelling", ("word_sentence",)),
        (2, WS, "تعرف المفردات وتنميتها", "Vocabulary", ("word_sentence",)),
        (3, WS, "تنمية معرفته النحوية", "Grammar", ("word_sentence",)),
        (4, LS, "تنمية إستراتيجيات الاستماع والتحدث", "Listening and speaking strategies",
         ("listening", "speaking")),
        (5, LS, "تنمية مهارات الاستماع", "Listening skills", ("listening",)),
        (6, LS, "التحدث بغرض التواصل", "Speaking to communicate", ("speaking",)),
        (7, RD, "تنمية إستراتيجيات القراءة", "Reading strategies", ("reading",)),
        (8, RD, "تنمية مهارات القراءة للفهم", "Reading for understanding", ("reading",)),
        (9, WR, "تنمية مهارات الكتابة", "Writing skills", ("writing",)),
        (10, WR, "كتابة النص", "Writing texts", ("writing",)),
    ],
    "7-12": [
        (1, WS, "التهجئة", "Spelling", ("word_sentence",)),
        (2, WS, "المفردات", "Vocabulary", ("word_sentence",)),
        (3, WS, "الصرف", "Morphology", ("word_sentence",)),
        (4, WS, "بناء الجملة", "Sentence structure", ("word_sentence",)),
        (5, WS, "الفقرات ووحدة النص", "Paragraphs and text unity", ("word_sentence",)),
        (6, WS, "خصائص الأسلوب غير الأدبي", "Features of non-literary style",
         ("word_sentence",)),
        (7, WS, "التغير اللغوي", "Language change", ("word_sentence",)),
        (8, RD, "تنمية مهارات البحث والدراسة", "Research and study skills", ("reading",)),
        (9, RD, "القراءة للفهم", "Reading for meaning", ("reading",)),
        (10, RD, "فهم صنعة الكاتب", "Understanding the writer's craft", ("reading",)),
        (11, RD, "دراسة النصوص الأدبية", "Studying literary texts", ("reading",)),
        (12, WR, "التخطيط للكتابة وكتابة المسودة والتقديم", "Planning, drafting and presenting",
         ("writing",)),
        (13, WR, "التخيل والاستكشاف والإمتاع", "Imagine, explore, entertain", ("writing",)),
        (14, WR, "الإخبار والشرح والوصف", "Inform, explain, describe", ("writing",)),
        (15, WR, "الإقناع والنقاش والنصح", "Persuade, argue, advise", ("writing",)),
        (16, WR, "التحليل والنقد والتعليق", "Analyse, review, comment", ("writing",)),
        (17, LS, "تنمية مهارة التحدث", "Speaking", ("speaking",)),
        (18, LS, "تنمية مهارة الاستماع", "Listening", ("listening",)),
        (19, LS, "المشاركة في المناقشات الجماعية", "Group discussion",
         ("listening", "speaking")),
        (20, LS, "تنمية مهارة الأداء", "Performance", ("speaking",)),
    ],
}

# Appendix A (page 334): approximate share of teaching and assessment time per column.
# KG-3 has no separate word-and-sentence share: it is taught through the other four.
DOMAIN_WEIGHTS = {
    "KG-3": {"listening": 25, "speaking": 25, "reading": 25, "writing": 25, "word_sentence": 0},
    "4-6": {"word_sentence": 15, "listening": 15, "speaking": 20, "reading": 25, "writing": 25},
    "7-12": {"word_sentence": 20, "listening": 10, "speaking": 10, "reading": 30, "writing": 30},
}

# Competencies of the Qatar National Curriculum Framework, as written in the KAFAYA column.
COMPETENCIES = [
    ("communication", "التواصل", "Communication"),
    ("creative_thinking", "التفكير الإبداعي", "Creative thinking"),
    ("critical_thinking", "التفكير الناقد", "Critical thinking"),
    ("inquiry_research", "التقصي والبحث", "Inquiry and research"),
    ("problem_solving", "حل المشكلات", "Problem solving"),
    ("cooperation", "التعاون والمشاركة", "Cooperation and participation"),
    ("numeracy", "الكفاية العددية", "Numeracy"),
    ("linguistic", "الكفاية اللغوية", "Linguistic competence"),
]
# Phrases in the column, spaces removed, and the competency codes they mean.
COMP_PHRASES = sorted([
    ("التفكيرالإبداعيوالناقد", ("creative_thinking", "critical_thinking")),
    ("التفكيرالناقدوالإبداعي", ("creative_thinking", "critical_thinking")),
    ("التواصلوالتفكيرالناقد", ("communication", "critical_thinking")),
    ("التواصلوالتفكيرالإبداعي", ("communication", "creative_thinking")),
    ("التواصل", ("communication",)), ("التفكيرالإبداعي", ("creative_thinking",)),
    ("التفكيرالناقد", ("critical_thinking",)), ("والناقد", ("critical_thinking",)),
    ("التقصيوالبحث", ("inquiry_research",)), ("حلالمشكلات", ("problem_solving",)),
    ("التعاونوالمشاركة", ("cooperation",)), ("الكفايةالعددية", ("numeracy",)),
    ("الكفايةاللغوية", ("linguistic",)),
], key=lambda p: -len(p[0]))

STD = re.compile(r"(?<![\d.])(\d{1,2})\s?\.\s?(\d{1,2})(?![\d.]|\s?\.\s?\d)")
HYPHEN = re.compile(r"(?m)^\s*(\d{1,2})-(\d{1,2})(?![\d.])")
OUT = re.compile(r"(?<![\d.])(\d{1,2})\s?\.\s?(\d{1,2})\s?\.\s?(\d{1,2})(?![\d.])")
NOISE = [
    re.compile(r"^.*المعيار.*نتاجات.*$|^.*نتاجات.*المعيار.*$|^\s*الكفاية\s*$"),
    re.compile(r"^\s*(أولا|أولاً|ثانيا|ثانياً|ثالثا|ثالثاً|رابعا|رابعاً)\s*[-:]?\s*\D{0,40}$"),
    re.compile(r"^\s*\d{1,2}\s*[-.]\s+\D{3,70}$"),  # strand heading "3 . الصرف"
    re.compile(r"^.*\d{1,2}\.\d{1,2}\s*:?\s*(الصف|الروضة|الحادي|الثاني عشر).*$"),
]
AR_LETTERS = re.compile(r"[ء-ي]")
SEP = "ـ"  # tatweel


def pages(path: Path) -> dict[int, str]:
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"\n\[(\d+)\]\s*\n", text)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}


def band_of(grade: int) -> str:
    return "KG-3" if grade <= 3 else "4-6" if grade <= 6 else "7-12"


# ----------------------------------------------------------------------------- text repair
def squash(s: str) -> str:
    return re.sub(r"\s+", "", s)


def strip_kashida_runs(word: str) -> str:
    """Justified columns turned kashida into runs of ز. A run at the end of a word hides the
    real final ز (تعزيززز = تعزيز); inside a word it hides nothing (فهزززم = فهم)."""
    word = word.replace(SEP, "")
    word = re.sub(r"ز{2,}$", "ز", word)
    return re.sub(r"ز{2,}", "", word)


# Single-letter font substitutions seen in the standard-statement column.
SWAPS = [("ل", "ز"), ("ي", "أ"), ("ن", "ح"), ("و", "ظ"), ("ي", "ئ"), ("ل", "ظ")]


# Real words that a swap would wrongly "repair".
KEEP = frozenset({"المجال", "مجال", "نور", "تحيل", "يمكن", "قلب", "الجمل", "جمل"})


def candidates(word: str) -> list[str]:
    out = []
    for bad, good in SWAPS:
        for i, ch in enumerate(word):
            if ch == bad and not (i == 0 and bad == "ي"):  # يمكن is not أمكن
                out.append(word[:i] + good + word[i + 1:])
    return out


class Repairer:
    def __init__(self, vocab: Counter[str]) -> None:
        self.vocab = vocab
        self.fixed: Counter[tuple[str, str]] = Counter()
        self.unknown: Counter[str] = Counter()

    def word(self, w: str) -> str:
        core = strip_kashida_runs(w)
        bare = re.sub(r"[^ء-ي]", "", core)
        if not bare or bare in KEEP:
            return core
        best = max(candidates(bare), key=lambda c: self.vocab[c], default=None)
        have = self.vocab[bare]
        if best and self.vocab[best] >= 2 and (have == 0 or self.vocab[best] >= 5 * have + 3):
            self.fixed[(bare, best)] += 1
            return core.replace(bare, best) if bare in core else best
        if self.vocab[bare] == 0:
            self.unknown[bare] += 1
        return core

    def text(self, s: str) -> str:
        return " ".join(self.word(w) for w in s.split())


def tidy(s: str) -> str:
    s = s.replace(SEP, "")
    s = re.sub(r"\s+", " ", s).strip(" .:،-–‏")
    s = re.sub(r"\s+([.،:؛)])", r"\1", s)
    s = re.sub(r"([(])\s+", r"\1", s)
    # Right-to-left extraction moves a closing bracket from the end of a line to its start.
    while s.startswith(")") and s.count("(") > s.count(")") - 1:
        s = s[1:].strip() + ")"
        s = s.strip(" .")
    return s.strip()


def take_competencies(seg: str) -> tuple[str, set[str]]:
    """Remove competency phrases from the edges and from lines of their own."""
    found: set[str] = set()
    lines = []
    for line in seg.split("\n"):
        sq = squash(line)
        rest = sq
        hit = True
        while rest and hit:
            hit = False
            for phrase, codes in COMP_PHRASES:
                if rest.startswith(phrase):
                    found.update(codes)
                    rest = rest[len(phrase):].lstrip("/،و")
                    hit = True
                    break
        if sq and not rest:
            continue  # the whole line was competencies
        lines.append(line)
    text = "\n".join(lines)
    changed = True
    while changed:
        changed = False
        t = text.strip()
        for phrase, codes in COMP_PHRASES:
            pat = r"\s*".join(map(re.escape, phrase))
            m = re.search(r"(?:^|[\s/،.])(" + pat + r")\s*[/،]?\s*$", t)
            if m:
                found.update(codes)
                text = t[:m.start(1)]
                changed = True
                break
            m = re.match(r"^\s*(" + pat + r")(?:\s|$)", t)
            if m and len(t) > m.end() + 3:
                found.update(codes)
                text = t[m.end():]
                changed = True
                break
    return text, found


# --------------------------------------------------------------------------------- parsing
def clean_lines(text: str) -> str:
    keep = []
    for line in text.split("\n"):
        if any(p.match(line) for p in NOISE):
            continue
        keep.append(line)
    return "\n".join(keep)


def parse_grade(text: str, n_strands: int) -> "OrderedDict[tuple[int, int], dict]":
    text = clean_lines(text)
    ok = range(1, n_strands + 1)
    outs = [(m.start(), m.end(), tuple(int(x) for x in m.groups())) for m in OUT.finditer(text)]
    # Codes are right to left: (outcome, standard, strand).
    std_keys = {(t, s) for _, _, (o, s, t) in outs if t in ok}
    tokens: list[tuple[int, int, str, tuple[int, ...]]] = [(a, b, "o", k) for a, b, k in outs]
    for m in STD.finditer(text):
        s, t = int(m.group(1)), int(m.group(2))
        if t in ok:
            tokens.append((m.start(), m.end(), "s", (s, t)))
    for m in HYPHEN.finditer(text):  # "4-2" = strand 4, standard 2 (left to right)
        t, s = int(m.group(1)), int(m.group(2))
        if t in ok:
            tokens.append((m.start(), m.end(), "s", (s, t)))
    tokens.sort()

    def confirmed(i: int, s: int, t: int) -> bool:
        """A standard code not seen in any outcome code counts only if the next outcome
        code carries both of its numbers (some sections print outcome codes in another
        order, e.g. "1.9.1" under standard 9.1 for 1.1.9)."""
        if (t, s) in std_keys:
            return True
        for _, _, kind, key in tokens[i + 1:]:
            if kind == "o":
                rest = list(key)
                for x in (s, t):
                    if x not in rest:
                        return False
                    rest.remove(x)
                return True
        return False

    tokens = [tok for i, tok in enumerate(tokens)
              if tok[2] == "o" or confirmed(i, tok[3][0], tok[3][1])]
    # Pass 1: give every token its standard (t, s) and outcome number.
    placed: list[tuple[int, int, str, tuple[int, int], int]] = []  # (a, b, kind, (t, s), o)
    cur: tuple[int, int] | None = None
    for a, b, kind, key in tokens:
        if kind == "s":
            s, t = key
            cur = (t, s)
            placed.append((a, b, "s", (t, s), 0))
            continue
        o, s, t = key
        if cur and t < cur[0]:
            # A strand number lower than the current one is a misprinted order
            # (e.g. "1.9.1" under standard 9.1): read it as the current standard.
            rest = list(key)
            if cur[0] in rest:
                rest.remove(cur[0])
                if cur[1] in rest:
                    rest.remove(cur[1])
                    t, s, o = cur[0], cur[1], rest[0]
        if t in ok:
            placed.append((a, b, "o", (t, s), o))

    def between(i: int, j: int) -> str:
        """Text after token i up to token j (i = -1: from the start)."""
        start = placed[i][1] if i >= 0 else 0
        stop = placed[j][0] if j < len(placed) else len(text)
        return text[start:stop]

    # A standard printed after its first outcome is a flipped table (outcome text, then its
    # code; the standard's text sits between the first outcome code and the standard code).
    first_o: dict[tuple[int, int], int] = {}
    s_at: dict[tuple[int, int], int] = {}
    for i, (_, _, kind, key, _) in enumerate(placed):
        if kind == "o":
            first_o.setdefault(key, i)
        else:
            s_at.setdefault(key, i)
    flipped = {k for k, i in s_at.items() if k in first_o and first_o[k] < i}

    result: OrderedDict[tuple[int, int], dict] = OrderedDict()

    def row_for(key: tuple[int, int]) -> dict:
        return result.setdefault(key, {"strand": key[0], "number": key[1],
                                       "outcomes": OrderedDict(), "competencies": set(),
                                       "text": ""})

    for i, (_, _, kind, key, o) in enumerate(placed):
        row = row_for(key)
        if key in flipped:
            if kind == "s":
                if i != s_at[key]:
                    continue
                seg, comps = take_competencies(between(i - 1, i))
                row["text"] = seg
            else:
                seg, comps = take_competencies(between(i - 1, i))
                if i == first_o[key] or len(AR_LETTERS.findall(seg)) >= 6:
                    row["outcomes"].setdefault(o, seg)
            row["competencies"] |= comps
            continue
        seg, comps = take_competencies(between(i, i + 1))
        if len(AR_LETTERS.findall(seg)) < 6:
            # Text printed before its number (a column order quirk in some tables).
            alt, c2 = take_competencies(between(i - 1, i))
            if len(AR_LETTERS.findall(alt)) >= 6:
                seg, comps = alt, comps | c2
        if kind == "s":
            if i != s_at[key]:
                continue  # the same code printed twice (a column break); keep the first
            row["text"] = seg
        else:
            row["outcomes"].setdefault(o, seg)
        row["competencies"] |= comps
    return OrderedDict(sorted(result.items()))


# ---------------------------------------------------------------------------- derivations
def weights(grade_rows: list[dict], band: str) -> None:
    """Split each Appendix A column equally between the standards that draw on it, then
    normalise so a grade's weights add up to 1. KG-3 word-and-sentence standards have no
    share of their own in the source, so their weight is left empty."""
    pools = DOMAIN_WEIGHTS[band]
    strand_pools = {n: p for n, _, _, _, p in STRANDS[band]}
    count: Counter[str] = Counter()
    for r in grade_rows:
        for pool in strand_pools[r["strand"]]:
            count[pool] += 1
    raw = {}
    for r in grade_rows:
        ps = strand_pools[r["strand"]]
        if ps == ("embedded",):
            raw[r["code"]] = None
            continue
        raw[r["code"]] = sum(pools[p] / count[p] / len(ps) for p in ps)
    total = sum(v for v in raw.values() if v)
    for r in grade_rows:
        v = raw[r["code"]]
        r["weight"] = round(v / total, 5) if v else None


def prerequisites(by_grade: dict[str, list[dict]]) -> list[dict]:
    """Rasikh's derived links (not in the document): a standard's prerequisite is the standard
    with the same strand and number one grade below, inside the same band (the document's
    scope-and-sequence keeps codes stable within a band). Grade 11-12 streams follow grade 10
    and grade 11 of the same stream. Across band boundaries (G3->G4, G6->G7) strands are
    renumbered, so links follow STRAND_BRIDGE and point at every standard of the earlier
    strand's last grade."""
    order = [g[0] for g in GRADES]
    prev = {"G11L": "G10", "G11S": "G10", "G12L": "G11L", "G12S": "G11S"}
    for i, g in enumerate(order):
        if g not in prev and i:
            prev[g] = order[i - 1]
    links = []
    idx = {g: {(r["strand"], r["number"]): r for r in rows} for g, rows in by_grade.items()}
    for g, rows in by_grade.items():
        p = prev.get(g)
        if not p:
            continue
        same_band = band_of(GRADE_NUM[g]) == band_of(GRADE_NUM[p])
        for r in rows:
            if same_band:
                q = idx[p].get((r["strand"], r["number"]))
                if q:
                    links.append({"standard": r["code"], "prerequisite": q["code"],
                                  "method": "same-code-previous-grade-v1"})
            else:
                bridge = STRAND_BRIDGE[(band_of(GRADE_NUM[p]), band_of(GRADE_NUM[g]))]
                for old in bridge.get(r["strand"], ()):
                    # Bridge to the earlier strand's last standard (its most advanced).
                    cands = [q for (st, _), q in idx[p].items() if st == old]
                    if cands:
                        q = max(cands, key=lambda q: q["number"])
                        links.append({"standard": r["code"], "prerequisite": q["code"],
                                      "method": "strand-bridge-v1"})
    return links


GRADE_NUM = {g[0]: g[1] for g in GRADES}
# New-band strand -> earlier-band strands it grows from.
STRAND_BRIDGE = {
    ("KG-3", "4-6"): {1: (1, 2), 2: (3,), 3: (4,), 4: (5,), 5: (6,), 6: (7,), 7: (8,),
                      8: (9,), 9: (10,), 10: (11,)},
    ("4-6", "7-12"): {1: (1,), 2: (2,), 3: (3,), 4: (3,), 5: (10,), 6: (8,), 8: (7,), 9: (8,),
                      10: (8,), 11: (8,), 12: (9,), 13: (10,), 14: (10,), 15: (10,),
                      16: (10,), 17: (6,), 18: (5,), 19: (4,), 20: (6,)},
}


def review_reasons(text: str, outcomes: list[dict]) -> list[str]:
    """Why a proof-reader should look at this standard first."""
    out = []
    if len(AR_LETTERS.findall(text)) < 6:
        out.append("statement not extracted")
    if len(text) > 300 or any(len(o["text_ar"]) > 500 for o in outcomes):
        out.append("very long text: columns may have merged")
    if re.search(r"\d\s?\.\s?\d", text) or any(re.search(r"\d\.\d\.\d", o["text_ar"])
                                              for o in outcomes):
        out.append("a code number is left inside the text")
    if any(len(AR_LETTERS.findall(o["text_ar"])) < 6 for o in outcomes):
        out.append("an outcome is missing its text")
    if any(o["text_ar"][:1] in ")-(" for o in outcomes) or text[:1] in ")-(":
        out.append("text starts mid-sentence")
    return out


# ----------------------------------------------------------------------------------- main
def build(src: Path) -> dict:
    P = pages(src)
    raw_grades = {}
    for label, num, stream, a, b in GRADES:
        text = "\n".join(P[n] for n in range(a, b + 1))
        n_strands = len(STRANDS[band_of(num)])
        raw_grades[label] = parse_grade(text, n_strands)
    # Vocabulary from outcome text only (the cleaner column) for the letter repair.
    vocab: Counter[str] = Counter()
    for g in raw_grades.values():
        for row in g.values():
            for t in row["outcomes"].values():
                for w in t.split():
                    bare = re.sub(r"[^ء-ي]", "", strip_kashida_runs(w))
                    if bare:
                        vocab[bare] += 1
    fix = Repairer(vocab)
    by_grade: dict[str, list[dict]] = {}
    for label, num, stream, a, b in GRADES:
        band = band_of(num)
        rows = []
        for (t, s), row in raw_grades[label].items():
            code = f"AR.{label}.{t:02d}.{s:02d}"
            outcomes = [{"code": f"{code}.{o:02d}", "number": o,
                         "text_ar": tidy(fix.text(txt))}
                        for o, txt in sorted(row["outcomes"].items())]
            text = tidy(fix.text(row["text"]))
            review = review_reasons(text, outcomes)
            if not AR_LETTERS.search(text):
                text = f"[لم يُستخرج نص المعيار آليًا؛ انظر الوثيقة ص {a}-{b}]"
            rows.append({
                "code": code, "grade": num, "stream": stream, "band": band,
                "strand": t, "number": s, "text_ar": text, "text_en": None,
                "competencies": sorted(row["competencies"]), "outcomes": outcomes,
                "source_pages": [a, b], "review": review,
            })
        weights(rows, band)
        by_grade[label] = rows
    links = prerequisites(by_grade)
    standards = [r for rows in by_grade.values() for r in rows]
    body = {
        "framework": {
            "code": "qa-arabic-moehe-2018", "subject": "arabic",
            "title_ar": "معايير المناهج التعليمية لدولة قطر: اللغة العربية (2018)",
            "title_en": "Qatar curriculum standards: Arabic language, KG to Grade 12 (2018)",
            "version": "2018", "track": "native",
            "text_status": "machine_extracted",
            "domain_weights": DOMAIN_WEIGHTS,
        },
        "domains": [{"code": c, "name_ar": a, "name_en": e} for c, a, e in DOMAINS],
        "strands": [{"band": band, "number": n, "domain": d, "name_ar": a, "name_en": e}
                    for band, rows in STRANDS.items() for n, d, a, e, _ in rows],
        "competencies": [{"code": c, "name_ar": a, "name_en": e} for c, a, e in COMPETENCIES],
        "standards": standards,
        "prerequisites": [{**link, "provenance": "unofficial_mapping"} for link in links],
    }
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    return {
        "provenance": "official",
        "source": {
            "publisher": "Ministry of Education and Higher Education, Qatar",
            "title": "معايير المناهج التعليمية لدولة قطر: اللغة العربية، من صف الروضة حتى "
                     "الصف الثاني عشر",
            "year": 2018, "url": SOURCE_URL, "pages": "82-334",
            "text_copy_sha256": digest,
            "notes": "Text extracted from the PDF by tools/extract_moehe_arabic_2018.py. "
                     "Wording must be proof-read against the PDF before it is shown as "
                     "official. Per-standard weights and prerequisite links are Rasikh's "
                     "derivations (unofficial_mapping).",
        },
        **body,
        "_report": {"letter_fixes": len(fix.fixed), "unknown_words": len(fix.unknown),
                    "top_fixes": [f"{a}->{b}" for (a, b), _ in fix.fixed.most_common(40)]},
    }


def main() -> None:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    data = build(src)
    report = data.pop("_report")
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    n_out = sum(len(s["outcomes"]) for s in data["standards"])
    print(f"{len(data['standards'])} standards, {n_out} outcomes, "
          f"{len(data['prerequisites'])} prerequisite links -> {out}")
    flagged = [s["code"] for s in data["standards"] if s["review"]]
    print(f"{len(flagged)} standards flagged for proof-reading first")
    print("repair:", report)


if __name__ == "__main__":
    main()
