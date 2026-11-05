# Adding ACT, AP, IB and state tests: feasibility (2026-11-05)

Atif asked whether the site can grow beyond the Digital SAT to the ACT, AP exams, IB assessments
and state tests such as Smarter Balanced (GRE, GMAT and CFA Level I are already in the plan).
This page answers that exam by exam and ends with a recommended order and the decisions Atif
needs to make. It builds on the exam list (`content/exams.json`) and the add-an-exam guide
(`docs/architecture/ADDING_AN_EXAM.md`) from PR #80.

Exam facts below come from public descriptions as of late 2026. Like
`docs/assessment/official-specification.md` for the SAT, each exam needs its own verified
specification record before any content is written. Numbers marked "about" are rounded public
figures, good enough to rank options and not good enough to quote on the site.

## Short answer

| Exam | Feasible? | Reuse from SAT build | Effort | Market value for Examutor | Recommendation |
| --- | --- | --- | --- | --- | --- |
| **ACT** | Yes | High (Math, English, Reading engine and skills) | Medium | High: same families as SAT | **Build next** |
| **AP** (per subject) | Yes, subject by subject | Medium (MCQ engine, lessons, tutor); free-response is new | Medium per subject after a one-off free-response build | High overall, spread over 38+ subjects | **Pilot 2 to 3 maths subjects after ACT** |
| **IB Diploma** | Partly | Low | High | Medium (well-off but small and global audience) | **Defer**; revision-only maths later at most |
| **State tests** (Smarter Balanced and others) | Technically yes; commercially weak | Medium (adaptive engine) | High (one product per state and grade) | Low for families, real only for schools | **Do not build for families now** |

Not asked for but worth naming once: the **PSAT family** (PSAT/NMSQT, PSAT 10, PSAT 8/9) is the
cheapest possible next exam. It is the same adaptive Bluebook format and skill list as the SAT on a
shorter, easier scale, so it is mostly a new set of forms and a new score scale. It is a good
filler before or alongside the ACT.

## What every new exam gets for free today

From the SAT build and PR #80: accounts, families and guardian consent; the course switcher and
enrolments; the five app tabs and the Test, Learn, Practise, Re-test loop; server-timed module
runner with saves, leave, restart and Ask examiner; practice sets, flashcards, traps, skill map,
streaks; lessons with videos; the study-plan engine; the review workflow for draft questions; the
AI tutor gateway (which never decides answers or scores).

## The shared engine work all of these need first

`ADDING_AN_EXAM.md` lists the places that still assume the SAT (question bank and learner data
need `exam_code`, content readers take the exam, catalogue and course pages per exam). On top of
that, the mock engine today runs one fixed SAT flow (R&W Module 1, routed Module 2, break, Math).
Every exam here needs that flow to come from data instead of code:

1. **Data-driven test structure.** Sections, modules, question counts, time limits, breaks,
   optional sections (ACT Science and Writing), section order, and whether a section is routed.
   `test_structure.json` already describes the SAT this way; the runner should read it rather than
   hard-coding the order.
2. **Scoring as a plug-in per exam.** Each exam registers its own versioned scoring method in
   `app/modules/scoring` (invariant 3): raw-to-scale tables for ACT, composite of 1 to 5 for AP,
   1 to 7 for IB, scale scores for state tests. All deterministic (invariant 1), all labelled
   "Examutor estimate, not an official score" (invariant 9).
3. **Linear forms.** ACT, AP and IB are not adaptive. The runner needs a "no routing" mode; this is
   simpler than what exists.
4. **Free-response questions** (AP, IB, ACT Writing, state performance tasks). This is the big new
   piece and has an invariant question, covered next.

Rough size: items 1 to 3 plus the `ADDING_AN_EXAM.md` list are about 6 to 8 small PRs.

## Free-response and essays: the invariant question

Invariant 1 says scores are decided by deterministic code and an LLM never decides them. Multiple
choice and numeric answers are fine. Essays, proofs, long working and document-based answers are
not machine-checkable by deterministic code. Three ways to handle them, in order of preference:

1. **Self-marking against our rubric (recommended).** The student answers, then sees our model
   answer and a point-by-point rubric and ticks which points they earned. The points count is
   computed by code from the ticks. The AI tutor may explain the rubric and comment on the answer,
   but it does not award points. Honest, keeps invariant 1, works today.
2. **Human marking** by a paid tutor, as a premium add-on. Keeps invariant 1. Needs a marking queue
   in the admin tools and people.
3. **AI-suggested marks**, shown as a suggestion that the student or a tutor confirms. Most
   convenient, but an LLM is then effectively deciding a score. This needs Atif to change
   invariant 1 explicitly, with a prompt version stored on every result (invariant 3) and an
   evaluation set under `docs/ai/EVALUATION_POLICY.md`. Not recommended for launch.

Two related points. Maths free-response (AP Calculus, IB Maths) is handwritten on test day; Atif
said no uploads in v1, so we would use typed maths input (an on-screen equation editor) rather
than photos. And for anything that is real coursework (IB Internal Assessment, Extended Essay,
Theory of Knowledge), the AI tutor must not write or rewrite it: exam boards treat that as
malpractice. The tutor would coach and ask questions only.

## Exam by exam

### ACT

- **Format.** The enhanced ACT (online from spring 2025, all formats from September 2025): English
  50 questions in 35 minutes, Math 45 in 50, Reading 36 in 40, Science 40 in 40 (now optional),
  Writing essay 40 minutes (optional). Linear, not adaptive. Four answer choices throughout. Scores
  1 to 36 per section; the composite is the average of English, Math and Reading; a separate STEM
  score adds Science. Calculator allowed on all of Math (approved handheld models; check whether the
  online test now includes an on-screen calculator before deciding on Desmos).
- **Audience.** US high-school juniors and seniors, mostly 16 to 17, plus many states that test all
  juniors in school. Same families as the SAT; strong cross-sell ("SAT or ACT?" is a common
  question). A small group of younger students take it through talent searches; under-13s stay out
  under the 13+ rule.
- **Content and licensing.** ACT, Inc. publishes free and paid practice tests; all copyrighted, so
  structure only, never text (same rule as the College Board PDFs). Original items only.
- **Naming.** "ACT" is a registered trademark of ACT Education Corp. Describe the course plainly
  ("ACT practice and tutoring"), never "official", no logos, disclaimer in `exams.json`.
- **Carries over.** Math skills overlap the SAT heavily (algebra, functions, data, geometry); ACT adds
  more trigonometry, matrices, logarithms, complex numbers, vectors and probability at the top end.
  English maps onto SAT Standard English Conventions and Expression of Ideas. Reading uses longer
  passages with about nine questions each, so the existing passage-with-questions layout fits.
- **New work.** Science section (data tables, graphs, experiment summaries, two scientists who
  disagree); the table rendering fix from the question-text work helps here. Linear forms, per-form
  raw-to-scale tables, optional sections in the runner, composite and STEM scores. Writing essay:
  self-marked rubric (see above) or leave out of v1.
- **Effort.** Shared engine work plus about 4 to 6 ACT-specific PRs. Content: roughly 1,500 to 2,000
  reviewed items for a SAT-like Mastery bank, of which perhaps a quarter can be adapted SAT Math items
  (converted grid-ins and re-tagged skills), plus 3 to 4 full forms, lessons and about 30 to 40 new
  videos (Science and ACT-only Math topics).
- **Value.** High. About 1.3 to 1.4 million US graduates a year took the ACT recently, and buyers are
  the parents and students already on the site.

### AP exams

- **Format.** About 38 to 40 subjects run by the College Board, each a separate exam in May, scored 1
  to 5. Most are now taken in Bluebook: some fully digital, others hybrid (multiple choice on screen,
  free-response handwritten in a booklet). Usually a multiple-choice section plus a free-response
  section (maths problems with working, science investigations, history document-based and long
  essays, English essays, computer science code).
- **Audience.** US high-school students, typically 15 to 18, some 14-year-olds in grade 9 subjects.
  About 1.3 million students sit roughly 5 million exams a year. All covered by our 13+ and guardian
  consent rules.
- **Content and licensing.** Course and Exam Descriptions and released free-response questions are
  public but copyrighted. We can name units and topics factually and must write all items ourselves.
  Released scoring guidelines can inform how we design rubrics, not be copied.
- **Naming.** "AP" and "Advanced Placement" are College Board trademarks. Use "AP®" with the notice
  "AP® is a trademark registered by the College Board, which is not affiliated with, and does not
  endorse, this product." No "official AP" wording.
- **Carries over.** The multiple-choice runner, timing, Desmos (graphing calculator subjects),
  lessons, videos, flashcards, tutor, study plans. AP Precalculus and Calculus AB/BC overlap SAT Math
  at the low end.
- **New work.** Free-response with self-marked rubrics and typed maths input (once, then reused by every
  subject); AP 1 to 5 composite scoring per subject; a "subject" level in the exam list (see registry
  note below); subject-specific tools later (code editor for CS A, document sets for history).
- **Effort.** Free-response build about 4 to 6 PRs once. Then each subject is mostly content: about 400
  to 800 items, 2 forms, its own lessons and videos. Maths and statistics subjects are the cheapest
  because answers are checkable and the skills sit next to SAT Math; essay subjects (English, history)
  are the most expensive and depend most on rubric marking.
- **Value.** High in total, but per subject it is smaller than SAT or ACT. Highest-volume subjects
  are English Language, US History, English Literature, Calculus AB, Psychology, World History,
  Biology, Statistics and Human Geography.
- **Pilot.** AP Precalculus, Calculus AB and Calculus BC (one shared skill tree), then Statistics.

### IB assessments

- **Format.** The Diploma Programme (ages about 16 to 19) is two years of six subjects at Standard or
  Higher Level, graded 1 to 7, plus Theory of Knowledge and the Extended Essay (up to 45 points).
  External exams in May and November are written papers marked by examiners against markschemes;
  a large share of each grade is Internal Assessment coursework. The Middle Years Programme has
  separate on-screen eAssessments for ages about 15 to 16.
- **Audience.** About 200,000 Diploma candidates per May session, spread over 150+ countries. That
  brings GDPR (age of digital consent from 13 to 16 depending on the country) and the UK Age
  Appropriate Design Code into play, beyond our current US-shaped consent flow.
- **Content and licensing.** Past papers and markschemes are sold by the IB and it actively enforces
  its copyright; its rules for use of IB intellectual property restrict the name and logo. Highest
  legal risk of the four. Original questions only, no "past paper" simulations, a non-endorsement
  disclaimer reviewed by a lawyer.
- **Carries over.** Lessons, videos, tutor, flashcards, study plans. Very little of the exam runner,
  because the papers are long written answers with a graphic display calculator.
- **New work.** Everything in the AP free-response build, longer answers, markscheme-style marking,
  per-paper timing, coursework coaching with strict anti-malpractice rules, non-US privacy handling.
- **Effort.** High per subject, and many subjects.
- **Value.** Medium: families pay well, but the market is small, fragmented and global, and is already
  served by IB-focused revision sites.
- **Recommendation.** Defer. If wanted later, start with Mathematics: Analysis and Approaches as
  revision practice (topic questions and lessons, no paper simulation) once the AP free-response
  build exists.

### State tests (Smarter Balanced and others)

- **Format.** Smarter Balanced tests English language arts and maths in grades 3 to 8 and 11, as a
  computer-adaptive test plus a performance task, reported on a vertical scale with four achievement
  levels. It is used by a group of member states that has shrunk over time (California, Washington,
  Oregon, Connecticut and others). Every other state has its own test (Texas STAAR, Florida FAST,
  New York Regents, Massachusetts MCAS and so on), each with its own blueprint.
- **Audience.** Mostly children aged 8 to 13. Under-13s are blocked by Examutor's 13+ rule and would
  bring COPPA verifiable parental consent requirements. Only grades 8 and 11 fit today.
- **Grade 11 overlap.** Many states already use the SAT or ACT itself as their grade 11 state test.
  For those students our SAT and ACT courses already cover it, which is worth saying on the site.
- **Content and licensing.** Public practice and training tests exist but are copyrighted by the
  consortium or state; original items only. Naming needs the same disclaimer approach.
- **Carries over.** The adaptive engine and practice tools; maths skills overlap at grades 8 and 11.
- **New work.** One product per state and grade, performance tasks (free-response), the vertical
  scale, and in practice school sales: district contracts, student data privacy agreements and FERPA.
- **Value for families.** Low: state tests rarely affect the student directly, and parents seldom pay
  for prep. The real market is schools and districts, which is a different business.
- **Recommendation.** Do not build for families. Revisit only as a schools product, or for a
  high-stakes test such as New York Regents if Atif sees demand.

## Recommended order

1. **Shared engine work** (data-driven test structure, linear forms, scoring plug-in, the
   `ADDING_AN_EXAM.md` list). Needed by everything below; small PRs with tests.
2. **ACT**, with Science; Writing left out of v1 or added as self-marked.
3. **PSAT family** in parallel with ACT if content capacity allows (cheapest win).
4. **Free-response build** (self-marked rubrics, typed maths input).
5. **AP pilot**: Precalculus, Calculus AB/BC, then Statistics. Expand by subject volume once the pilot
   shows demand.
6. **GRE, GMAT, CFA L1** as already planned, slotted against ACT and AP by Atif's priorities.
7. **IB** revision-only maths, later, after a legal review.
8. **State tests**: not for families; revisit as a schools product.

## Exam list entries

When Atif approves an exam, it goes into `content/exams.json` as `status: "planned"`,
`listed: false`, as the guide says. Suggested entries:

| id | name | score_label | disclaimer |
| --- | --- | --- | --- |
| `act` | ACT | 1 to 36 | ACT is a registered trademark of ACT Education Corp., which is not affiliated with Examutor. |
| `ap-precalc` | AP® Precalculus | 1 to 5 | AP® is a trademark registered by the College Board, which is not affiliated with, and does not endorse, this product. |
| `ap-calc-ab` | AP® Calculus AB | 1 to 5 | as above |
| `ap-calc-bc` | AP® Calculus BC | 1 to 5 | as above |

AP and (later) IB are families of many subjects. Recommend one exam id per subject plus a `family`
field (`"ap"`, `"ib"`) so the courses page can group them and a student can enrol in several. That
is a one-field change to the registry and the `/courses` page, made with the AP pilot.

Every disclaimer and course name above is a draft for the lawyer review already pending for
`docs/legal/`.

## Decisions for Atif

1. **Order.** Approve the recommended order (engine, ACT, AP maths pilot; IB and state tests deferred)
   or reorder.
2. **Free-response marking.** Keep invariant 1 strictly (self-marking against our rubric, optional
   human marking) or allow AI-suggested marks, which changes invariant 1. Recommended: keep it strict.
3. **ACT Writing.** Leave the essay out of v1, or include it self-marked. Recommended: leave it out of v1.
4. **AP pilot subjects.** Precalculus, Calculus AB and BC, then Statistics; or a higher-volume essay
   subject first (English Language, US History), which costs more. Recommended: the maths subjects.
5. **PSAT.** Add the PSAT family as a quick extra course. Recommended: yes.
6. **Under-13s.** Keep the 13+ rule, which rules out most state tests and younger talent-search ACT
   takers. Recommended: keep it.
7. **Public naming.** Whether ACT and AP appear on `/courses` as "coming later" before they are live
   (the same open question as GRE, GMAT and CFA in PR #80).
8. **Subject experts.** Who writes and reviews ACT Science and AP content; the SAT reviewer may not
   cover calculus and science. Content review stays the critical path, as it was for the SAT.

## Sources

- Enhanced ACT format: [Magoosh](https://magoosh.com/act/enhanced-act/), [Arizona Dept. of Education 2026-27 ACT](https://www.azed.gov/sites/default/files/2026-08/2026-2027_ACT.pdf)
- Digital and hybrid AP exams: [Save My Exams](https://www.savemyexams.com/learning-hub/exam-guides/digital-ap-exams/), [Washington Times, April 2025](https://m.washingtontimes.com/news/2025/apr/24/advanced-placement-exams-go-digital-next-month/)
- IB intellectual property: [IB rules for use of IB intellectual property](https://ibo.org/terms-and-conditions/intellectual-property/), [IB copyright](https://ibo.org/terms-and-conditions/copyright/)
- Smarter Balanced: [Connecticut overview](https://portal.ct.gov/-/media/sde/student-assessment/smarter-balanced-presentations/smarter_balanced_overview_presentation.pdf), [Washington OSPI testing calendar](https://ospi.k12.wa.us/student-success/testing/timelines-calendar)
- Candidate numbers are rounded public figures and must be re-checked before any public use.
