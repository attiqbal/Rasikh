# GRE and GMAT score estimates (design draft, 2026-11-09)

Status: design only. Nothing here is built, and any method needs Atif's approval before it is used (see `SCORING_POLICY.md`). Scores are always shown as an Examutor estimate, never as an official or predicted score, and learners are never asked for official scores.

## Principles (same as the SAT)

- Deterministic server code decides routing and scores; no LLM does (invariant 1).
- Every method has a version string stored on every result (invariant 3). Proposed names: `gre-route-v0`, `gre-estimate-v0`, `gmat-route-v0`, `gmat-estimate-v0`.
- Server time is the only clock (invariant 5); each GRE part and each GMAT section has its own server deadline.

## GRE

- **Scale shown:** estimated range on 130 to 170 for Verbal and for Quantitative. Analytical Writing is self-assessed on a 0 to 6 rubric in half-point steps and is not part of any estimate.
- **Routing:** part 1 is a fixed average-difficulty set. Part 2 tier (easier, average, harder) by number correct in part 1; cut points are Examutor's own and must be published in the method version, not copied from ETS.
- **Estimate:** a lookup from (part 1 correct, part 2 tier, part 2 correct) to a range. Table starts as a transparent logistic model over item difficulty bands and is recalibrated from response logs once there are enough students. Until then the label reads "rough estimate, wide range".

## GMAT

- **Scale shown:** per-section estimate on 60 to 90 and a total on 205 to 805 in steps of 10, as a range, labelled as an estimate.
- **Routing:** question-level. Start at medium; move one difficulty band up after a correct answer and down after a wrong one, within bank limits. The rule is deterministic and versioned.
- **Edits:** up to three answers may be changed during review. The server applies edits only inside the section deadline and re-scores from the final answers.
- **Estimate:** based on final answers weighted by the difficulty of items answered, mapped to the scale by a versioned table. Same recalibration plan as the GRE.

## Needed from Atif before build

Approval of the routing rules above, confirmation of the unverified scale facts on the official sites, and the item volume at which an estimate may be shown (proposed: no estimate until each skill has 20 reviewed items and the bank passes the launch bar).
