# Question bank top-up, 2026-12-03

Goal (Atif): expand the banks and fix the thinnest spots. Original items only, every item a draft until reviewed.

## What was added (174 drafts)

| Exam | Skill | Easy | Medium | Hard |
|---|---|---|---|---|
| GRE | QR-04 Exponents and functions | 4 | 6 | 3 |
| GRE | QR-07 Fractions, decimals, estimation | 2 | 4 | 3 |
| GRE | QR-09 Quantitative comparison strategy | 2 | 5 | 4 |
| GRE | QR-10 Data interpretation sets | 4 | 3 | 1 |
| GRE | QR-11 Coordinate geometry | 2 | 6 | 0 |
| GRE | VR-04 Main idea (reading) | 0 | 1 | 3 |
| GRE | VR-07 Vocabulary in context | 1 | 9 | 2 |
| GMAT | QR-06 Mental maths and estimation | 4 | 4 | 0 |
| GMAT | VR-01 Argument structure (boldface) | 0 | 1 | 4 |
| SAT | MATH-ALG-04 Systems (easy) | 16 | 0 | 0 |
| SAT | MATH-GEO-01 Area and volume | 0 | 24 | 0 |
| SAT | MATH-GEO-02 Lines, angles, triangles | 0 | 24 | 0 |
| SAT | MATH-PSD-04 Two-variable data | 8 | 16 | 0 |
| SAT | MATH-PSD-07 Evaluating claims (easy) | 8 | 0 | 0 |

These skills were picked from a per-skill, per-band count of the whole bank (thinnest first): GRE-VR-04 hard had 3 items, GRE-QR-09 and QR-04 hard 6 to 8, SAT PSD-04 medium 0, PSD-07 easy 1, GEO-01 medium 10.

## Where the code is

- `scripts/bank/gre_gmat/quant_topup4.py` (GRE and GMAT quantitative; build asserts every key against a recomputation)
- `scripts/bank/gre_gmat/authored/gre-verbal-topup-1.json`, `gmat-cr-structure-topup.json` (hand-authored verbal)
- `scripts/bank/math_topup7.py` (SAT Math templates, wired into `gen_math.py` after all earlier batches; no existing item changed)
- Regenerate with `scripts/bank/gre_gmat/build.py` and `scripts/bank/gen_math.py`; never hand-edit the JSON.

## Checks

- Quantitative keys are recomputed in Python at build time (exact fractions, brute force); the algebraic ones were also re-solved with SymPy independently.
- Automated gates of `scripts/review/delegated_audit_gg.py` (schema, artefacts, length cues, duplicates) pass for all new GRE/GMAT items; two reading items and four vocabulary items failed the length-cue gate and were rewritten.
- SAT items use the shared hint ladders and reviewed trap codes; the test that no hint contains a digit still passes.
- Verbal keys are author keys. A blind solve by one model (Sonnet, key withheld) is recorded in the thread; no approvals were written.

## Not done, and why

- Every new item is `draft`. Nothing is approved: a second blind solver (Fable) and a human reviewer are still needed.
- GMAT Data Insights graphics (DI-03) and multi-source (DI-05) need figure rendering, and DI-03 already has 27 unapproved drafts to review first.
- CFA Level III essays are still short for every pathway (AA, ETH, PC; see `scripts/bank/cfa/bank_readiness.py`). Each essay needs gold answers and a marker evaluation, so it is its own job.
- Difficulty tags are author estimates (AI solvers judge difficulty poorly, see `BANK_EXPANSION_2026-11-12.md`).
