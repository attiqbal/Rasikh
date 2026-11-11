# Scoring model: how Examutor grades a mock exam (design, v2)

Status: revised 2026-10-30 after Atif's decision not to collect any extra student data (no self-reported official scores). Replaces v1's "linking to self-reported scores" plan. Builds on `SCORING_POLICY.md` and `docs/product/test-day-simulation.md`.

## 0. Goal and honesty rule
Grade Examutor mocks the way the Digital SAT is graded, as far as that is publicly known, without asking students for anything beyond their answers. College Board does not publish its item parameters, routing cut or conversion for the adaptive test, so every scaled number is labelled **"Examutor estimate, not an official SAT score"** (invariant 9) and shown as a range.

## 1. What the real test does and what Examutor copies
| Real Digital SAT (public) | Examutor mock | Source |
| --- | --- | --- |
| Total 400-1600 = R&W 200-800 + Math 200-800 | Same | [S1] |
| Multistage adaptive; Module 1 mixed, Module 2 easier or harder | Same, each form has both Module 2 variants | [S1], [S3] |
| Routing break point near the median section score; about half the students take each Module 2 | Routing cut computed per form so a Module 1 result at the population median routes up | [S3] p. 12 |
| IRT; same raw can give different scores; difficulty and guessing patterns matter | 3PL model, pattern scoring | [S1], [S2] |
| Section score uses both modules; route alone gives no advantage | Same (all scored answers feed one estimate) | [S2] |
| 2 unscored pretest questions per module | Same; used to collect statistics on new items | [S1] |
| No wrong-answer penalty | Same; blank = wrong = 0 | [S1] |
| Scale set on the SAT population | Prior = class of 2025 distribution (R&W mean 521, SD 121; Math 508, SD 126) | [S5] |

## 2. Step 1: mark answers (unchanged)
Pure, server-side, after module close: MC letter vs key; typed answers normalised then compared with `accepted_answers` (`spr_normaliser_version`); pretest items stored but excluded; omitted = wrong.

## 3. Step 2: route Module 2 (`routing-v2-median`)
For each form, compute the smallest Module 1 scored raw score whose estimate (summed-score EAP on that form's Module 1 items) reaches the population median section score (R&W 520, Math 490 [S5]). Students at or above it get the harder Module 2. Because the cut is derived from the form's own items, an easier Module 1 automatically gets a higher cut. The cut is stored per form and recorded on each attempt with `routing_policy_version` (invariant 3).

Simulated on the planned form design: R&W 15 of 25 scored (about 16 of 27 counting pretest items), Math 11 of 20 (about 12 of 22). Community estimates put the real cut at about 17-18 of 27 (R&W) and 12-13 of 22 (Math) [C1]-[C3]. Those claims are unverified, but ours land in the same range. Until items are calibrated, forms use `routing-v1-fraction` at 60% (15 of 25, 12 of 20), approved by Atif on 2026-11-11; the switch to this method comes after about 200 real mocks.

## 4. Step 3: the estimate (`score-estimate-anchor-v1`, `backend/app/modules/scoring/estimate.py`)
Without student-reported scores, the estimate is anchored to three public College Board sources instead:

1. **Item difficulty on the SAT scale.** Each item carries a difficulty band 1-7 (author estimate, corrected by review). On 2026-11-11 a blind solve found author bands about one band high, so drafts it rated easier were moved down one band (`scripts/review/audit_bands.py`, recorded as `difficulty_review` with `difficulty_before_audit`); approved items were left unchanged and are listed in `content/sat/review/audit_bands_held.json`. College Board's Skills Insight publishes the section-score range for each band (R&W: below 370, 370-410, 420-480, 490-540, 550-600, 610-670, 680-800; Math the same except band 3 = 420-460 and band 4 = 470-540) [S4]. An item in band k is placed so a student at that band's midpoint answers it correctly with probability `rp`.
2. **Model shape fitted to official conversion tables.** College Board publishes raw-to-scale tables for its linear practice tests [S6]. The discrimination `a` and `rp` are chosen so the model, applied to a linear form with a typical band mix, reproduces the averaged official tables for practice tests 5 to 11. Fit: `a = 1.5`, `rp = 0.55`, with a root-mean-square error of 15 points per section across the raw-score range (`scripts/scoring/fit_anchor.py`).
3. **Population prior.** Ability `theta = (score - mean) / SD` of the class of 2025, prior N(0, 1) [S5].

Scoring: 3PL (guessing floor 0.2 on four-option multiple choice, none on typed answers); EAP over all scored items in both modules; score = mean + SD x theta, rounded to 10 and clamped to 200-800; a perfect section on the harder route = 800, all wrong = 200; range = estimate plus or minus one posterior SD. Total = sum of section estimates; total range from the two section ranges.

Behaviour this gives, matching the public description:
- Two students with the same raw score can get different estimates.
- A pattern that looks like guessing (easy items missed, hard ones right) scores lower than a consistent pattern with the same raw score.
- The easier route cannot reach the top of the scale (see the simulation ceiling below), but there is no hard cap written into the code.

## 5. What students see
- Always: correct counts per section, module and domain; per-skill evidence; route taken (labelled as Examutor's rule); time per question; full review.
- **Estimated section ranges and total range**, labelled "Examutor estimate, not an official SAT score", on mock forms where every scored item has been human-reviewed for its difficulty band. On forms that are not yet reviewed, counts only.
- Diagnostics and short practice sets never show a scaled number (too few items).

## 6. Stress test of the model (simulation, `scripts/scoring/fit_anchor.py`)
3,000 simulated students per section on the planned form design (Module 1 centred on band 4; easier Module 2 centred on band 2.5; harder Module 2 centred on band 5):

| | R&W | Math |
| --- | --- | --- |
| Error of the model vs official linear tables (RMSE) | 15 points | 15 points |
| Routing cut (scored Module 1) | 15 of 25 | 11 of 20 |
| Best estimate reachable on the easier route | 610 | 580 |
| Mean error vs simulated true score | 28 points | 30 points |
| Share of true scores inside the shown range | 69% | 69% |

The easier-route ceiling (580-610) agrees with community reports of about 560-650 [C1]-[C4]. The 69% coverage is what a one-SD range should give, so the range is honest about its width (about plus or minus 30-40 points).

Limits, stated plainly: the simulation assumes items behave as their bands say. Real error will be larger until the bands are checked with response data (section 7). Official linear tables measure a different (paper, linear) form; they constrain the model's shape, not Examutor's items.

## 7. Calibrating over time (answers only, no extra personal data)
Students' answers are already collected to run the mock, so calibration needs nothing more.
- **Pretest slots**: new reviewed items are served unscored first. After 200 responses, their difficulty is estimated with all other parameters fixed and becomes usable for scoring.
- **Recalibration** monthly or every 5,000 mock responses: re-estimate item difficulty (and later discrimination) with the band-based values as Bayesian priors. The scale stays anchored because the average of item difficulties within each band is held to that band's Skills Insight position (no drift of the whole scale).
- **Population drift check**: Examutor's students are not the SAT population, so the prior is never re-fitted to them; it stays the published SAT distribution.
- **Item health** (see `REVIEW_WORKFLOW.md` section 9): items whose observed difficulty contradicts their band by more than one band go back to review.
- **Versioning**: every report stores `score_method_version`, `routing_policy_version`, `item_parameter_set_version`, `anchors_version` (`content/sat/scoring/official_anchors.json`) and `spr_normaliser_version`. New versions never rewrite old reports.
- **Re-anchoring**: when College Board publishes new practice-test scoring guides or a new annual report, refresh `official_anchors.json`, re-run the fit, and ship as a new method version.

## 8. Acceptance tests
In `backend/tests/test_score_estimate.py` (passing): deterministic and versioned; scores in 200-800 and rounded to 10, range contains the estimate; all right on the harder route = 800, all wrong = 200, all right on the easier route below 800; one more correct answer never lowers the estimate; guessing-like pattern scores lower; typed answers have no guessing floor; routing cut strictly inside the raw range. Still to write with the exam engine: pretest answers never change any score; blank equals wrong.

## Sources
- [S1] College Board, How scores are calculated, https://satsuite.collegeboard.org/scores/what-scores-mean/how-scores-calculated
- [S2] College Board International, Format, digital content and scoring, https://international.collegeboard.org/toolkit/sat-policy/understanding-sat/format-digital-content-scoring
- [S3] College Board, Assessment Framework for the Digital SAT Suite (routing near the median, pp. 10-13), https://satsuite.collegeboard.org/media/pdf/assessment-framework-for-digital-sat-suite.pdf
- [S4] College Board, Skills Insight for the Digital SAT Suite (score bands), https://satsuite.collegeboard.org/media/pdf/skills-insight-digital-sat-suite.pdf
- [S5] College Board, SAT Suite of Assessments Annual Report 2025, total group, https://reports.collegeboard.org/media/pdf/2025-total-group-sat-suite-of-assessments-annual-report%20ADA-v0.2.pdf
- [S6] College Board scoring guides for SAT Practice Tests 5-11 (nondigital format; supplied by Atif, test 4's table could not be parsed), e.g. https://satsuite.collegeboard.org/media/pdf/scoring-sat-practice-test-5-digital.pdf
- [C1] LearnQ, SAT score ceiling, https://blogs.learnq.ai/sat-score-ceiling/
- [C2] realsatscorecalculator.com, https://realsatscorecalculator.com/
- [C3] satcalculator.co, adaptive scoring simulation, https://satcalculator.co/digital-sat-score-calculator
- [C4] North American Tutors, The Module 2 cliff, https://www.northamericantutors.com/blogs/the-module-2-cliff-why-your-sat-score-dropped-80-points-despite-acing-module-1

Community sources [C*] are prep companies and student reports; they were used only as a sanity check. Student forums such as Reddit could not be read directly from this environment, and the prep-site figures repeat the same forum-derived estimates. All accessed 2026-10-30. Only derived numbers are stored; no College Board question content.
