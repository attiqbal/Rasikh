"""Extract the 2018 MoEHE mathematics KG-12 content standards into a Rasikh standards file.

Input: the Arabic text copy in the project's Qatar education library ("معايير المناهج التعليمية
لدولة قطر: الرياضيات من الروضة حتى الصف الثاني عشر", MoEHE 2018, hosted by ABEGS). Output:
content/standards/qa-maths-moehe-2018.json.

    python -I content/standards/tools/extract_moehe_maths_2018.py SOURCE.md OUT.json

Section 9 ("معايير المحتوى حسب الصف") gives each grade its topics, numbered from 1, and each
topic its standards ("1.3" is topic 1, standard 3). Rasikh codes are
MA.<grade>.<topic>.<standard>, e.g. MA.G05.01.03, with grades KG, G01..G10, and for grades 11
and 12 G11L (humanities, "الآداب والإنسانيات"), G12L (foundation level, "المستوى التأسيسي"),
G11S and G12S (advanced level, "المستوى المتقدم"). Learning experiences (a), (b)... are teaching
ideas and are not loaded. The thinking and problem-solving standards (section 5) are not loaded
yet: they are process standards across grades, not per-grade content.

What is official and what is not:
- Grades, domains, topics, codes and standard statements are from the document. The PDF's
  right-to-left text comes out of the text copy with numbers and some words out of order, so
  the wording is `machine_extracted` and every statement that contains a number is flagged for
  proof-reading against the PDF.
- Domain weights per grade band (section 7) are official: `framework.domain_weights`.
- Per-standard weights (the domain's official weight split equally between its standards in a
  grade) and prerequisite links (same topic title, nearest earlier grade) are Rasikh's
  derivations (unofficial_mapping).

The published file was corrected against the PDF on 23 December 2026. Running this over it
would undo the corrections: write to another path and compare.
"""

import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import moehe_common as mc  # noqa: E402

SOURCE_URL = ("https://cdn-files.abegs.org/abegs-marsad-prod/uploads/"
              "c7a1839c-fd4e-401c-87dd-d6f3baac8cd5.pdf")

DOMAINS = [
    ("number_algebra", "الحساب والجبر", "Number and algebra"),
    ("geometry_measurement", "الهندسة والقياسات", "Geometry and measurement"),
    ("data_statistics", "معالجة البيانات والإحصاء والاحتمال",
     "Data handling, statistics and probability"),
]
DOMAIN_PREFIXES = [("الحساب والجبر", "number_algebra"), ("الهندسة والقياس", "geometry_measurement"),
                   ("معالجة البيانات", "data_statistics"), ("مُعالجة البيانات", "data_statistics"),
                   ("الإحصاء والاحتمال", "data_statistics")]
# Grade headings in section 9 -> (label, grade, stream)
GRADES = [
    ("الروضة", ("KG", 0, None)), ("الصف الأول", ("G01", 1, None)),
    ("الصف الثاني عشر (المستوى", ("G12L", 12, "literary")),
    ("شي)", ("G12L", 12, "literary")),  # the text copy garbles "(المستوى التأسيسي)"
    ("الصف الثاني عشر (المتقدم", ("G12S", 12, "scientific")),
    ("الصف الحادي عشر (الآداب", ("G11L", 11, "literary")),
    ("الصف الحادي عشر (المستوى المتقدم", ("G11S", 11, "scientific")),
    ("الصف الثاني", ("G02", 2, None)), ("الصف الثالث", ("G03", 3, None)),
    ("الصف الرابع", ("G04", 4, None)), ("الصف الخامس", ("G05", 5, None)),
    ("الصف السادس", ("G06", 6, None)), ("الصف السابع", ("G07", 7, None)),
    ("الصف الثامن", ("G08", 8, None)), ("الصف التاسع", ("G09", 9, None)),
    ("الصف العاشر", ("G10", 10, None)),
]
# Section 7: share of teaching time per domain (%), official.
DOMAIN_WEIGHTS = {
    "KG": {"number_algebra": 53, "geometry_measurement": 35, "data_statistics": 12},
    "1-3": {"number_algebra": 51, "geometry_measurement": 36, "data_statistics": 13},
    "4-6": {"number_algebra": 72, "geometry_measurement": 21, "data_statistics": 7},
    "7-9": {"number_algebra": 53, "geometry_measurement": 33, "data_statistics": 14},
}

HEADER = "معايير الرياضيات"
STD = re.compile(r"^(?P<text>.*?)\s*(?P<t>\d{1,2})\.(?P<n>\d{1,2})\s*$")
STD_START = re.compile(r"^\s*(?P<t>\d{1,2})\.(?P<n>\d{1,2})\s+(?P<text>\D.*)$")
TOPIC = re.compile(r"^\s*(?P<pre>[\d\s]*?)\s*[-.]\s*(?P<title>[^\d\s].*?)\s*(?P<n>\d{1,2})\s*$")
EXPERIENCES = "تزويد الطلاب"
FURNITURE = re.compile(r"^\s*(وزارة التربية.*|\)\d+\(|المعاييرخبرات.*|في نهاية .*)\s*$")
TATWEEL = "ـ"


def _fix(line: str) -> str:
    s = line.replace(TATWEEL, "").replace("�", "").replace("\t", " ").strip()
    if s.startswith((".", ":", "،")):  # right-to-left: the full stop belongs at the end
        s = s[1:].strip() + s[0]
    return s


def _domain(line: str) -> str | None:
    s = line.strip()
    if len(s) > 45:
        return None
    for prefix, code in DOMAIN_PREFIXES:
        if s.startswith(prefix):
            return code
    return None


def parse(lines: list[str]) -> list[dict[str, Any]]:
    start = next(i for i, ln in enumerate(lines) if ln.strip() == HEADER and
                 lines[i + 1].strip() == "الروضة")
    end = max(i for i, ln in enumerate(lines) if ln.strip() == "الملحقات")
    out: list[dict[str, Any]] = []
    grade: tuple[str, int, str | None] | None = None
    domain, topic, topic_no = "number_algebra", "", 0
    current: dict[str, Any] | None = None
    reading = False  # inside a topic's standards (before its learning experiences)
    prev = ""
    for ln in lines[start:end]:
        s = ln.strip()
        if not s:
            continue
        if prev == HEADER:
            for head, g in GRADES:
                if s.startswith(head):
                    grade, current, reading = g, None, False
                    break
            prev = s
            continue
        prev = s
        if s == HEADER or FURNITURE.match(s) or grade is None:
            continue
        d = _domain(s)
        if d:
            domain, current, reading = d, None, False
            continue
        ends = EXPERIENCES in s
        if ends:  # "... 4.1تزويد الطلاب ...": a standard and the experiences on one line
            s = s.split(EXPERIENCES)[0].strip()
            if not s:
                current, reading = None, False
                continue
        m = STD.match(s) or STD_START.match(s)
        if m and (reading or int(m["t"]) == topic_no) and not s.startswith(")"):
            if int(m["t"]) != topic_no:
                continue
            current = {"label": grade[0], "grade": grade[1], "stream": grade[2],
                       "domain": domain, "topic": topic, "topic_no": topic_no,
                       "number": int(m["n"]), "text": _fix(m["text"]), "review": []}
            out.append(current)
            reading = not ends
            if ends:
                current = None
            continue
        t = TOPIC.match(s)
        if t and len(s) < 90 and not s.startswith(")"):
            title = t["title"].strip(" .-")
            if t["pre"].strip():
                title = f"{title} {t['pre'].strip()}"
            topic, topic_no, current, reading = title, int(t["n"]), None, True
            continue
        if current is not None and reading and not s.startswith(")"):
            current["text"] += " " + _fix(s)
        if ends:
            current, reading = None, False
    return out


def build(src: Path) -> dict[str, Any]:
    rows = parse(mc.body_lines(src))
    seen: set[str] = set()
    strands: dict[tuple[str, int], dict[str, Any]] = {}
    standards = []
    for r in rows:
        code = f"MA.{r['label']}.{r['topic_no']:02d}.{r['number']:02d}"
        text = mc.clean(r["text"])
        review = list(r["review"])
        if code in seen:
            continue  # a table continued on the next page repeats nothing new
        seen.add(code)
        if re.search(r"\d", text):
            review.append("contains numbers: check their order against the PDF")
        strands.setdefault((r["label"], r["topic_no"]), {
            "band": r["label"], "number": r["topic_no"], "domain": r["domain"],
            "name_ar": r["topic"], "name_en": None})
        st: dict[str, Any] = {
            "code": code, "grade": r["grade"], "stream": r["stream"], "band": r["label"],
            "strand": r["topic_no"], "number": r["number"], "text_ar": text, "text_en": None,
            "competencies": [], "outcomes": [], "source_pages": None, "review": review,
            "weight": None, "_domain": r["domain"], "_key": _topic_key(r["topic"])}
        mc.flag_text(st, text, "standard")
        st["review"] = list(dict.fromkeys(st["review"]))
        standards.append(st)
    _weights(standards)
    links = mc.previous_grade_links(standards, "_key", "same-topic-previous-grade-v1")  # gitleaks:allow
    for s in standards:
        del s["_domain"], s["_key"]
    return {
        "provenance": "official",
        "source": {
            "publisher": "Ministry of Education and Higher Education, Qatar",
            "title": "معايير المناهج التعليمية لدولة قطر: الرياضيات من الروضة حتى الصف الثاني عشر",
            "year": 2018, "url": SOURCE_URL, "pages": "62-150",
            "text_copy_sha256": mc.sha256_text(src),
            "notes": "Text extracted by tools/extract_moehe_maths_2018.py from the Arabic text "
                     "copy. Numbers and some words come out of order (right-to-left PDF): "
                     "proof-read against the PDF before showing as official. Per-standard "
                     "weights and prerequisite links are Rasikh's derivations "
                     "(unofficial_mapping). Thinking and problem-solving standards not loaded."},
        "framework": {
            "code": "qa-maths-moehe-2018", "subject": "maths",
            "title_ar": "معايير المناهج التعليمية لدولة قطر: الرياضيات (2018)",
            "title_en": "Qatar curriculum standards: mathematics, KG to Grade 12 (2018)",
            "version": "2018", "track": None, "text_status": "machine_extracted",
            "language": "ar", "domain_weights": DOMAIN_WEIGHTS},
        "domains": [{"code": c, "name_ar": ar, "name_en": en} for c, ar, en in DOMAINS],
        "strands": sorted(strands.values(), key=lambda s: (s["band"], s["number"])),
        "competencies": [{"code": c, "name_ar": ar, "name_en": en}
                         for c, ar, en in mc.COMPETENCIES],
        "standards": standards,
        "prerequisites": links,
    }


def _topic_key(title: str) -> str:
    """Topic titles repeat across grades with a different range ("حتى 100", "حتى 1000"):
    compare them without numbers."""
    return re.sub(r"\s+", " ", re.sub(r"[\d.،,:]", "", title)).strip()


def _weights(standards: list[dict[str, Any]]) -> None:
    band = {0: "KG", 1: "1-3", 2: "1-3", 3: "1-3", 4: "4-6", 5: "4-6", 6: "4-6", 7: "7-9",
            8: "7-9", 9: "7-9"}
    groups: dict[tuple[int, str | None], list[dict[str, Any]]] = defaultdict(list)
    for s in standards:
        groups[(s["grade"], s["stream"])].append(s)
    for (grade, _), rows in groups.items():
        table = DOMAIN_WEIGHTS.get(band.get(grade, ""))
        if table is None:  # grades 10-12: the document's table is not machine-readable here
            for s in rows:
                s["weight"] = round(1 / len(rows), 6)
            continue
        count: dict[str, int] = defaultdict(int)
        for s in rows:
            count[s["_domain"]] += 1
        raw = {s["code"]: table[s["_domain"]] / count[s["_domain"]] for s in rows}
        total = sum(raw.values())
        for s in rows:
            s["weight"] = round(raw[s["code"]] / total, 6)


def main() -> None:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    data = build(src)
    mc.write(out, data)
    st = data["standards"]
    print(f"{len(st)} standards, {len(data['strands'])} topics, "
          f"{sum(1 for s in st if s['review'])} to review")


if __name__ == "__main__":
    main()
