# Grade 12 certificate readiness: scoping (WS8)

Status: scoping, 7 Dec 2026. Decision needed from Atif: fund the content partner for a Grade 12
readiness track, or keep it as the free guidance built in WS6 only.
Catalogue entry: `qa-g12-certificate` in `content/exams.json` (planned, unlisted).

## Recommendation

Fund it, as a **standards-mastery track for Grades 11 and 12 sold to private national-curriculum
schools**, not as a cramming product for parents. WS6 already gives every Grade 11-12 pupil
guidance from supervised checks on their track's standards. What a paid track would add is
content: original check forms and practice items for each track, written by a partner. Keep the
rule WS6 enforces: Rasikh never predicts a certificate percentage and never compares a pupil's
work with the 75% bar.

Why: the certificate percentage now decides most options (QU 75% from Fall 2027, 80% pharmacy,
90% medicine; scholarships 75-80% plus IELTS 6.0), private Arabic schools sit the same central
exams, and 3,501 students went to the second round in 2026. Schools need to see, early, which
standards each pupil has not secured. That is the loop Rasikh already runs.

Why not drilling: Poland's exams pushed teaching to the test (goals plan, "Why not monitoring
first"). Practice on standards, short sessions, no leaderboards and teacher-led use keep the
learning goal first (ADR 0003).

## 1. Subjects and tracks

Tracks start in Grade 10 and end in the General Secondary Certificate: scientific, humanities
(literary) and technological (QNA, 2 Jul 2026). 2026 first-round pass rates: scientific 90.10%,
humanities 82.24%, technological 80.14%; 16,486 sat and 10,898 scored 70% or more.

| Subject | Standards in Rasikh (2018 MoEHE) | Grade 11 | Grade 12 | Status |
|---|---|---|---|---|
| Arabic | official, Arabic | literary 87, scientific 83 | literary 87, scientific 82 | ready for checks |
| English | official, English | 33 common | 33 common | ready (no track split in the source) |
| Maths | official, Arabic (numbers scrambled in extraction, flagged) | literary 21, scientific 48 | literary 35, scientific 55 | ready after proof-reading |
| Science | official, English | literary 25, scientific 58 | literary 25, scientific 55 | ready (science Arabic edition still to load) |
| Computing | official, English | common 15, technical 24, others 2 | common 15, technical 23, others 2-3 | ready |
| Islamic education | not public | - | - | waits for official standards |
| Qatar history | not public | - | - | waits for official standards |

Gaps: the exact list of certificate subjects per track (and their weights in the final
percentage) is not published in a source we hold; the technological track's own standards exist
only for computing, so its other subjects fall back to the standards common to every track. Both
need the ministry or a partner.

## 2. Public exam specifications

- The ministry's Student Evaluation Department writes "specification tables" (جداول المواصفات)
  for scientific and literary subjects and runs the certificate exams (edu.gov.qa pages on the
  Scientific and Literary Subjects Evaluation sections, in the project library). The tables
  themselves are **not public**.
- The ministry briefs private-school principals with the public material before exams (QNA,
  27 Nov 2025). A partner school can show us what it receives.
- Exams run each semester by track, centrally, with a second round where any number of subjects
  can be resat and the better result kept (QNA, 2 Jul 2026). The year is 40 + 60 marks (2022
  circular; current weighting not confirmed).
- QU's maths placement rules were **not found**; nothing is built on them.

So Rasikh cannot honestly claim "certificate-style" papers. It can claim practice and checks on
the national standards the certificate is built from.

## 3. How items map to the national standards

Same as every Rasikh subject (WS2/WS4): each item is linked to one or more standard codes
(`MA.G12S.*`, `SC.*`, `EN.G12.*`, `AR.*`, `CS.G12T.*`), with an optional textbook reference
(book, unit, page). Checks are parallel forms A and B with anchor items; results are bands per
standard (attainment-v1), and readiness-v1 (WS6) turns the latest supervised result per
standard into "secure", "working towards", "too few answers" or "not checked". Practice never
counts. When the specification tables become available, they become **weights** on the
standards (unofficial_mapping until confirmed), never a score formula.

## 4. Content and partner needed

| Need | Size (first year) | Who |
|---|---|---|
| Check forms for Grades 11-12, per track, per subject | about 10 subject-track pairs x 2 grades x 2 forms; 3 items per standard per form on the most-weighted standards | content partner (Qatari curriculum teachers) |
| Practice items | 8+ per standard on the standards checks show are weakest | partner, two-reviewer workflow |
| Proof-reading | maths Arabic source (scrambled numbers), science Arabic edition | partner |
| Certificate subject list and weights per track | one document | ministry or partner school |
| Islamic education and Qatar history standards | official documents | ministry |
| Pilot | 2 private national-curriculum schools, one Grade 11 and one Grade 12 class each | Atif |

Rules for content: original items only; no past papers or copied ministry material; Arabic first
with English where the subject is taught in English; every item reviewed by two people.

## 5. What WS6 already built (free with Rasikh)

- `readiness` module, migration r0012: per-subject guidance for Grades 11-12 from supervised
  checks, next steps for the teacher, class view of the standards most pupils are still working
  on, pupils' recorded tracks, pathway interests, and a STEM awareness page from Grade 9.
- `content/readiness/pathways.json`: sourced entry bars (QU 75/80/90 from QNA, 24 Jun 2026;
  scholarships from Zawya), STEM pathways and the Academic Bridge Program's Tajseer route from
  the humanities track into STEM. Unconfirmed rows (QU maths placement, the English waiver taken
  from the Examutor plan) reach staff only.
- Public read-only `GET /api/v1/readiness/pathways` for the `/qa` page.

## 6. Open questions for Atif

1. Fund a content partner for Grade 11-12 checks and practice (section 4)?
2. Sell per school (recommended) or also to families? Family sales raise pressure and risk
   turning Rasikh into a cramming product.
3. Should parents see readiness guidance by default? WS6 ships with it **off**; schools decide.

## Sources

QNA, 24 Jun 2026 (QU minimum averages from Fall 2027); QNA, 2 Jul 2026 (2026 results, tracks,
70% eligibility, second round); Zawya (2026-27 scholarship plan); QNA, 13 Sept 2026 (Academic
Bridge Program); QNA, 27 Nov 2025 (exam readiness and private-school briefings); edu.gov.qa
Student Evaluation Department pages (project library `qatar-library/education/moehe/`). Full
links are in `content/readiness/pathways.json` and the Qatar education reference doc.
