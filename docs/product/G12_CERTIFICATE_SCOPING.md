# Grade 12 certificate readiness: scoping (WS8)

Status: decided by Atif, 8 Dec 2026 (section 6). The partner is the government education
authority (an education board that sets the standards), the track is sold to schools only, and
parents do not see readiness guidance.
Catalogue entry: `qa-g12-certificate` in `content/exams.json` (planned, unlisted).

## Recommendation

Build it as a **standards-mastery track for Grades 11 and 12 sold to schools only**, never to
families and never as a cramming product. WS6 already gives every Grade 11-12 pupil guidance from
supervised checks on their track's standards. What the track adds is content: check forms and
practice items for each track, written with **the education authority as partner** (the board
that sets the standards, not a commercial content vendor). Keep the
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
| Maths | official, Arabic (checked against the PDF, formulas typed by hand) | literary 21, scientific 49 | literary 36, scientific 55 | ready after a maths teacher checks the formulas |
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

The partner is the government education authority that sets the standards (for example an
education board). Working with it, rather than a commercial vendor, means the standards, the
specification tables and the certificate subject list come from their owner, and its content can
be marked `official` in Rasikh instead of `unofficial_mapping`. Until an agreement is signed,
everything stays placeholder and is never reported.

| Need | Size (first year) | Who |
|---|---|---|
| Check forms for Grades 11-12, per track, per subject | about 10 subject-track pairs x 2 grades x 2 forms; 3 items per standard per form on the most-weighted standards | education authority (its curriculum and assessment specialists), two-reviewer workflow |
| Practice items | 8+ per standard on the standards checks show are weakest | education authority, two-reviewer workflow |
| Proof-reading | maths Arabic source (scrambled numbers), science Arabic edition | education authority |
| Certificate subject list, weights and specification tables per track | one document | education authority |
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

## 6. Decisions (Atif, 8 Dec 2026)

1. **Partner:** the government education authority that sets the standards (an education
   board), not a paid commercial content partner.
2. **Who buys:** schools only. No family or parent sales.
3. **Parents:** do not see readiness guidance. `readiness.parents_see` is off and only the
   education authority can change it; a school cannot switch it on.

## Sources

QNA, 24 Jun 2026 (QU minimum averages from Fall 2027); QNA, 2 Jul 2026 (2026 results, tracks,
70% eligibility, second round); Zawya (2026-27 scholarship plan); QNA, 13 Sept 2026 (Academic
Bridge Program); QNA, 27 Nov 2025 (exam readiness and private-school briefings); edu.gov.qa
Student Evaluation Department pages (project library `qatar-library/education/moehe/`). Full
links are in `content/readiness/pathways.json` and the Qatar education reference doc.
