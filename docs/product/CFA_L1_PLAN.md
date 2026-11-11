# CFA Level I as a course (plan, 2026-11-11)

Atif asked (2026-11-11) to "start planning CFA". This page is the scope, the facts we rely on, what is different from SAT/GRE/GMAT, and the build order. It follows `docs/architecture/ADDING_AN_EXAM.md` and the registry entry `cfa-l1` in `content/exams.json` (status `planned`, `listed: false`). Blueprint drafts are in `content/cfa-l1/blueprint/`.

## 1. The exam (CFA Institute Level I page, read 2026-11-11)

- 180 multiple-choice questions, **three options each (A, B, C)**, in two sessions of 135 minutes, 90 questions per session (about 90 seconds a question).
- All questions weigh the same; no penalty for wrong answers. Result is pass or fail. CFA Institute does not publish a fixed pass mark, so Examutor never shows a "pass" prediction as fact.
- Calculators: only the Texas Instruments BA II Plus or the HP 12C. Our on-screen calculator must mimic the TVM keys (N, I/Y, PV, PMT, FV), cash-flow worksheet (NPV, IRR) and statistics worksheet, or we tell learners to use their own.
- A Practical Skills Module must be completed per level to get the result. It is not an exam section; we can explain it, not provide it.
- Not linear-adaptive: a fixed form. Simplest engine case of all our exams.

Topic weights (percent of the exam):

| Session | Topic (2027 name) | 2026 | 2027 |
|---|---|---|---|
| 1 | Ethical and Professional Standards | 15-20 | 10-15 |
| 1 | Quantitative Methods | 6-9 | 11-14 |
| 1 | Economics | 6-9 | 6-9 |
| 1 | Financial Statement Analysis | 11-14 | 11-14 |
| 1 | Corporate Finance (2026: Corporate Issuers) | 6-9 | 6-9 |
| 2 | Equities (2026: Equity Investments) | 11-14 | 11-14 |
| 2 | Fixed Income | 11-14 | 11-14 |
| 2 | Derivatives and Risk Management (2026: Derivatives) | 5-8 | 6-9 |
| 2 | Alternative Investments | 7-10 | 6-9 |
| 2 | Portfolio Construction (2026: Portfolio Management) | 8-12 | 8-12 |

**Recommendation: build for the 2027 curriculum.** A learner who starts in late 2026 sits in 2027. 2027 roughly doubles Quantitative Methods (adds simulation, estimation, portfolio optimisation and a financial data science / AI module), cuts Ethics to 10-15%, and adds cost-of-equity and multi-factor material to Equities (per a prep provider's summary of CFA Institute's announcement; confirm against the CFA Institute curriculum-change page before writing those lessons).

Not yet confirmed (kept under `unverified` in `test_structure.json`, never shown as fact): 2027 window months (2026 had February, May, August, November), which curriculum year applies to February 2027, the break between sessions, pretest questions. Also reported: CFA Institute ends the paid deferral option from the February 2027 cycle.

## 2. Rules that are stricter than for SAT/GRE/GMAT

CFA Institute's prep-provider page says:
- Only official **CFA Institute Prep Providers** may use Learning Outcome Statements (LOS). Examutor is not one, so our skill map (`skills.json`, 28 skills) is in our own words and never quotes LOS.
- **No CFA Institute logo**, ever. CFA® and Chartered Financial Analyst® are their registered marks; the registry disclaimer stays on every CFA page.
- Question and mock counts may only count questions we wrote. No pass-rate claims.
- Curriculum, Learning Ecosystem questions and mocks are copyrighted: `prohibited` in `source_register.json`.

Decision for Atif (later, not blocking): apply to become a CFA Institute Prep Provider (needs charterholder tutors and yearly updates) or stay independent. Recommendation: stay independent for launch.

## 3. What is different in the product

| Area | SAT/GRE/GMAT today | CFA L1 needs |
|---|---|---|
| Options | 4 or 5 | 3 (A, B, C). Marking already takes any option list; the question UI needs a 3-option check. |
| Mock engine | stage- or question-adaptive | **Linear**: 2 sessions x 90, optional break. `assessment/forms.py` `_modules_of` returns nothing for a section without parts/modules, so it needs a small "linear section" case (one module per session, no routing). |
| Calculator | built-in / Desmos | Financial calculator (TVM, cash flows, stats). New component, or "use your own BA II Plus" note for launch. |
| Score report | scaled score estimate | Per-topic percent correct vs a published-weight blueprint, and a "readiness" band with clear "not a pass prediction" wording (invariant 9). |
| Content type | short items | Vignettes and a lot of formula maths; FSA and Ethics are case-based. |
| Learners | 13+ teens and parents | Adults, often working; no family/guardian flow. Study plans of 3 to 6 months at 300 hours (CFA Institute's commonly quoted figure; confirm before use). |

## 4. Content plan and volume

A full mock is 180 questions. To support Sprint/Prep/Mastery-style plans (2 / 4 / 6 mocks) plus topic practice:

| Piece | First release | Full course |
|---|---|---|
| Question bank | 1,200 items (enough for 3 mocks + practice) | 3,000+ items |
| Mocks | 3 full linear mocks (540 unique items, topic weights at mid-range) | 6 mocks |
| Lessons | 1 per skill: 28 | 2-3 per skill: about 70 |
| Flashcards | 4 decks: formulas, Ethics Standards, FSA ratios, fixed-income terms | 10 decks |
| Videos | 10 concept videos (TVM, duration, DDM, parity, ratios) | 1 per skill |

Item mix per mock follows 2027 mid-range weights: Ethics 22, QM 22, Econ 13, FSA 22, CF 13, Equities 22, FI 22, Derivatives 13, Alternatives 13, Portfolio 18 (= 180).

How items are made (same rules as the other banks: original, draft until a human reviews):
- **Computed templates** (about 60% of the bank): TVM, returns, statistics, bond pricing, duration, forwards and parity, NPV/IRR, ratios, DDM, CAPM. Keys computed exactly in Python; three options with the two distractors built from named mistakes (annuity due vs ordinary, Macaulay vs modified, D0 vs D1, pre-tax vs after-tax).
- **Hand-written** (about 40%): Ethics cases, FSA judgement items, governance, alternatives, behavioural finance. Author key plus an independent blind solve, as for GRE/GMAT verbal.
- **Reviewer**: a CFA charterholder (or Level III candidate) should review before anything is approved. This is the one exam where AI review alone is not enough to sign off: Ethics answers turn on fine readings of the Standards.

## 5. Build order

1. **Done now (2026-11-11, branch only):** registry entry existed; this plan; `content/cfa-l1/blueprint/` with `test_structure.json`, `official_profile.json` (2026 and 2027 weights, provider rules), `skills.json` (28 Examutor skills), `source_register.json`.
2. Engine: linear section form builder, 3-option question UI check, per-topic report. Small, reuses the SAT/GRE runner.
3. Computed template bank for QM, FI, DER, CF, EQ, PC (about 700 items), then Ethics and FSA hand-written sets (about 500), blind solves.
4. Lessons (28) and 4 flashcard decks; financial-calculator help pages.
5. Charterholder review, then mocks 1-3 assembled and checked against the topic weights.
6. Atif decides naming CFA publicly (`listed: true`) and pricing.

Open questions for Atif: who reviews (charterholder), build for 2027 only (recommended) or also 2026, independent vs Prep Provider, and whether CFA comes before or after making GRE/GMAT live.

Sources: [CFA Institute Level I exam page](https://www.cfainstitute.org/programs/cfa-program/candidate-resources/level-i-exam), [CFA Institute prep providers page](https://www.cfainstitute.org/programs/cfa/prep-providers), [learnsignal: 2027 weight changes](https://www.learnsignal.com/blog/cfa-level-1-2027-weight-changes/), [learnsignal: exam windows and deferral](https://www.learnsignal.com/blog/cfa-exam-windows-and-deferral-policy-2026/).
