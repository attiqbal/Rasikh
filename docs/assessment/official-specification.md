# Official Digital SAT specification (working record)

Accessed: 2026-10-30. Source: College Board, fetched directly.
Spec version label: `cb-2026-10-30` (re-verify before building the simulator and again before launch).

## Verified from official pages
Source: https://satsuite.collegeboard.org/sat/whats-on-the-test/structure

| Item | Value |
| --- | --- |
| Sections | Reading and Writing; Math |
| Reading and Writing | 64 min, two 32-min modules, 54 questions |
| Math | 70 min, two 35-min modules, 44 questions |
| Break | 10 min between sections |
| Total | 134 min, 98 questions |
| Adaptivity | Module 1 mixes easy/medium/hard; Module 2 is more or less difficult depending on Module 1 performance |
| Formats | Mostly multiple choice; some Math questions are student-produced responses |

Source: https://satsuite.collegeboard.org/sat/whats-on-the-test/math/overview

| Math domain | Question count stated on page |
| --- | --- |
| Algebra | 13-15 |
| Advanced Math | 13-15 |
| Problem-Solving and Data Analysis | 5-7 |
| Geometry and Trigonometry | 5-7 |

Each Math module mixes all four domains, ordered easiest to hardest. About 30% of questions are in context (science, social studies, real-world). The page does not say whether the counts are per module or per test; treat as UNVERIFIED until confirmed.

## Verified 2026-10-30 (second pass)
Sources: [How scores are calculated](https://satsuite.collegeboard.org/scores/what-scores-mean/how-scores-calculated), [Bluebook test directions](https://satsuite.collegeboard.org/media/pdf/english-sat-test-directions-bb.pdf), [SAT Weekend proctor manual](https://satsuite.collegeboard.org/media/pdf/sat-proctor-manual.pdf).

| Item | Value |
| --- | --- |
| Questions per module | R&W 27, Math 22 |
| Scored vs pretest | Each module: 2 unscored pretest questions; the rest (25 R&W, 20 Math) are scored |
| Score scale | 400-1600 total, 200-800 per section, IRT-based |
| Break | Starts automatically; cannot be started or ended early; student presses a button to continue |
| Timeout | Module ends automatically at zero; no return to an earlier module |
| SPR entry | Up to 5 characters positive, 6 negative (minus counts); no %, $ or commas |

Test-day experience and how Examutor simulates it: `docs/product/test-day-simulation.md`.

## Which format to build
Build the adaptive Digital SAT (Bluebook): 98 questions, 134 minutes, 32 and 35 minute modules. The practice-test PDFs supplied on 2026-10-30 are the non-adaptive paper form of the same content (R&W 2 x 33 questions at 39 min, Math 2 x 27 at 43 min, 120 questions). Their counts and timings must not be used for the simulator. They also confirm, for that form: calculator permitted on all Math questions, a reference sheet is provided, and R&W questions are four-option multiple choice.
The earlier pencil-and-paper SAT (pre-digital) is out of scope.

## Tools (from the College Board assessment framework)
Built-in Desmos calculator (scientific and graphing) for the whole Math section; a list of common formulas is available. Desmos licensing for Examutor is still open.

## Verified 2026-10-30 (scoring page)
Source: https://satsuite.collegeboard.org/scores/what-scores-mean/how-scores-calculated
Score scale is 400-1600 total and 200-800 per section. Each module has 2 unscored pretest questions. See docs/assessment/SCORING_POLICY.md.

## NOT yet verified (must resolve before the simulator is built)
- Share of student-produced responses.
- Calculator policy and whether Desmos embedding needs a licence.
- Math reference sheet content.
- Reading and Writing domain question counts.
- Where pretest items sit within a module (not published).
- Routing thresholds: NOT public. Examutor uses its own labelled routing policy.

## Rule
Third-party sites (prep companies) were not used as authority. Do not invent College Board thresholds or conversion tables.
