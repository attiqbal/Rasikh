"""Extract the 2018 MoEHE computing and information technology standards (grades 1-12).

Input: the English text copy in the project's Qatar education library ("Qatar Computing and
Information Technology Curriculum Standards", MoEHE 2018, hosted by ABEGS). Output:
content/standards/qa-computing-moehe-2018.json.

    python -I content/standards/tools/extract_moehe_computing_2018.py SOURCE.md OUT.json

The document codes every standard and outcome: G5.PC.DM.1 is grade 5, domain Productivity and
Collaboration, strand Data Management, standard 1; G5.PC.DM.1.2 is its second outcome. Grades 11
and 12 have common standards (G11) and track supplements (G11H humanities, G11S sciences); they
are stored with stream null, `literary`, `scientific` and `technical` (G11T, G12T). Rasikh codes put `CS.` in front.
There are no kindergarten standards.

What is official and what is not:
- Codes, standards, outcomes, domains and strands come from section 11 of the document. The
  wording is machine-extracted (`text_status: machine_extracted`): proof-read before quoting.
- Domain and strand weights per grade (section 7) are official: in `framework.domain_weights`.
  A standard's weight is its strand's official weight split equally between the strand's
  standards in that grade, normalised to 1 per grade and stream (unofficial_mapping).
- Prerequisite links (same strand and standard number, nearest earlier grade) are Rasikh's.
- The competency column of the tables is icons in the PDF and is empty in the text copy, so no
  competencies are loaded for computing yet.
"""

import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import moehe_common as mc  # noqa: E402

SOURCE_URL = ("https://cdn-files.abegs.org/abegs-marsad-prod/uploads/"
              "1d6e5f83-9a23-4d4e-b9e8-d2c626bb6d0f.pdf")

# (domain code, Arabic, English, [(strand code, English)]) from section 6 of the document.
DOMAINS = [
    ("CSN", "أنظمة الحاسوب والشبكات", "Computing Systems and Networks",
     [("OS", "Operating Systems"), ("CH", "Computer Hardware"), ("NE", "Networks")]),
    ("PS", "حل المشكلات واتخاذ القرار", "Problem Solving and Decision Making",
     [("CT", "Computational Thinking"), ("PR", "Programming and Robotics"),
      ("DA", "Data Analysis and Modelling")]),
    ("PC", "الإنتاجية والتعاون", "Productivity and Collaboration",
     [("DM", "Data Management"), ("PCT", "Productivity and Creativity Tools"),
      ("CCT", "Collaboration and Communication Tools")]),
    ("RI", "البحث والابتكار", "Research and Innovation",
     [("RM", "Research Methodologies"), ("EN", "Entrepreneurship"),
      ("ET", "Applied and Emerging Technologies")]),
    ("TS", "التكنولوجيا والمجتمع", "Technology and Society",
     [("DC", "Digital Citizenship and Ethics"), ("ES", "e-Safety and Health"),
      ("SE", "Social and Environmental Impacts")]),
]
STRAND_DOMAIN = {s: d for d, _, _, ss in DOMAINS for s, _ in ss}
STRAND_NO = {s: i + 1 for i, s in enumerate(s for _, _, _, ss in DOMAINS for s, _ in ss)}

CODE = re.compile(r"\bG(?P<g>1[0-2]|[1-9])(?P<t>[HST]?)\.(?P<d>[A-Z]{2,3})\.(?P<s>[A-Z]{2,3})"
                  r"\.(?P<n>\d+)(?:\.(?P<o>\d+))?\b")
FURNITURE = re.compile(r"^\s*(\d{1,3}|Grade \d{1,2}\b.*|Domain Strand Standard Learning Outcomes"
                       r".*|Computing and Information Technology\s*\d*|Standards|and Learning"
                       r"|Outcomes\.\.\.)\s*$")
NAME_WORDS = {w.lower() for _, _, en, ss in DOMAINS for w in en.split()} | {
    w.lower() for _, _, _, ss in DOMAINS for _, en in ss for w in en.split()} | {"&", "and"}
START = "11. Standards and Learning Outcomes According to"
END = "12. Terminology"

# Section 7 tables: strand weights (%) per grade column.
COLUMNS = ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10", "G11H", "G11S",
           "G11T", "G12H", "G12S", "G12T"]


def _is_name_line(s: str) -> bool:
    words = s.replace(",", " ").lower().split()
    return bool(words) and all(w in NAME_WORDS for w in words)


def parse(lines: list[str]) -> list[dict[str, Any]]:
    start = max(i for i, ln in enumerate(lines) if ln.strip().startswith(START))
    end = next(i for i, ln in enumerate(lines) if ln.strip().startswith(END) and i > start)
    # Split the section into segments, each starting at a code.
    segs: list[tuple[re.Match[str], list[str]]] = []
    for ln in lines[start + 2:end]:
        if FURNITURE.match(ln) or not ln.strip():
            continue
        pos = 0
        for m in CODE.finditer(ln):
            if segs:
                segs[-1][1].append(ln[pos:m.start()])
            segs.append((m, []))
            pos = m.end()
        if segs:
            segs[-1][1].append(ln[pos:])
    rows: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    current: dict[str, Any] | None = None
    for m, parts in segs:
        parts = [p.strip() for p in parts if p.strip()]
        while parts and _is_name_line(parts[-1]):
            parts.pop()  # the next row's domain and strand names
        text = mc.clean(" ".join(parts))
        stem = f"G{m['g']}{m['t']}.{m['d']}.{m['s']}.{m['n']}"
        review = []
        if STRAND_DOMAIN.get(m["s"]) != m["d"]:
            review.append(f"source code {m.group(0)}: strand {m['s']} is not in domain {m['d']}")
        if m["o"] is None:
            if stem in rows:
                continue  # repeated in a later table (continued page): keep the first
            current = rows[stem] = {"m": m, "code": stem, "text": text, "outcomes": [],
                                    "review": review}
            order.append(stem)
        else:
            owner = rows.get(stem)
            if owner is None and current is not None:
                owner = current
                review.append(f"source prints outcome {m.group(0)} under {current['code']}")
            if owner is None:
                continue
            n = int(m["o"])
            if any(o["number"] == n for o in owner["outcomes"]):
                owner["review"].append(f"outcome {n} repeated in the source")
                continue
            owner["outcomes"].append({"number": n, "text": text})
            owner["review"].extend(review)
    return [rows[c] for c in order]


def strand_weights(lines: list[str]) -> dict[str, dict[str, float]]:
    """Official strand weights per grade column, from the three tables in section 7."""
    out: dict[str, dict[str, float]] = defaultdict(dict)
    cols: list[str] = []
    for ln in lines:
        s = ln.strip()
        head = s.split()
        if head and all(h in COLUMNS for h in head) and len(head) > 1:
            cols = head
            continue
        m = re.match(r"^([A-Z]{2,3}) ([A-Za-z&\- ]+?)((?: +\d+)+)$", ln.rstrip())
        if cols and m and m.group(1) in STRAND_NO:
            # A blank cell shows as an extra space: "4 3 3  4 4" has G11T and G12T blank.
            cells = m.group(3).split(" ")[1:]
            if len(cells) > len(cols) or "" not in cells[1:]:
                cells = [c for c in cells if c]
                cells = [""] * (len(cols) - len(cells)) + cells  # blanks lead: right-align
            cells += [""] * (len(cols) - len(cells))
            for c, v in zip(cols, cells, strict=True):
                if v:
                    out[c][m.group(1)] = float(v)
        if s.startswith("8. Computing and Information Technology Teaching Time"):
            break
    return out


def build(src: Path) -> dict[str, Any]:
    lines = mc.body_lines(src)
    rows = parse(lines)
    weights = strand_weights(lines)
    standards = []
    for r in rows:
        m = r["m"]
        grade, track = int(m["g"]), m["t"]
        stream = {"H": "literary", "S": "scientific", "T": "technical"}.get(track)
        st: dict[str, Any] = {
            "code": f"CS.{r['code']}", "grade": grade, "stream": stream, "band": "1-12",
            "strand": STRAND_NO[m["s"]], "number": int(m["n"]), "text_ar": None,
            "text_en": r["text"], "competencies": [], "outcomes": [], "source_pages": None,
            "review": list(r["review"]), "weight": None,
            "_col": f"G{grade}{track}" if grade >= 11 and track else f"G{grade}",
            "_strand": m["s"], "_key": f"{m['s']}.{m['n']}"}
        mc.flag_text(st, st["text_en"], "standard")
        for o in sorted(r["outcomes"], key=lambda o: o["number"]):
            st["outcomes"].append({"code": f"CS.{r['code']}.{o['number']}",
                                   "number": o["number"], "text_ar": None,
                                   "text_en": o["text"]})
            mc.flag_text(st, o["text"], f"outcome {o['number']}")
        if not st["outcomes"]:
            st["review"].append("no learning outcomes found")
        st["review"] = list(dict.fromkeys(st["review"]))
        standards.append(st)
    _weights(standards, weights)
    links = mc.previous_grade_links(standards, "_key", "same-strand-number-previous-grade-v1",  # gitleaks:allow
                                    limit=1)
    for s in standards:
        for k in ("_col", "_strand", "_key"):
            del s[k]
    return {
        "provenance": "official",
        "source": {
            "publisher": "Ministry of Education and Higher Education, Qatar",
            "title": "Qatar Computing and Information Technology Curriculum Standards, "
                     "Grades 1 to 12 (2018)",
            "year": 2018, "url": SOURCE_URL, "pages": "section 11",
            "text_copy_sha256": mc.sha256_text(src),
            "notes": "Text extracted by tools/extract_moehe_computing_2018.py. Proof-read "
                     "against the PDF before showing as official. Strand weights are official "
                     "(section 7); per-standard weights and prerequisite links are Rasikh's "
                     "derivations (unofficial_mapping)."},
        "framework": {
            "code": "qa-computing-moehe-2018", "subject": "computing",
            "title_ar": "معايير منهج الحوسبة وتكنولوجيا المعلومات لدولة قطر (2018)",
            "title_en": "Qatar computing and information technology standards, "
                        "Grades 1 to 12 (2018)",
            "version": "2018", "track": None, "text_status": "machine_extracted",
            "language": "en",
            "domain_weights": {c: weights[c] for c in COLUMNS if c in weights}},
        "domains": [{"code": d.lower(), "name_ar": ar, "name_en": en}
                    for d, ar, en, _ in DOMAINS],
        "strands": [{"band": "1-12", "number": STRAND_NO[s], "domain": d.lower(),
                     "name_ar": None, "name_en": en}
                    for d, _, _, ss in DOMAINS for s, en in ss],
        "competencies": [{"code": c, "name_ar": ar, "name_en": en}
                         for c, ar, en in mc.COMPETENCIES],
        "standards": standards,
        "prerequisites": links,
    }


def _weights(standards: list[dict[str, Any]], weights: dict[str, dict[str, float]]) -> None:
    """Strand weight split equally between its standards, normalised per grade and stream.
    Common grade 11-12 standards take the humanities column (they are in every track)."""
    groups: dict[tuple[int, str | None], list[dict[str, Any]]] = defaultdict(list)
    for s in standards:
        groups[(s["grade"], s["stream"])].append(s)
    for (grade, _stream), rows in groups.items():
        per_strand: dict[str, int] = defaultdict(int)
        for s in rows:
            per_strand[s["_strand"]] += 1
        raw = {}
        for s in rows:
            col = s["_col"] if s["_col"] in weights else f"G{grade}H"
            w = weights.get(col, {}).get(s["_strand"])
            raw[s["code"]] = (w or 0.0) / per_strand[s["_strand"]]
        total = sum(raw.values())
        for s in rows:
            s["weight"] = round(raw[s["code"]] / total, 6) if total else None


def main() -> None:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    data = build(src)
    mc.write(out, data)
    st = data["standards"]
    print(f"{len(st)} standards, {sum(len(s['outcomes']) for s in st)} outcomes, "
          f"{sum(1 for s in st if s['review'])} to review")


if __name__ == "__main__":
    main()
