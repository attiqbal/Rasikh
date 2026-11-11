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
- Reports always show number correct per module and domain and per-skill evidence with "not enough evidence" warnings.
- Decided 2026-10-30 (Atif): no extra student data is collected for scoring (no self-reported official scores). Mock exams on fully reviewed forms show an estimated 200-800 range per section and a total range, from the method in `SCORING_MODEL.md`, labelled "Examutor estimate, not an official SAT score". Diagnostics and practice sets show no scaled number.
- The estimate is anchored to public College Board data (Skills Insight bands, practice-test conversion tables, annual report) and is refined with Examutor's own response data over time. It is always a labelled range, never a single number.
- Every scoring method is versioned and stored with each report; every change ships with fixture tests.
- Practice adaptation and exam-module routing stay separate code paths.
- Module 2 cut (decided 2026-11-11, Atif): `routing-v1-fraction` with 60% of scored Module 1 questions (15 of 25 R&W, 12 of 20 Math) is approved for launch. It is recalibrated with the median method (`routing-v2-median`) once about 200 real mocks are in; the new cut ships as a new policy version and old attempts keep theirs.
- Unscored pretest items are modelled in Examutor's mock exams as "field-test" items: delivered, recorded for statistics, excluded from the score.

## Design
How Examutor marks, routes and (later) estimates scores, with the validation gates and calibration plan: `docs/assessment/SCORING_MODEL.md`.
