# Competitor comparison: practice material (2026-10-31)

Purpose: see what the main Digital SAT prep products offer, compare it with our bank, and decide what to build next. Original content only; nothing here is copied from any provider.

## How reliable these numbers are

All figures are what each vendor says on its own public page, read on 2026-10-31. They are marketing claims and none was checked by us. Where a page gave no number the cell says "not stated". Two comparison pages are written by competitors (UWorld's and PrepScholar's) and contradict each other and sometimes themselves, so treat the table as a rough map, not a benchmark. Sources are listed at the end.

## What each product offers

| Product | Questions (stated) | Full practice tests (stated) | Price (stated) | Adaptive claim | Explanations |
| --- | --- | --- | --- | --- | --- |
| College Board Bluebook and Student Question Bank | "thousands of official practice questions"; filter by domain, skill and difficulty | Full-length adaptive tests in Bluebook, scored; count not stated | Not stated on the pages read | Bluebook tests are adaptive | Review and Khan hints; rationales not stated |
| Khan Academy Official Digital SAT Prep | "thousands of official practice questions" | Links to Bluebook; count not stated | Free | Not stated | Hints and lessons |
| UWorld | 2,000+ on its product page; 1,500+ on its comparison page | Not stated on its own pages (a competitor's page says 1) | $99 for 30 days to $249 for 360 days | "Adaptive practice" claimed; one competitor page says "limited" | Hint, step-by-step explanation, "things to remember", often an alternate method, and a reason for every wrong choice |
| Princeton Review Self-Paced | "Thousands of practice questions and drills" | 5 SAT tests that copy Bluebook, with test-day tools | $299 (SAT), $499 (SAT and ACT) | "Adaptive sections based on performance" | 65+ short lessons; score analysis per test |
| Kaplan SAT On Demand | 500+ in its Qbank | 4 adaptive tests | From $199 | Tests adaptive; "Prove it" unlocks harder questions on a correct answer | 30+ videos; hints on questions |
| Magoosh Premium | 2,500+ | Up to 3 | $49 a month | Not described; questions ranked by difficulty | Video or text explanation for every question; 200+ lessons; score predictor |
| PrepScholar | 4,700+ (4,100+ in another place on its own site) | 8 | $397 | Claims adaptive | Not read |
| Test Innovators | 1,700+ extra practice questions | 1 (Scholar) or 12 (Valedictorian), adaptive | $49 to $199 for 12 months | Personalised prep plan; follow-up exercise recommended for each practice test question | Why the right answer is right and why each wrong one is wrong; AI study buddy (Socratic) |

Prices change often; Princeton and Kaplan also advertise guarantees ("higher score"), Magoosh a +100 point guarantee for students at 1350 or below, PrepScholar a +160 point guarantee. We make no score-increase promise (invariant 9).

## What the field does that we should match or beat

1. **Wrong-answer explanations on every choice.** UWorld and Test Innovators sell this. We already store a rationale per distractor on every item, which is our strongest match. Gap: many auto-generated numeric rationales are generic ("off by one").
2. **Hints before the answer.** Khan, Kaplan and UWorld give them. We have none. Needs a `hint` field on items, written per item.
3. **Alternate method and "things to remember".** UWorld includes both. We have a single explanation.
4. **Difficulty you can filter on.** College Board and Test Innovators filter by domain, skill and difficulty. We have bands 1 to 7, but 1,390 of them are author-only estimates and only 9% to 10% of items sit in bands 6 and 7.
5. **A next step after each miss.** Test Innovators recommends a follow-up exercise for every missed question; Kaplan unlocks harder questions on success. We need a `prerequisites` and follow-up link between items, which the schema already has but the bank does not fill.
6. **Mock fidelity.** Princeton copies the Bluebook tools; reviewers describe Princeton as harder and Khan as easier than the real test (this comes from UWorld's marketing page, so it is weak evidence). Our spec is complete but the exam engine is not built.
7. **Error log and score estimate.** Magoosh sells a score predictor and Princeton a score analysis per test. Ours is the anchored estimate model, shown as a range.

## Where we stand (from `AUDIT_2026-10-30.md`)

- 2,123 original draft items, none approved. That is in the same range as UWorld, Magoosh and Test Innovators on raw count, but nothing is human-reviewed yet and they are all reviewed products.
- Math: 1,568 items reduce to 337 distinct stems; 57 stem patterns repeat 10 or more times. Competitors do not publish how varied their banks are, so we cannot compare; it is a risk for mock forms either way.
- Hard items: bands 6 and 7 are about 9% of Math and none of R&W, so a harder second module cannot be filled.
- R&W: stimulus and option lengths are below the official profile for inference, evidence, function and cross-text; synthesis is 5% against about 11% officially.
- Hints, alternate methods, follow-up links: none.

## What we are doing about it

In this order, each as its own small PR:

1. **Clone-group tag on every Math item** so form assembly never draws two clones of the same template, and practice sets can rotate. (Next PR.)
2. **More hard Math (bands 6 and 7)**, each verified by SymPy from its own stem.
3. **Longer R&W passages and more synthesis, function and cross-text items**, hand-written, drafts only.
4. **Hints and "things to remember"** on a first set of items, then the schema field.
5. **Follow-up links** from each item to an easier and a harder item in the same skill.

Not planned: copying any provider's questions, explanations or taxonomy; score-increase guarantees; claiming official College Board status.

## Sources (read 2026-10-31)

- UWorld: [practice tests and questions](https://collegeprep.uworld.com/sat/practice-tests-and-questions), [UWorld's own comparison](https://collegeprep.uworld.com/sat/best-question-bank-comparison)
- Test Innovators: [practice exercises](https://testinnovators.com/sat/practice-exercises/)
- Magoosh: [plans](https://sat.magoosh.com/plans)
- Princeton Review: [self-paced SAT](https://www.princetonreview.com/college/sat-selfguided-course)
- Kaplan: [SAT On Demand](https://www.kaptest.com/sat/courses/sat-on-demand)
- PrepScholar: [its comparison of 8 companies](https://blog.prepscholar.com/best-sat-prep-courses-online)
- College Board: [Bluebook practice tests](https://satsuite.collegeboard.org/practice/practice-tests/bluebook), [Student Question Bank](https://satsuite.collegeboard.org/practice/student-question-bank), [how students practice](https://satsuite.collegeboard.org/help-center/how-will-students-practice-digital-sat)
- Khan Academy: [overview of Official Digital SAT Prep](https://support.khanacademy.org/hc/en-us/articles/10030349486861-Overview-of-the-Official-Digital-SAT-Prep-on-Khan-Academy) (the page gave almost no detail)
- Not read: Khan Academy's course pages, the Bluebook test count, PrepScholar's own product page.
