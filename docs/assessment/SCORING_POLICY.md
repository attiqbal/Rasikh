# Scoring policy

## How the official Digital SAT is scored (from College Board, accessed 2026-10-30)
Source: https://satsuite.collegeboard.org/scores/what-scores-mean/how-scores-calculated

- Scale: total 400-1600; each section (Reading and Writing, Math) 200-800.
- Not a simple raw score. Scores depend on characteristics of the questions answered correctly, such as difficulty, and on the likelihood that a student's answer pattern reflects guessing. Two students with the same number correct can get different section scores.
- Uses item response theory (IRT). The specific model, parameters and conversion are not published.
- Section score reflects all questions across both modules. Module 2 routing does not cap the score: a range of section scores is possible whichever Module 2 a student sees.
- Each module has 2 unscored pretest questions (so 27 per Reading and Writing module and 22 per Math module include 2 unscored each). Pretest answers do not affect scores.
- No penalty for wrong answers; guessing beats leaving blank. (Guessing patterns are considered by the model.)
- College and Career Readiness benchmarks: 480 Reading and Writing, 530 Math.

## What Examutor does (and does not) do
- No official conversion table exists publicly. Examutor will not publish one or imply equivalence.
- Version 1 reports: number correct per module and domain, per-skill evidence with "not enough evidence" warnings, and difficulty-aware breakdowns. No 400-1600 number.
- A provisional estimate is allowed only after: (1) a defined method (for example a simple 2-parameter IRT fit to Examutor's own pilot data), (2) calibrated item parameters from at least a few hundred responses per item, (3) psychometric review, (4) a labelled range with uncertainty, never a single number.
- Every scoring method is versioned and stored with each report; every change ships with fixture tests.
- Practice adaptation and exam-module routing stay separate code paths.
- Unscored pretest items are modelled in Examutor's mock exams as "field-test" items: delivered, recorded for statistics, excluded from the score.

## Design
How Examutor marks, routes and (later) estimates scores, with the validation gates and calibration plan: `docs/assessment/SCORING_MODEL.md`.
