"""Extract Qatar Islamic education standards (SEC 2012, KG-12) from the UNESDOC text copy."""
import json, re, sys, hashlib, unicodedata

src, out = sys.argv[1], sys.argv[2]
raw = open(src, encoding="utf-8").read()
t = unicodedata.normalize("NFKC", raw)
pages = re.split(r"\n(?=\d{1,3} +الم[عع]ايير الوطنية)", t)
assert len(pages) == 393, len(pages)

DOMAINS = [
    ("quran", "القرآن الكريم وعلومه", "The Holy Quran and its sciences"),
    ("hadith", "الحديث الشريف", "Prophetic hadith"),
    ("aqeedah", "العقيدة الإسلامية", "Islamic creed"),
    ("fiqh", "الفقه الإسلامي وأصوله", "Islamic jurisprudence and its principles"),
    ("seerah", "السيرة والبحوث الإسلامية", "Prophetic biography and Islamic studies"),
    ("adab", "الآداب والأخلاق الإسلامية", "Islamic manners and ethics"),
]
# domain section page ranges (1-based, from the contents page)
RANGES = {1: (186, 213), 2: (215, 260), 3: (262, 290), 4: (292, 329), 5: (331, 366), 6: (368, 393)}
ORD = [("الحادي عشر", 11), ("الثاني عشر", 12), ("العاشر", 10), ("التاسع", 9), ("الثامن", 8),
       ("السابع", 7), ("السادس", 6), ("الخامس", 5), ("الرابع", 4), ("الثالث", 3), ("الثاني", 2), ("الأول", 1)]

def grade_of(line):
    s = line.replace(" ", "")
    if len(s) > 22 or re.search(r"\d", s):
        return None
    if "الروضة" in s:
        return 0
    if "صف" not in s and "لص" not in s:
        return None
    for w, g in ORD:
        if w.replace(" ", "") in s:
            return g
    return None

def clean(x):
    x = re.sub(r"\s+", " ", x).strip()
    x = x.replace("ِّ", "ِّ").replace(" ِّ", "ِّ").replace(" َّ", "َّ")
    return x.strip(" .")

def fix_code(a, b, d):
    """Codes sometimes come out reversed (8.4 for 4.8). Domain digit must lead."""
    a, b = int(a), int(b)
    if a != d and b == d:
        a, b = b, a
    return a, b

def gcode(g):
    return "KG" if g == 0 else f"G{g:02d}"

def band(g):
    return "KG-3" if g <= 3 else ("4-6" if g <= 6 else "7-12")

std_re = re.compile(r"^(\d)\s*\.\s*(\d)(?!\s*\.\s*\d)\s+(.*)$")
out_re = re.compile(r"^(\d)\s*\.\s*(\d)\s*\.\s*(\d{1,2})\.?\s+(.*)$")
dom_re = re.compile(r"^\d\.0\b")

general = {}      # (d,s) -> text
items = {}        # (g,d,s,k) -> dict
order = []
for d, (p0, p1) in RANGES.items():
    grade = None
    cur = None   # ("std",(d,s)) or ("out",key) or ("ind",key,idx)
    for pn in range(p0, p1 + 1):
        body = pages[pn - 1].split("\n", 1)[1] if "\n" in pages[pn - 1] else ""
        for line in body.split("\n"):
            l = line.strip()
            if not l:
                continue
            g = grade_of(l)
            if g is not None:
                grade, cur = g, None
                continue
            if dom_re.match(l) or "مجال" in l[:12] and len(l) < 40:
                cur = None
                continue
            if grade is None:
                continue
            m = out_re.match(l)
            if m:
                a, b = fix_code(m.group(1), m.group(2), d)
                if a != d:
                    cur = None
                    continue
                key = (grade, a, b, int(m.group(3)))
                if key not in items:
                    items[key] = {"text": m.group(4), "alt": None, "ind": [], "pages": {pn}}
                    order.append(key)
                    cur = ("out", key)
                else:
                    it = items[key]; it["pages"].add(pn)
                    if it["alt"] is None:
                        it["alt"] = m.group(4); cur = ("alt", key)
                    else:
                        cur = ("dup", key)
                continue
            m = std_re.match(l)
            if m:
                a, b = fix_code(m.group(1), m.group(2), d)
                if a == d and b > 0:
                    general.setdefault((a, b), m.group(3))
                    cur = ("std", (a, b)) if general[(a, b)] == m.group(3) else ("x", None)
                continue
            if re.match(r"^م\s*ث\s*ل\s*:?$|^مثل\s*:?", l) and len(l) < 10:
                if cur and cur[0] in ("out", "alt", "dup"):
                    cur = ("ind", cur[1])
                continue
            if l.startswith("•"):
                if cur and cur[0] in ("ind", "indl"):
                    items[cur[1]]["ind"].append(l.lstrip("• ").strip())
                    items[cur[1]]["pages"].add(pn)
                    cur = ("indl", cur[1])
                continue
            # continuation line
            if not cur:
                continue
            k = cur[0]
            if k == "out":
                items[cur[1]]["text"] += " " + l
            elif k == "alt":
                items[cur[1]]["alt"] += " " + l
            elif k == "indl":
                items[cur[1]]["ind"][-1] += " " + l
            elif k == "std":
                general[cur[1]] += " " + l

standards, strands_seen, prereq = [], {}, []
for key in order:
    g, d, s, k = key
    it = items[key]
    txt = clean(it["text"])
    review = []
    if re.search(r"[A-Za-z]", txt) or any(re.search(r"[A-Za-z]{1}\s+[A-Za-z]", i) for i in it["ind"]):
        review.append("quran_glyph_font_garbled")
    if it["alt"] and clean(it["alt"]).replace(" ", "") != txt.replace(" ", ""):
        review.append("second_copy_differs: " + clean(it["alt"]))
    strand = d * 10 + s
    strands_seen[(band(g), strand)] = (d, s)
    standards.append({
        "code": f"IS.{gcode(g)}.{strand:02d}.{k:02d}",
        "grade": g, "stream": None, "band": band(g),
        "strand": strand, "number": k,
        "source_number": f"{d}.{s}.{k}",
        "text_ar": txt, "text_en": None,
        "competencies": [],
        "outcomes": [{"code": f"IS.{gcode(g)}.{strand:02d}.{k:02d}.{i+1:02d}", "number": i + 1,
                      "text_ar": clean(x)} for i, x in enumerate(it["ind"])],
        "outcome_kind": "performance_indicator_examples",
        "source_pages": [min(it["pages"]), max(it["pages"])],
        "review": review, "weight": None,
    })

# prerequisites: same general standard, nearest lower grade that has it (unofficial)
by_strand = {}
for s in standards:
    by_strand.setdefault(s["strand"], []).append(s)
for st, lst in by_strand.items():
    grades = sorted({x["grade"] for x in lst})
    for x in lst:
        lower = [g for g in grades if g < x["grade"]]
        if lower and x["number"] == 1:
            pg = lower[-1]
            tgt = [y for y in lst if y["grade"] == pg]
            prereq.append({"standard": x["code"], "prerequisite": tgt[-1]["code"],
                           "method": "same-general-standard-previous-grade-v1",
                           "provenance": "unofficial_mapping"})

doc = {
    "provenance": "official",
    "source": {
        "publisher": "Supreme Education Council, Education Institute, Qatar (now MoEHE)",
        "title": "معايير المناهج التعليمية لدولة قطر: التربية الإسلامية، صف الروضة حتى الصف الثاني عشر",
        "title_en": "Curriculum standards for the State of Qatar, Islam: grades K to 12",
        "edition": "الطبعة الأولى 1433 هـ - 2012 م",
        "year": 2012,
        "url": "https://unesdoc.unesco.org/ark:/48223/pf0000231885",
        "pdf_url": "https://unesdoc.unesco.org/in/rest/annotationSVC/DownloadWatermarkedAttachment/attach_import_e8cfcb14-8313-4328-8451-ccae1e54e583?_=231885ara.pdf",
        "pages": "185-393 (performance standards); matrices 26-64; flow maps 65-184",
        "text_copy_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        "notes": ("Text extracted from a rendered text copy of the PDF (UNESDOC). The PDF's text layer scrambles word order "
                  "in places and the Quran-verse font comes out as Latin letters; wording must be proof-read against the PDF "
                  "before it is shown as official. 'outcomes' here are the document's own 'مثل' (for example) performance "
                  "indicators under each grade standard. Prerequisite links are Rasikh's derivation (unofficial_mapping). "
                  "This is the 2012 SEC edition, the latest full standards document found online; MoEHE set up a review "
                  "committee in Nov 2018 and signed a QU agreement to redevelop the subject's books in Nov 2023, so check "
                  "with MoEHE whether a newer standards edition is in force."),
    },
    "framework": {
        "code": "qa-islamic-moehe-2012",
        "subject": "islamic",
        "title_ar": "المعايير الوطنية لمادة التربية الإسلامية لدولة قطر (2012)",
        "title_en": "Qatar national standards: Islamic education, KG to Grade 12 (2012)",
        "version": "2012",
        "track": None,
        "text_status": "machine_extracted",
        "language": "ar",
        "domain_weights": None,
    },
    "domains": [{"code": c, "number": i + 1, "name_ar": a, "name_en": e} for i, (c, a, e) in enumerate(DOMAINS)],
    "strands": [{"band": b, "number": n, "domain": DOMAINS[d - 1][0], "source_number": f"{d}.{s}",
                 "name_ar": clean(general.get((d, s), "")), "name_en": None}
                for (b, n), (d, s) in sorted(strands_seen.items(), key=lambda x: (["KG-3", "4-6", "7-12"].index(x[0][0]), x[0][1]))],
    "competencies": [],
    "standards": standards,
    "prerequisites": prereq,
}
json.dump(doc, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print("standards", len(standards), "outcomes", sum(len(s["outcomes"]) for s in standards),
      "general", len(general), "review", sum(1 for s in standards if s["review"]))
print(sorted(Counter(s["grade"] for s in standards).items()))
print(sorted(Counter((s["grade"], s["strand"]) for s in standards if not s["outcomes"]).items()))
print(sorted(general))
