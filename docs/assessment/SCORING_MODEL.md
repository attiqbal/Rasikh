# Scoring model: how Examutor grades a mock exam (design, draft)

Status: proposal for Atif's approval, 2026-10-30. Builds on `SCORING_POLICY.md` (what College Board publishes and what Examutor will not claim) and `docs/product/test-day-simulation.md` (exam flow).

## 0. Goal and honesty rule
Grade Examutor mock exams the way the Digital SAT is graded, as far as that is publicly known, and be open about what is an approximation.

College Board publishes the shape of its scoring but not the formula, item parameters, routing thresholds or conversion tables. Examutor does not invent any of those, does not claim its numbers are official, and labels every scaled number "Examutor estimate, not an official SAT score" (invariant 9). Until the estimate is validated with student data (section 6), reports show correct counts per section, module, domain and skill, which is the existing decision.

## 1. What the real test does (publicly known) and what Examutor copies
Sources: [S1], [S2], [S3]. Paraphrased; no College Board text copied.

| Real Digital SAT | Examutor mock | Status |
| --- | --- | --- |
| Total 400-1600 = Reading and Writing 200-800 + Math 200-800 | Same scale and sum, labelled as an estimate | Copy; estimate shown only after section 6 gates |
| Multistage adaptive: Module 1 mixed difficulty; Module 2 easier or harder based on Module 1 | Same structure: each form has Module 1 plus easier and harder Module 2 per section | Copy |
| Routing thresholds not published | Examutor's own versioned routing policy (section 3) | Approximate, labelled |
| IRT scoring; same raw score can give different scaled scores; difficulty matters | IRT model fitted to Examutor data (section 5) | Approximate |
| Scoring considers whether an answer pattern looks like guessing | A lower-asymptote ("guessing") parameter on multiple-choice items | Approximate |
| Section score uses both modules; the easier Module 2 does not cap the score, and seeing the harder one gives no advantage by itself | IRT scoring uses all scored answers in both modules, so the route only matters through the items answered | Copy |
| 2 unscored pretest questions per module, indistinguishable from others | 2 pretest slots per module, excluded from score, used to calibrate new items | Copy |
| No penalty for wrong answers; blank = wrong | Same; blank and wrong both score 0 | Copy |
| Readiness benchmarks: 480 R&W, 530 Math | Shown as reference lines once estimates exist | Copy, cited |

## 2. Step 1: mark the answers (deterministic, server-side)
Runs in the `scoring` module as a pure function (invariant 1) after the module closes.
- Multiple choice: correct if the chosen letter equals the key of the item version served.
- Student-produced response: normalise (trim spaces; accept equivalent forms such as `0.5`, `.5`, `1/2`; reject entries breaking the length rules), then compare with `accepted_answers`. Normalisation rules are versioned (`spr_normaliser_version`).
- Pretest items: marked and stored for statistics, `is_pretest = true`, excluded from every score and count shown to the student.
- Omitted = incorrect. No negative marking.
- Output per item: `correct`, `scored` (false for pretest), item version, key version.

## 3. Step 2: route Module 2 (versioned policy)
Routing happens when Module 1 closes, using only scored Module 1 items.

**`routing-v1` (launch, before calibration data):** raw-score threshold.
- R&W: harder Module 2 if at least 15 of 25 scored Module 1 items are correct; otherwise easier.
- Math: harder Module 2 if at least 12 of 20; otherwise easier.
- 60% is a starting guess by Examutor, not a College Board number. It is stored as policy data, not hard-coded, and shown in results ("you were routed to the harder second module under Examutor's routing rule").

**`routing-v2` (after item calibration):** estimate ability (theta) from Module 1 with the calibrated model, and route to the harder module when theta exceeds the point where the two Module 2 variants give equal measurement information. This mirrors the purpose of adaptive routing (measure each student precisely) without guessing College Board's cut.

Each module attempt stores `routing_policy_version`, the inputs (scored correct count or theta) and the chosen variant (invariant 3).

## 4. Step 3: what the student sees, by stage
| Stage | When | Report shows |
| --- | --- | --- |
| **S0: counts** (now, `score-method-raw-v1`) | From launch | Correct out of scored questions per section and module; route taken; per-domain and per-skill correct counts with "not enough evidence" when a skill has fewer than 3 items; time per question; review of each item. No 400-1600 number. |
| **S1: linked estimate** (`score-method-link-v1`) | After the section 6 gates pass for a form | S0 plus a section score range per form and route, from a linking table (section 5.2), labelled estimate |
| **S2: IRT estimate** (`score-method-irt-v1`) | After item calibration and validation | S0 plus an IRT-based section range and total range, labelled estimate |

The estimate is always a range, for example "Math: about 590 to 650 (Examutor estimate, not an official SAT score)". The range is the estimate plus or minus one standard error, rounded to the nearest 10 and clamped to 200-800. The total range comes from the combined error of the two sections, not by adding the ends.

## 5. The estimation methods
### 5.1 Why not a made-up table now
A raw-to-scaled table today would only be a guess dressed as a score, because Examutor items have no measured difficulty yet. That is why S0 has no number. The estimate needs two kinds of data: how hard each Examutor item really is (calibration), and how Examutor's scale lines up with the real SAT scale (linking).

### 5.2 Linking to the real scale (needed by both S1 and S2)
Examutor cannot use College Board's conversion, but students can tell us their official results. Ask, opt-in, for:
- the section scores from an official College Board full-length practice test taken in Bluebook in the last 30 days, or
- their actual SAT section scores, if they test within 60 days of an Examutor mock.

Self-reported scores are noisy, so: ask only for the numbers (no screenshots or uploads of College Board material), drop impossible values (not a multiple of 10, outside 200-800), require both section scores, and check consistency against Examutor performance (drop outliers beyond 3 standard deviations of the residual).

Linking method:
- **S1 (per form and route)**: equipercentile linking of Examutor raw score (scored items, both modules) to self-reported section score, separately for each form and Module 2 route, smoothed (log-linear presmoothing). Output: a lookup table `(form, section, route, raw) -> (estimate, standard error)`. Simple, transparent and testable, but not difficulty-aware within a form.
- **S2 (IRT)**: a linear transformation from theta to the 200-800 scale, `score = A * theta + B`, fitted to the same linking sample, with the error band from the posterior standard deviation of theta times `A`.

Minimum data to switch on: at least 300 linked students per section across the forms in use, and at least 50 per form-route cell for S1 tables. Cells below that show S0 only.

Privacy: the self-reported score is personal data; it is stored with the student's consent, used only for calibration, and excluded from logs and AI prompts (invariant 8). See `docs/security/DATA_MAP.md` when implementing.

### 5.3 Item calibration (IRT)
Data comes from mock-exam responses, including the pretest slots, and from timed practice responses flagged as `exam_conditions = true`. Untimed practice and hint-assisted answers are excluded.

Model choice, by available data:
| Responses per item | Model | Note |
| --- | --- | --- |
| Under 200 | none; item not used for scoring estimates | Item can still appear in pretest slots and practice |
| 200-500 | 1PL (Rasch), difficulty only | Robust with little data |
| 500+ | 2PL (difficulty and discrimination) | Default target |
| 1,000+ and MC only | 3PL with the guessing parameter given a prior centred on 0.25 (four options); SPR items have no guessing parameter | Matches "considers guessing" in the public description |

Calibration is concurrent across forms with common (anchor) items: each mock form shares at least 20% of its scored items with another form so everything sits on one scale. Ability is estimated by EAP (expected a posteriori) with a standard normal prior, using all scored items in both modules (response-pattern scoring, so two students with the same raw score can get different estimates, as on the real test).

Tooling: fit offline with an established open-source IRT package (to be chosen at implementation, for example `mirt` in R or `girth`/`py-irt` in Python), store item parameters as a versioned `item_parameter_set`, and score online with a small pure function in `scoring` (EAP by quadrature), so the request path does not depend on the fitting library.

### 5.4 Domain and skill reporting
Domain and skill results stay as correct counts with evidence levels at every stage. They are not scaled; the official test does not report a scaled score per domain either.

## 6. Gates before any estimate is shown (S1 or S2)
All must pass, per section, and are recorded in a signed-off validation report stored with the method version:
1. Linking sample size met (section 5.2).
2. Holdout accuracy: on 20% of linked students held out, mean absolute error at most 40 points per section, and no decile of the score range with average bias beyond 30 points.
3. Reliability: marginal reliability at least 0.85 per section (S2); standard error at most 45 points across 400-700.
4. Coverage: estimates outside 300-750 are shown as "below about 300" or "above about 750" until each tail has at least 30 linked students.
5. Fixture tests for the scoring function pass (section 8).
6. Psychometric review: a person with measurement training (contractor) reviews the method and report. Named reviewer is open.
7. Atif approves switching the method on.

## 7. Calibrating over time
- **Pretest slots**: every new reviewed item is first served in pretest slots (and exam-condition practice) until it reaches 200 responses, then is calibrated and can become a scored item. This is how the real test grows its bank.
- **Recalibration**: monthly, or after every 5,000 new mock responses, whichever is later. A new `item_parameter_set` version is created, never edited in place.
- **Drift check**: anchor items whose difficulty moves more than 0.3 logits between calibrations are investigated (leaked, taught to, or mis-keyed) and dropped as anchors.
- **Item health**: the statistics in `REVIEW_WORKFLOW.md` section 9 send poor items back to review.
- **Fairness**: differential item functioning checks need demographic data Examutor does not collect by default. Revisit only with explicit opt-in and a privacy review.
- **Old reports**: a report keeps the score method, routing policy and parameter set versions it was made with. A new version does not rewrite old reports; the student can see "rescored with the current method" side by side, clearly labelled.
- **Validation over time**: each quarter, re-run the holdout check on new linked students and publish the error internally. If accuracy drops below the gate, estimates fall back to S0 automatically.

## 8. Implementation notes and acceptance tests
Owned by `scoring` (pure functions, no I/O) with inputs from `assessment` and `question_bank` through their service interfaces.

Stored on each score report: `score_method_version`, `routing_policy_version`, `item_parameter_set_version` (S2), `linking_table_version` (S1/S2), `spr_normaliser_version`, `spec_version`, plus every raw count used.

Fixture tests:
- Pretest answers never change any score or count.
- Blank and wrong give the same result; no negative marking.
- Same responses, same versions, same result (deterministic).
- Routing at the threshold boundary (14, 15 and 16 of 25 for R&W) goes the documented way.
- S1 table lookup is monotone in raw score within each form and route.
- S2: an all-correct pattern scores above an all-wrong pattern; flipping one answer from wrong to right never lowers the estimate; estimates are clamped to 200-800 and rounded to 10; total equals the sum of section estimates.
- Every report for a method without passed gates carries no scaled number.
- Every scaled number carries the estimate label.

## 9. Decisions for Atif
1. Approve the staged plan: counts now, linked estimate (S1) when data allows, IRT estimate (S2) later. (Recommended.)
2. Approve asking students, opt-in, for their official practice or real SAT section scores to build the link. Without this there is no honest way to show a 400-1600 number.
3. `routing-v1` threshold of 60% of scored Module 1 items. Changeable later without code.
4. Hiring a psychometric reviewer (a few days of contract work) before the first estimate goes live.

## Sources
- [S1] College Board, How scores are calculated, https://satsuite.collegeboard.org/scores/what-scores-mean/how-scores-calculated (accessed 2026-10-30)
- [S2] College Board International, Format, digital content and scoring, https://international.collegeboard.org/toolkit/sat-policy/understanding-sat/format-digital-content-scoring (accessed 2026-10-30): multistage adaptive design; IRT named without a specific model; students are not advantaged merely by seeing the harder module.
- [S3] College Board, Test structure, https://satsuite.collegeboard.org/sat/whats-on-the-test/structure (accessed 2026-10-30)
- General IRT method (not SAT-specific): standard psychometrics texts, e.g. de Ayala, *The Theory and Practice of Item Response Theory*; Kolen and Brennan, *Test Equating, Scaling, and Linking* (equipercentile linking).

The specific IRT model, cut scores and conversion College Board uses are not public; nothing here claims to reproduce them.
