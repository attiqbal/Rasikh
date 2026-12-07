"""Extract the 2018 MoEHE English language KG-12 standards into a Rasikh standards file.

Input: the English text copy in the project's Qatar education library ("Curriculum Standards
for the State of Qatar: English Language, Grades KG to 12", MoEHE 2018, hosted by ABEGS).
Output: content/standards/qa-english-moehe-2018.json.

    python -I content/standards/tools/extract_moehe_english_2018.py SOURCE.md OUT.json

The document gives each grade the same grid of codes: L1.1 is Listening, communication focus
L1 (main ideas), standard 1. Codes repeat every grade with a harder statement, and some cells
say "No learning standard at this grade" (left out here). Kindergarten and Grade 1 also have
emergent reading (ER1) and writing (EW1) standards. Rasikh codes are
EN.<KG|G01..G12>.<code>, e.g. EN.G05.R2.3. The English standards have no outcomes below the
standard; the document's examples are teaching ideas and are not loaded.

What is official and what is not:
- Codes, statements, communication-focus strands and each standard's main QNCF competency come
  from section 7 (one table per grade). The wording is machine-extracted from narrow table
  columns (`text_status: machine_extracted`): proof-read before quoting as official. A
  competency is assigned only when a table's competency list lines up with its standards.
- CEFR levels per grade (section 2) are official and stored in `framework.domain_weights`
  under `cefr` for reference; the document gives no skill weights.
- Per-standard weights (equal within a grade) and prerequisite links (same code, previous
  grade) are Rasikh's derivations (unofficial_mapping).
"""

import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import moehe_common as mc  # noqa: E402

SOURCE_URL = ("https://cdn-files.abegs.org/abegs-marsad-prod/uploads/"
              "e6ad4393-a0fa-4b0c-8bfb-f7f530c76a4b.pdf")

DOMAINS = [
    ("listening", "الاستماع", "Listening"),
    ("speaking", "التحدث", "Speaking"),
    ("reading", "القراءة", "Reading"),
    ("writing", "الكتابة", "Writing"),
]
DOMAIN_OF = {"L": "listening", "S": "speaking", "R": "reading", "W": "writing",
             "ER": "reading", "EW": "writing"}
# Communication focus (strand) names, from the grade tables.
STRANDS = [
    ("L1", "Listening and responding appropriately to main ideas"),
    ("L2", "Listening and responding appropriately to details"),
    ("L3", "Using appropriate strategies to understand meaning"),
    ("S1", "Communicating personal information appropriately"),
    ("S2", "Communicating general information appropriately"),
    ("S3", "Developing appropriate speaking strategies"),
    ("S4", "Using appropriate register"),
    ("S5", "Communicating appropriately to a small or large audience"),
    ("R1", "Reading and responding appropriately to main ideas"),
    ("R2", "Reading and responding appropriately to details"),
    ("R3", "Reading and responding appropriately to sounds and letters"),
    ("R4", "Developing appropriate reading strategies"),
    ("R5", "Showing interest in reading"),
    ("ER1", "Showing emergent reading behaviour"),
    ("W1", "Communicating information appropriately"),
    ("W2", "Organising, spelling and punctuating written work appropriately"),
    ("W3", "Developing appropriate writing strategies"),
    ("W4", "Using appropriate register"),
    ("EW1", "Showing emergent writing behaviour"),
]
STRAND_NO = {c: i + 1 for i, (c, _) in enumerate(STRANDS)}
COMPETENCY_NAMES = {
    "communication": ["communication"], "literacy": ["linguistic"],
    "numeracy": ["numeracy"], "cooperation and participation": ["cooperation"],
    "creative and critical thinking": ["creative_thinking", "critical_thinking"],
    "critical and creative thinking": ["critical_thinking", "creative_thinking"],
    "inquiry and research": ["inquiry_research"], "problem solving": ["problem_solving"],
}
# CEFR level targeted by the end of each grade (section 2 of the document).
CEFR = {"KG": "pre-A1 (no CEFR level)", "G01": "pre-A1 (no CEFR level)", "G02": "pre-A1",
        "G03": "pre-A1", "G04": "A1 Low", "G05": "A1 Mid", "G06": "A1 High",
        "G07": "A2 Low", "G08": "A2 Mid", "G09": "A2 High", "G10": "B1 Low",
        "G11": "B1 Mid", "G12": "B2 Low-Mid"}

CODE = re.compile(r"^\s*(?P<s>E?[LSRW])\s?(?P<f>\d)\.(?P<n>\d+)\s*(?P<rest>.*)$")
CATEGORY = re.compile(r"^\s*E?[LSRW]\s?\d\s*$")
SECTION = re.compile(r"^7\.(\d+)\s+Curriculum standards for (Kindergarten|Grade \d+)")
STOP = re.compile(r"^\s*(English Language Curriculum Standards.*|Learning|standard.*|Example.*"
                  r"|Main QNCF.*|competency|Communication\s*focus|focus|Grade \d+|Kindergarten"
                  r"|e\.g\..*|E\.g\..*|See .*)\s*$")
NO_STANDARD = "no learning standard"
GRID = "8. Qatar curriculum standards grid"
MAX_COLUMN = 34  # standard statements sit in a narrow column; longer lines are other cells


def grade_label(g: int) -> str:
    return "KG" if g == 0 else f"G{g:02d}"


class CompetencyRun:
    """Reads a run of competency names that a table prints after its standards, which can
    wrap over lines ("Cooperation / and / participation")."""

    def __init__(self) -> None:
        self.buf = ""
        self.names: list[str] = []

    def feed(self, line: str) -> bool:
        cand = (self.buf + " " + line.strip()).strip().lower()
        cand = re.sub(r"[\s-]+", " ", cand)
        if cand in COMPETENCY_NAMES:
            self.names.append(cand)
            self.buf = ""
            return True
        if any(n.startswith(cand) for n in COMPETENCY_NAMES):
            self.buf = cand
            return True
        return False


def parse(lines: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    grade: int | None = None
    current: dict[str, Any] | None = None
    pending: list[dict[str, Any]] = []  # standards waiting for their competency list
    run: CompetencyRun | None = None

    def finish() -> None:
        """The statement being read is complete: it now waits for its competency."""
        nonlocal current
        if current is not None and not current["text"].strip().lower().startswith("no learn"):
            pending.append(current)
        current = None

    def close_run() -> None:
        nonlocal run, pending
        if run is None:
            return
        if run.names and len(run.names) == len(pending):
            for st, name in zip(pending, run.names, strict=True):
                st["competencies"] = list(COMPETENCY_NAMES[name])
            pending = []
        elif run.names:
            for st in pending:
                st["review"].append("competency not matched (table did not line up)")
            pending = []
        run = None

    for ln in lines:
        if ln.strip().startswith(GRID):
            break
        sec = SECTION.match(ln.strip())
        if sec:
            finish()
            close_run()
            grade = int(sec.group(1))
            current, pending = None, []
            continue
        if grade is None:
            continue
        s = ln.strip()
        if not s or mc.PAGE_LINE.match(ln):
            continue
        m = CODE.match(ln)
        if m and (not m["rest"] or m["rest"][:1].isupper()):
            finish()
            close_run()
            code = f"{m['s']}{m['f']}.{m['n']}"
            key = f"{grade_label(grade)}.{code}"
            if key in seen:
                current = None  # a repeat of the same cell (continued table): skip it
                continue
            seen.add(key)
            current = {"grade": grade, "code": code, "strand": f"{m['s']}{m['f']}",
                       "text": m["rest"], "competencies": [], "review": []}
            out.append(current)
            continue
        if CATEGORY.match(ln):
            finish()
            close_run()
            continue
        if current is not None and not STOP.match(ln) and len(s) <= MAX_COLUMN \
                and not _starts_competency(s):
            current["text"] += " " + s
            continue
        finish()
        if run is not None and s.lower() == "focus" and run.names[-1:] == ["communication"]:
            run.names.pop()  # "Communication focus" is the table's column heading
            close_run()
            continue
        if run is None:
            run = CompetencyRun()
        if not run.feed(s):
            close_run()
    close_run()
    return [r for r in out if not mc.clean(r["text"]).lower().startswith("no learning")]


def _starts_competency(line: str) -> bool:
    """Competency names start with a capital; statement lines that wrap rarely do."""
    low = line.strip().lower()
    return line[:1].isupper() and any(n.startswith(low) or low.startswith(n)
                                       for n in COMPETENCY_NAMES)


def build(src: Path) -> dict[str, Any]:
    rows = parse(mc.body_lines(src))
    standards = []
    for r in rows:
        label = grade_label(r["grade"])
        text = mc.clean(r["text"].replace("*", ""))
        st: dict[str, Any] = {
            "code": f"EN.{label}.{r['code']}", "grade": r["grade"], "stream": None,
            "band": "KG-12", "strand": STRAND_NO[r["strand"]],
            "number": int(r["code"].split(".")[1]), "text_ar": None, "text_en": text,
            "competencies": mc.competency_list(r["competencies"]), "outcomes": [],
            "source_pages": None, "review": list(r["review"]), "weight": None,
            "_key": r["code"]}
        if not text.lower().startswith("can "):
            st["review"].append("statement does not start with 'Can'")
        mc.flag_text(st, text, "standard")
        st["review"] = list(dict.fromkeys(st["review"]))
        standards.append(st)
    mc.equal_weights(standards)
    links = mc.previous_grade_links(standards, "_key", "same-code-previous-grade-v1", limit=1)  # gitleaks:allow
    for s in standards:
        del s["_key"]
    return {
        "provenance": "official",
        "source": {
            "publisher": "Ministry of Education and Higher Education, Qatar",
            "title": "Curriculum Standards for the State of Qatar: English Language, "
                     "Grades KG to 12 (2018)",
            "year": 2018, "url": SOURCE_URL, "pages": "section 7",
            "text_copy_sha256": mc.sha256_text(src),
            "notes": "Text extracted by tools/extract_moehe_english_2018.py. Proof-read against "
                     "the PDF before showing as official. Per-standard weights and prerequisite "
                     "links are Rasikh's derivations (unofficial_mapping)."},
        "framework": {
            "code": "qa-english-moehe-2018", "subject": "english",
            "title_ar": "معايير المناهج التعليمية لدولة قطر: اللغة الإنجليزية (2018)",
            "title_en": "Qatar curriculum standards: English language, KG to Grade 12 (2018)",
            "version": "2018", "track": "additional", "text_status": "machine_extracted",
            "language": "en", "domain_weights": {"cefr": CEFR}},
        "domains": [{"code": c, "name_ar": ar, "name_en": en} for c, ar, en in DOMAINS],
        "strands": [{"band": "KG-12", "number": STRAND_NO[c],
                     "domain": DOMAIN_OF[re.sub(r"\d", "", c)], "name_ar": None, "name_en": n}
                    for c, n in STRANDS],
        "competencies": [{"code": c, "name_ar": ar, "name_en": en}
                         for c, ar, en in mc.COMPETENCIES],
        "standards": standards,
        "prerequisites": links,
    }


def main() -> None:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    data = build(src)
    mc.write(out, data)
    st = data["standards"]
    print(f"{len(st)} standards, {sum(1 for s in st if s['competencies'])} with a competency, "
          f"{sum(1 for s in st if s['review'])} to review")


if __name__ == "__main__":
    main()
