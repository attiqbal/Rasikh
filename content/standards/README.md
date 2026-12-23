# Standards files

Each `*.json` file here is one standards framework, loaded by
`uv run python -m app.modules.standards.importer ../content/standards/<file>.json` (from
`backend/`). Imports are idempotent and keep standard ids stable, so item links survive a
re-import. Every file declares `provenance` (`official` needs a `source`); the placeholder guard
test checks this.

## qa-arabic-moehe-2018.json

The Qatar national Arabic language standards, KG to Grade 12 (MoEHE, 2018), with grades 11 and 12
in literary and scientific streams. Built by `tools/extract_moehe_arabic_2018.py` from the text
copy in the project's Qatar education library (source PDF hosted by ABEGS; the text copy's
SHA-256 is in `source.text_copy_sha256`), then checked line by line against the PDF itself and
corrected on 23 December 2026. **Do not re-run the tool over this file: it would undo the
corrections.** `source.notes` says what was corrected and gives the PDF's SHA-256.

| What | Provenance | Notes |
|---|---|---|
| Domains, strands, codes, standards, outcomes, competencies | official | From pages 8-9 and 82-333. `source_pages` are exact PDF pages. |
| Wording | official, `text_status: machine_extracted` | Read from the PDF by the shape of each letter, because its fonts map some letters wrongly, and compared with the first reading. A fluent reader should still proof-read it before it is quoted as official. A `review` reason marks a place where the ministry's page itself has a slip. |
| Domain weights (`framework.domain_weights`) | official | Appendix A, page 334. |
| Per-standard `weight` | unofficial_mapping | Appendix A column split equally between the standards that draw on it, normalised to 1 per grade (and stream). KG-3 word-and-sentence standards have no weight: the source teaches them through the other four domains. |
| `prerequisites` | unofficial_mapping | Same strand and number one grade down within a band; across bands (G3 to G4, G6 to G7) a hand-made strand bridge. For WS9's plans; never a score. |

Codes: `AR.<grade>.<strand>.<standard>[.<outcome>]`, grade `KG`, `G01`..`G10`, `G11L`, `G11S`,
`G12L`, `G12S`. The PDF prints codes right to left (`3.1.2` is strand 2, standard 1, outcome 3).
Strand numbers restart per band: KG-3 has 11 strands, 4-6 has 10, 7-12 has 20.

## Phase 3 subjects: English, maths, science, computing

Built from the 2018 MoEHE documents in the project's Qatar education library (ABEGS copies), one
extractor per subject in `tools/` (shared helpers in `tools/moehe_common.py`). Each file records
the SHA-256 of the text copy it was built from; re-running a tool on the same copy gives the same
file, except for maths, which was corrected against the PDF on 23 December 2026 (do not re-run
its tool over the file). All wording is `machine_extracted`: proof-read it against the PDF before quoting it as
official, starting with the standards that carry `review` reasons.

| File | Codes | Language | What is in it |
|---|---|---|---|
| `qa-english-moehe-2018.json` | `EN.<KG\|G01..G12>.<L1.1>` | English | Statements by grade and communication focus (L, S, R, W; emergent ER/EW in KG-1). Main QNCF competency where the table lines up. No outcomes in the source. CEFR target per grade. |
| `qa-maths-moehe-2018.json` | `MA.<grade>.<topic>.<std>` | Arabic | Content standards by grade and topic; grades 11-12 as G11L/G12L (humanities, foundation) and G11S/G12S (advanced). Official domain weights KG-9. 555 standards, checked line by line against the PDF. In 91 of them the formulas are pictures in the PDF and were typed by hand (flagged for a maths teacher to check); each formula sits between the U+2066 and U+2069 marks so it reads left to right inside the Arabic. Thinking and problem-solving process standards not loaded yet. |
| `qa-science-moehe-2018.json` | `SC.<document code>` (B0K01, C0902, GP1104) | English | Standards and outcomes, topics as strands, competencies from the learning-experience tags. 11A/12A as `scientific`, general science as `literary` (humanities). Official curriculum-time weights. An Arabic edition is in the library, not loaded. |
| `qa-computing-moehe-2018.json` | `CS.<document code>` (G5.PC.DM.1) | English | Grades 1-12 (no KG in the source), standards and outcomes; G11H/G11S/G11T supplements as `literary`/`scientific`/`technical`. Official strand weights per grade; standard weights split them. |
| `qa-islamic-placeholder.json`, `qa-qatar-history-placeholder.json` | none | | Placeholders: the official standards were not found online. No standards are drafted; the loop refuses these subjects (`app/modules/standards/subjects.py`). Leads are in each file's `source`. |

Per-standard weights and prerequisite links in all four files are Rasikh's derivations
(`unofficial_mapping`), for planning only, never a score.

## qa-islamic-moehe-2012.json (B2)

Islamic education, KG to Grade 12, from "Curriculum standards for the State of Qatar, Islam:
grades K to 12" (Supreme Education Council, Education Institute, 1st edition 1433/2012; UNESDOC
pf0000231885). This is the latest full official standards document found online. MoEHE set up a
committee to review the Islamic standards in November 2018 and signed an agreement with Qatar
University to redevelop the books in November 2023; no newer standards document is public.
**Confirm with MoEHE which edition is in force before quoting it as current.** Built by
`tools/extract_islamic_sec_2012.py` from a text copy of the PDF (SHA-256 in `source`).

| What | Provenance | Notes |
|---|---|---|
| 6 domains, 29 general standards (strands), 352 grade standards | official, `machine_extracted` | Codes `IS.<KG\|G01..G12>.<strand>.<n>`, strand = domain*10 + number (11 = 1.1 tajweed); `source_number` keeps the document's number. |
| Outcomes | official | The document's "مثل" performance-indicator examples (2,944). |
| `review` reasons | — | 22 standards where the Quran-verse font came out garbled or the two printed copies differ: proof-read these first. The text layer scrambles word order in places. |
| `prerequisites` | unofficial_mapping | Rasikh's derivation; never a score. |

Verses quoted in the PDF come out of its font as stray letters and signs.
`tools/clean_islamic_verses.py` (run after the extraction) replaces each with ﴿…﴾ and never
guesses the verse; the surah and verse numbers beside it say where to read it.

Islamic education is compulsory for Muslim pupils in private schools, KG to Grade 12.

## Qatar History and Citizenship: tracked source gap (B2)

`qa-qatar-history-placeholder.json` stays a placeholder with no standards. See
`SOURCE_GAPS.md`.

## qa-ai-rasikh-2031.json (B11, AI subject)

No ministry AI standards exist yet, so this framework is drafted by Rasikh from UNESCO, OECD/EC
AILit, PISA 2029 MAIL and AI4K12 and labelled `placeholder` (subject status `rasikh_authored`:
importable, not in the learning loop). Built by `tools/build_ai_subject.py`. See
`docs/architecture/AI_SUBJECT.md`.
