# GRE and GMAT question banks (draft, updated 2026-11-11)

Original Examutor items only. Nothing is copied or paraphrased from ETS, GMAC or prep-book material. Every item is `status: draft` and stays unservable until a human reviews it (`docs/assessment/REVIEW_WORKFLOW.md`). Difficulty is the author's estimate (`difficulty_basis: author`) until response data calibrates it.

## How the banks are made

- `scripts/bank/gre_gmat/build.py` writes every bank file; `--check` fails if a committed file differs (tested in `backend/tests/test_gre_gmat_bank.py`).
- **Generated maths** (`quant.py`, `di.py`): parametric templates. Keys are computed with exact fractions; data sufficiency keys are found by enumerating the cases each statement allows; two-part items assert exactly one valid pair. Three number variants per template share a `clone_group`. GRE and GMAT reuse some templates with different seeds.
- **Hand-written hard GRE maths** (`quant_hard_gre.py`): each key is re-computed in Python at build time, and the build stops if it disagrees.
- **Hand-written verbal, multi-source and verbal two-part items** (`verbal_gre.py`, `gre_rc.py`, `verbal_gmat.py`, `di_written.py`): author keys. Each needs an independent blind solve. Multi-source arithmetic is re-checked in the tests.
- **Story templates** (`quant_frames.py`, `ds_frames.py`, added 2026-11-11): each template has several wordings (different situations and question phrasing), and each wording is its own clone group, so a test can use one item per wording. Data sufficiency story keys are checked again over a much larger domain, so no answer depends on where the enumeration stops; a draw whose key changes is thrown away.
- **Second verbal batch** (`verbal_more.py`): more critical reasoning, reading passages, completions and sentence equivalence. Author keys.
- Analytical Writing: 20 original Issue prompts in `content/gre/writing/issue_prompts.json`.
- Form targets: `content/{gre,gmat}/blueprint/form_blueprint.json`. The GRE band mix matches the engine's `MIX`; a test builds 18 GRE forms from the real bank.

## GRE: 1394 items

| Skill | Name | Items | Distinct wordings | Easy | Medium | Hard | Formats |
|---|---|---|---|---|---|---|---|
| GRE-VR-01 | Text completion, one blank | 50 | 50 | 14 | 22 | 14 | multiple_choice 50 |
| GRE-VR-02 | Text completion, two or three blanks | 40 | 40 | 4 | 17 | 19 | text_completion 40 |
| GRE-VR-03 | Sentence equivalence | 48 | 48 | 9 | 23 | 16 | multi_select 48 |
| GRE-VR-04 | Main idea and detail | 32 | 25 | 19 | 13 | 0 | multiple_choice 32 |
| GRE-VR-05 | Inference and author's purpose | 43 | 25 | 1 | 25 | 17 | multiple_choice 43 |
| GRE-VR-06 | Argument evaluation | 24 | 24 | 5 | 10 | 9 | multiple_choice 24 |
| GRE-QR-01 | Arithmetic and number properties | 156 | 53 | 19 | 126 | 11 | multiple_choice 125, numeric_entry 19, quantitative_comparison 11, multi_select 1 |
| GRE-QR-02 | Ratio, percent and rates | 187 | 69 | 24 | 139 | 24 | multiple_choice 163, numeric_entry 17, quantitative_comparison 7 |
| GRE-QR-03 | Equations, inequalities and absolute value | 129 | 70 | 11 | 111 | 7 | multiple_choice 103, numeric_entry 16, quantitative_comparison 5, multi_select 5 |
| GRE-QR-04 | Exponents and functions | 45 | 24 | 14 | 22 | 9 | multiple_choice 36, numeric_entry 5, quantitative_comparison 4 |
| GRE-QR-05 | Geometry | 91 | 36 | 25 | 57 | 9 | multiple_choice 73, quantitative_comparison 11, numeric_entry 7 |
| GRE-QR-06 | Statistics, counting and probability | 151 | 50 | 14 | 127 | 10 | multiple_choice 131, numeric_entry 13, quantitative_comparison 7 |
| GRE-AW-01 | Analyze an Issue essay | 20 prompts |  | 0 | 0 | 0 |  |
| GRE-QR-07 | Fractions, decimals and estimation | 77 | 29 | 30 | 45 | 2 | multiple_choice 64, quantitative_comparison 6, numeric_entry 4, multi_select 3 |
| GRE-QR-08 | Rates, work and word problems | 156 | 72 | 6 | 110 | 40 | multiple_choice 129, numeric_entry 23, quantitative_comparison 4 |
| GRE-QR-09 | Quantitative comparison strategy | 33 | 24 | 3 | 22 | 8 | quantitative_comparison 33 |
| GRE-QR-10 | Data interpretation sets | 55 | 19 | 9 | 38 | 8 | multiple_choice 49, numeric_entry 3, multi_select 3 |
| GRE-QR-11 | Coordinate geometry and function graphs | 47 | 34 | 14 | 28 | 5 | multiple_choice 30, numeric_entry 7, quantitative_comparison 7, multi_select 3 |
| GRE-VR-07 | Vocabulary building | 30 | 30 | 5 | 13 | 12 | multiple_choice 30 |

- quantitative_reasoning: 1127 items, 480 distinct near-clone signatures; easy 169, medium 825, hard 133.
- verbal_reasoning: 267 items, 218 distinct near-clone signatures; easy 57, medium 123, hard 87.

## GMAT: 1719 items

| Skill | Name | Items | Distinct wordings | Easy | Medium | Hard | Formats |
|---|---|---|---|---|---|---|---|
| GM-QR-01 | Number properties and counting | 200 | 45 | 19 | 175 | 6 | multiple_choice 200 |
| GM-QR-02 | Percents, ratios and rates | 255 | 68 | 21 | 171 | 63 | multiple_choice 255 |
| GM-QR-03 | Equations and inequalities | 200 | 84 | 18 | 166 | 16 | multiple_choice 200 |
| GM-VR-01 | Main idea and structure | 21 | 20 | 12 | 9 | 0 | multiple_choice 21 |
| GM-VR-02 | Inference and detail | 38 | 20 | 1 | 25 | 12 | multiple_choice 38 |
| GM-VR-03 | Assumption | 31 | 31 | 6 | 15 | 10 | multiple_choice 31 |
| GM-VR-04 | Strengthen and weaken | 35 | 35 | 7 | 16 | 12 | multiple_choice 35 |
| GM-VR-05 | Flaws and evaluation | 32 | 32 | 5 | 15 | 12 | multiple_choice 32 |
| GM-DI-01 | Data sufficiency | 178 | 139 | 34 | 98 | 46 | data_sufficiency 178 |
| GM-DI-02 | Table analysis | 57 | 8 | 1 | 48 | 8 | table_analysis 57 |
| GM-DI-03 | Graphics interpretation | 40 | 5 | 8 | 24 | 8 | graphics_interpretation 40 |
| GM-DI-04 | Two-part analysis | 55 | 15 | 17 | 29 | 9 | two_part_analysis 55 |
| GM-DI-05 | Multi-source reasoning | 25 | 9 | 7 | 13 | 5 | multiple_choice 25 |
| GM-QR-04 | Word problems and rates | 240 | 77 | 10 | 182 | 48 | multiple_choice 240 |
| GM-QR-05 | Counting, probability and statistics | 219 | 45 | 12 | 199 | 8 | multiple_choice 219 |
| GM-QR-06 | Mental maths and estimation | 93 | 23 | 29 | 56 | 8 | multiple_choice 93 |

- data_insights: 355 items, 176 distinct near-clone signatures; easy 67, medium 212, hard 76.
- quantitative_reasoning: 1207 items, 342 distinct near-clone signatures; easy 109, medium 949, hard 149.
- verbal_reasoning: 157 items, 118 distinct near-clone signatures; easy 31, medium 80, hard 46.

## Mock capacity and limits

- A GRE form uses 42 items per scored section (part 1 plus both part-2 variants). The engine allows one item per near-clone signature per form, and items on one shared passage share a signature, so a form gets at most one question per passage. That is fewer passage questions than the real test; the engine thread was told.
- GMAT forms are refused by the engine until question-level routing exists. `form_blueprint.json` states the pool each section needs first (about 120 to 140 distinct items per section). GMAT Quant now has 1,200 items; the story templates raised its distinct wordings from about 70 to about 340.
- Difficulty is an author estimate. The story items are rated by a simple rule (small numbers easier; fractions, decimals or large numbers without a calculator harder), so most sit in the medium band. Hard items are the thinnest band in every section, and response data should recalibrate all of them.

## Review still needed before any item is approved

1. Blind solve of every written item (verbal, multi-source, verbal two-part, hard GRE maths) by someone who has not seen the key.
2. Subject review of generated templates: one sample per `clone_group` covers its variants.
3. Originality check of passages, arguments and Issue prompts against the official published pools.
4. Fairness and wording check (names, topics, reading load).
5. Difficulty calibration from response data once learners use them (versioned, Atif's approval to change grading).

## Update 2026-11-11: expansion batch

GRE now 1,636 items and GMAT 2,064 (tables above are from before this batch). Added: GRE Verbal batch 3 (182), hard GRE quant (60), GMAT Verbal batch 3 (214), hard GMAT quant (70), hard Data Insights (61); GRE Verbal length cue removed. Details, blind-solve results and mock capacity: `docs/assessment/EXPANSION_2026-11-11.md`.
