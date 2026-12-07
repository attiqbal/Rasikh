"""Extract the 2018 MoEHE science KG-12 standards into a Rasikh standards file.

Input: the English text copy in the project's Qatar education library ("Qatar Science
Curriculum, Kindergarten to Grade 12, revised in 2018", MoEHE, hosted by ABEGS). Output:
content/standards/qa-science-moehe-2018.json.

    python -I content/standards/tools/extract_moehe_science_2018.py SOURCE.md OUT.json

The document codes every standard and outcome: B0K01 is biology, kindergarten, standard 1;
C0902.3 is chemistry, grade 9, standard 2, outcome 3; GP1104 is general science (physics),
grade 11, standard 4. Grades 11A and 12A are the scientific track; general science is the
humanities track, stored as the `literary` stream that the Arabic file also uses. Rasikh codes
put `SC.` in front of the document's code.

What is official and what is not:
- Codes, standard statements, outcomes and topics are from the document. The wording is
  machine-extracted from a PDF-to-text copy (`text_status: machine_extracted`): proof-read it
  against the PDF before quoting it as official. Rows with `review` reasons come first.
- Competencies come from the tags on the learning experiences that cite each outcome (IR, C,
  CT, CP, PS). CT (critical and creative thinking) maps to both shared thinking tags.
- `framework.domain_weights` is the document's recommended curriculum time (official).
  Per-standard weights and prerequisite links are Rasikh's derivations (unofficial_mapping).
"""

import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import moehe_common as mc  # noqa: E402

SOURCE_URL = ("https://cdn-files.abegs.org/abegs-marsad-prod/uploads/"
              "8b3cc474-9247-4f58-a9f5-08611e79dda3.pdf")

DOMAINS = [
    ("biology", "الأحياء", "Biology"),
    ("chemistry", "الكيمياء", "Chemistry"),
    ("physics", "الفيزياء", "Physics"),
    ("general_science", "العلوم العامة", "General science"),
]
PREFIX_DOMAIN = {"B": "biology", "C": "chemistry", "P": "physics", "GB": "general_science",
                 "GC": "general_science", "GP": "general_science"}
TAGS = {"IR": ["inquiry_research"], "C": ["communication"],
        "CT": ["critical_thinking", "creative_thinking"], "CP": ["cooperation"],
        "PS": ["problem_solving"]}

CODE = r"(?P<prefix>G[BCP]|[BCP])(?P<grade>0K|\d{2})(?P<num>\d{2,3})"
STD = re.compile(rf"^\s*{CODE}\s*:?\s+(?P<text>\S.*)$")
# Outcomes: the source sometimes prints "C1104 .1" and once "L0304.1" for B0304.1.
OUT = re.compile(r"^\s*(?P<prefix>G[BCP]|[BCPL])(?P<grade>0K|\d{2})(?P<num>\d{2,3})\s?\."
                 r"(?P<o>\d+)\s*:?\s*(?P<text>.*)$")
TAG_END = re.compile(r"\b((?:IR|CT|CP|PS|C)(?:\s*[;,]\s*(?:IR|CT|CP|PS|C))*)\s*\.?\s*$")
EXPERIENCES = re.compile(r"^\s*(LO|LO references.*|Learning Experiences?.*|Possible teaching order"
                         r"|All students should be provided.*)\s*$")
SECTION = re.compile(r"^\s*Grade (K|\d{1,2})A?\s*$")
FURNITURE = re.compile(r"^\s*(Students should be able to:?|Standards?|Learning Outcomes)\s*$")
START = "CONTENT STANDARDS BY GRADE"
END_MARK = "Annexes"


def grade_of(g: str) -> int:
    return 0 if g == "0K" else int(g)


def parse(lines: list[str]) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    start = next(i for i, ln in enumerate(lines) if ln.strip() == START)
    standards: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    strands: list[tuple[str, str]] = []
    mode, topic, last_text = "none", None, ""
    lo_ref: dict[str, Any] | None = None
    current: dict[str, Any] | None = None  # the standard or outcome being read
    section_grade: int | None = None
    page = 50
    block: dict[str, dict[str, Any]] = {}  # codes declared in the current standards block
    for ln in lines[start:]:
        s = ln.strip()
        m = mc.PAGE_LINE.match(ln)
        if m:
            n = int(m.group(1))
            if page < n <= page + 4:
                page = n
            continue
        if not s:
            continue
        sec = SECTION.match(ln)
        if sec:
            section_grade = 0 if sec.group(1) == "K" else int(sec.group(1))
            continue
        if s == "Standards":
            mode, current, block = "std", None, {}
            topic = mc.clean(last_text) if last_text else topic
            continue
        if s == "Learning Outcomes":
            mode, current = "lo", None
            continue
        if EXPERIENCES.match(ln):
            mode, current, lo_ref = "exp", None, None
            continue
        if FURNITURE.match(ln):
            continue
        std = STD.match(ln) if not OUT.match(ln) else None
        if std and mode == "exp" and _code(std, section_grade)[0] not in standards:
            # A standard with no "Standards" heading before it (B1016): a new block.
            mode, block, topic = "std", {}, mc.clean(last_text) if last_text else topic
        if mode == "std":
            if std:
                code, review = _code(std, section_grade)
                if code in standards:
                    review.append(f"source repeats code {code}; Rasikh code {code}A")
                    code += "A"
                st = {"code": code, "domain": PREFIX_DOMAIN[std["prefix"]],
                      "grade": grade_of(std["grade"]), "topic": topic, "text": std["text"],
                      "outcomes": {}, "tags": [], "pages": [page, page], "review": review}
                order.append(code)
                standards[code] = st
                block[code.rstrip("A")] = st
                if (st["domain"], topic) not in strands:
                    strands.append((st["domain"], topic))
                current = st
            elif current is not None:
                current["text"] += " " + s
            continue
        if mode == "lo":
            m = OUT.match(ln)
            if m:
                code, review = _code(m, section_grade)
                st = block.get(code) or standards.get(code)
                if st is None:
                    current = None
                    continue
                o = int(m["o"])
                st["outcomes"][o] = {"text": m["text"], "review": review}
                st["pages"][1] = page
                current = st["outcomes"][o]
            elif current is not None:
                current["text"] += " " + s
            continue
        if mode == "exp":
            m = OUT.match(ln)
            if m:
                ref, _ = _code(m, section_grade)
                lo_ref = block.get(ref, standards.get(ref))
            t = TAG_END.search(s)
            if t and lo_ref is not None:
                for tag in re.split(r"\s*[;,]\s*", t.group(1)):
                    lo_ref["tags"].extend(TAGS[tag])
        last_text = s
    return [standards[c] for c in order], strands


def _code(m: re.Match[str], section_grade: int | None) -> tuple[str, list[str]]:
    """The document's code, with two known kinds of typo repaired and flagged."""
    prefix, g, num = m["prefix"], m["grade"], m["num"]
    review = []
    if prefix == "L":
        review.append(f"source prints L{g}{num} for B{g}{num}")
        prefix = "B"
    if len(num) == 3 and num.startswith("0"):  # C09007 -> C0907
        review.append(f"source prints {prefix}{g}{num}")
        num = num[1:]
    if (section_grade is not None and not prefix.startswith("G")
            and section_grade <= 10 and grade_of(g) != section_grade):
        review.append(f"source prints {prefix}{g}{num} in the grade {section_grade} section")
        g = "0K" if section_grade == 0 else f"{section_grade:02d}"
    return f"{prefix}{g}{num}", review


def build(src: Path) -> dict[str, Any]:
    rows, strand_keys = parse(mc.body_lines(src))
    strand_no = {k: i + 1 for i, k in enumerate(strand_keys)}
    standards = []
    for r in rows:
        prefix = re.match(r"G[BCP]|[BCP]", r["code"]).group(0)  # type: ignore[union-attr]
        stream = None
        if r["grade"] >= 11:
            stream = "literary" if prefix.startswith("G") else "scientific"
        text = mc.clean(r["text"])
        st: dict[str, Any] = {
            "code": f"SC.{r['code']}", "grade": r["grade"], "stream": stream, "band": "KG-12",
            "strand": strand_no[(r["domain"], r["topic"])], "number": int(r["code"].rstrip("A")[-2:]),
            "text_ar": None, "text_en": text,
            "competencies": mc.competency_list(r["tags"]), "outcomes": [],
            "source_pages": r["pages"], "review": list(dict.fromkeys(r["review"])),
            "weight": None}
        mc.flag_text(st, text, "standard")
        for n in sorted(r["outcomes"]):
            o = r["outcomes"][n]
            otext = mc.clean(o["text"])
            st["outcomes"].append({"code": f"SC.{r['code']}.{n}", "number": n,
                                   "text_ar": None, "text_en": otext})
            st["review"].extend(o["review"])
            mc.flag_text(st, otext, f"outcome {n}")
        if not st["outcomes"]:
            st["review"].append("no learning outcomes found")
        st["review"] = list(dict.fromkeys(st["review"]))
        st["_key"] = st["strand"]
        standards.append(st)
    mc.equal_weights(standards)
    links = mc.previous_grade_links(standards, "_key", "same-topic-previous-grade-v1")  # gitleaks:allow
    for s in standards:
        del s["_key"]
    return {
        "provenance": "official",
        "source": {
            "publisher": "Ministry of Education and Higher Education, Qatar",
            "title": "Qatar Science Curriculum, Kindergarten to Grade 12 (revised in 2018)",
            "year": 2018, "url": SOURCE_URL, "pages": "50-",
            "text_copy_sha256": mc.sha256_text(src),
            "notes": "Text extracted by tools/extract_moehe_science_2018.py from the English "
                     "text copy. Proof-read against the PDF before showing as official. "
                     "Per-standard weights and prerequisite links are Rasikh's derivations "
                     "(unofficial_mapping). An Arabic edition exists in the library and is not "
                     "loaded yet."},
        "framework": {
            "code": "qa-science-moehe-2018", "subject": "science",
            "title_ar": "منهج العلوم لدولة قطر من الروضة حتى الصف الثاني عشر (2018)",
            "title_en": "Qatar science curriculum standards, KG to Grade 12 (2018)",
            "version": "2018", "track": None, "text_status": "machine_extracted",
            "language": "en",
            # Recommended curriculum time, % of the timetable (official, section 5).
            "domain_weights": {
                "KG": {"science": 9}, "1-6": {"science": 9}, "7-9": {"science": 11},
                "10": {"biology": 9, "chemistry": 9, "physics": 9},
                "11-12 scientific": {"biology": 12, "chemistry": 12, "physics": 12,
                                     "elective": 6},
                "11-12 humanities": {"general_science": 9}}},
        "domains": [{"code": c, "name_ar": ar, "name_en": en} for c, ar, en in DOMAINS],
        "strands": [{"band": "KG-12", "number": strand_no[k], "domain": k[0], "name_ar": None,
                     "name_en": k[1]} for k in strand_keys],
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
    print(f"{len(st)} standards, {sum(len(s['outcomes']) for s in st)} outcomes, "
          f"{len(data['strands'])} topics, {sum(1 for s in st if s['review'])} to review")


if __name__ == "__main__":
    main()
