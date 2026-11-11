# GRE and GMAT as courses (plan, 2026-11-09)

Atif asked (2026-11-09) to include GRE and GMAT the same way the SAT is included. This page is the scope and the build order. It follows `docs/architecture/ADDING_AN_EXAM.md` and the registry in `content/exams.json`.

## What "the same way as the SAT" means

| SAT has | GRE / GMAT get |
| --- | --- |
| Registry entry | Already present as `planned`, `listed: false`. Stays so until Atif approves naming them publicly. |
| Blueprint (skills, test structure, schema, sources) | `content/gre/blueprint`, `content/gmat/blueprint` (stage 1, done) |
| Original practice questions | Seed batches `items/batch-001.json`: 23 GRE, 20 GMAT, all `draft` |
| Lessons | Two seed lessons per exam, `draft` |
| Mock test with timing | Stage 3, driven by `test_structure.json` |
| Scoring as a labelled estimate | `docs/assessment/GRE_GMAT_SCORING.md` (design only) |
| Public pages, cross-links | Stage 4 |

## Test structure (from the official pages, read 2026-11-09)

- **GRE General Test**, about 1 h 58 min. Analytical Writing first (one Analyze an Issue task, 30 min). Then Verbal (12 questions in 18 min, then 15 in 23 min) and Quantitative (12 in 21 min, then 15 in 26 min), in either order. Adaptive by section: part 2 difficulty depends on part 1. Free navigation inside a part. On-screen calculator for Quantitative.
- **GMAT Focus Edition**, 2 h 15 min, 64 questions. Quantitative 21, Verbal 23, Data Insights 20, each 45 min, in any order chosen by the test taker. One optional 10-minute break after section one or two. Bookmark questions; at the end of a section you may review and change up to three answers.

Not confirmed, listed under `unverified` in each `test_structure.json`: for the GRE see `GRE_KNOWLEDGE.md` section 6; for the GMAT the score scales, exact content mix, calculator rules, GMAT question-level adaptivity wording. None may be shown to students as fact until confirmed.

## What differs from the SAT

1. **New item formats.** GRE: multi-select, text completion with several blanks, quantitative comparison, numeric entry. GMAT: data sufficiency, table analysis, graphics interpretation, two-part analysis, multi-source tabs. The SAT engine knows multiple choice and student-produced response only.
2. **Different adaptivity.** SAT is two-stage by module. GRE is two parts per section. GMAT is question-by-question inside a section, with a three-edit review step and free section order.
3. **Essay.** GRE Analytical Writing cannot be auto-scored. Learners self-assess against an Examutor rubric; no model decides a score (invariant 1).
4. **Audience.** Adults, so no guardian consent path; the existing "I want to study" sign-up applies.

## Stages

1. **Content foundation (this branch, done).** Blueprints, skill maps, source registers, seed items, seed lessons, content tests.
   Stage 2a (done): `exam_code` on the question bank (migration 0016), per-exam importer (`python -m app.modules.question_bank.importer gre`), `Selection.exam`, typed marking for all GRE and GMAT answer types (`answers-v1`). Stage 2b (done): migration 0017 (`exam_code` on mock forms, GRE section names), skill catalogue and lesson readers take the exam (`?exam=` on the skill map and lesson list), practice sets take `exam`, `assemble_form(exam=...)` builds GRE forms from the real part sizes (12/15 questions, 18/23/21/26 minutes) and refuses GMAT until question-level routing exists. Practice history needs no extra column: skill ids are unique across exams. Stage 3a (done): the mock attempt runner follows the exam's own section order and break rule (`exam_code` on attempts, `POST /exams` takes `exam`, label and routing policy per exam; GRE runs Verbal then Quant with no break). Stage 3b (rules done): `scoring/gmat_flow.py` holds the deterministic GMAT rules (`gmat-route-v0` band stepping, the six section orders, the three-edit review rule) with tests. Stage 3b runner (done 2026-11-11, branch only): GMAT mocks run question by question. A form holds one pool per section across the bands (`forms._assemble_pool_form`, pool share 40/60/50% of the section's questions per band); `assessment/adaptive.py` serves the first question at band 4 and then one band up or down per answer, balancing question types, stores the served order in `ModuleAttempt.routing_inputs` and the chosen section order in `ExamAttempt.flow` (migration 0019); `POST /exams/{id}/next` moves on (idempotent through `after`, refuses before an answer is saved), earlier answers are locked while answering, Question Review & Edit allows 3 changes after the last question, the 10-minute break is optional after section 1 or 2, unreached questions count as wrong, routing policy `gmat-route-v1`. The web exam screen (`web/components/exam/gmat-module.tsx`, `gmat-start.tsx`) has the section-order picker, one question at a time, the review list with edits left and all five Data Insights answer types. Still to do: GMAT scoring (counts only for now) and the per-exam course pages; the former plan item was GMAT question-level routing, free section order and three edits, traps/videos/plans/learning-path readers per exam, and the web side (`/courses/[exam]`, catalogue per exam), which stays hidden until GRE and GMAT are set to `listed`.
2. **Engine.** Migration adding `exam_code` to the bank and learner tables (default `sat`); content readers take the exam; importer reads `items/` per exam; new answer types in the answer checker. Small PRs, each with tests.
3. **Mocks and scoring.** Form builders for section-adaptive (GRE) and question-adaptive (GMAT) tests, server clock per part, GMAT section order and three edits, versioned estimate methods stored on results.
4. **Web.** `/courses/[exam]`, catalogue, public pages, cross-links, SEO, calculator per section.
5. **Content scale-up.** Item volume per skill, more lessons, videos, traps. Every item goes through `docs/assessment/REVIEW_WORKFLOW.md`. Stage 5a (draft banks, 2026-11-10, expanded 2026-11-11): 1,394 GRE and 1,719 GMAT draft items, form blueprints and 20 Issue prompts; coverage and review needs in `docs/product/GRE_GMAT_BANK.md`.

## Open decisions for Atif

- Name GRE and GMAT publicly as "coming later" now (`listed: true`), or wait until live?
- Who reviews GRE and GMAT items (a quantitative and a verbal reviewer each)?
- Reading Comprehension passages: original only, or approved public-domain sources too?
- GMAT: confirm which Data Insights types to build first (recommended: data sufficiency and table analysis; graphics interpretation needs figures).
- Pricing: same packages as the SAT, or separate?

## Rules that still apply

No official question text, no copying from the Official Guide or practice exams or community sets, no logos, trademark disclaimers from `exams.json`, no official-score claims, all items `draft` until human-reviewed.
