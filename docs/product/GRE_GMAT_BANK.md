# GRE and GMAT question banks (draft, 2026-11-10)

Original Examutor items only. Nothing is copied or paraphrased from ETS, GMAC or prep-book material. Every item is `status: draft` and stays unservable until a human reviews it (`docs/assessment/REVIEW_WORKFLOW.md`). Difficulty is the author's estimate (`difficulty_basis: author`) until response data calibrates it.

## How the banks are made

- `scripts/bank/gre_gmat/build.py` writes every bank file; `--check` fails if a committed file differs (tested in `backend/tests/test_gre_gmat_bank.py`).
- **Generated maths** (`quant.py`, `di.py`): parametric templates. Keys are computed with exact fractions; data sufficiency keys are found by enumerating the cases each statement allows; two-part items assert exactly one valid pair. Three number variants per template share a `clone_group`. GRE and GMAT reuse some templates with different seeds.
- **Hand-written hard GRE maths** (`quant_hard_gre.py`): each key is re-computed in Python at build time, and the build stops if it disagrees.
- **Hand-written verbal, multi-source and verbal two-part items** (`verbal_gre.py`, `gre_rc.py`, `verbal_gmat.py`, `di_written.py`): author keys. Each needs an independent blind solve. Multi-source arithmetic is re-checked in the tests.
- Analytical Writing: 20 original Issue prompts in `content/gre/writing/issue_prompts.json`.
- Form targets: `content/{gre,gmat}/blueprint/form_blueprint.json`. The GRE band mix matches the engine's `MIX`; a test builds 18 GRE forms from the real bank.

## GRE: 590 items

| Skill | Name | Items | Easy | Medium | Hard | Formats |
|---|---|---|---|---|---|---|
| GRE-VR-01 | Text completion, one blank | 32 | 10 | 13 | 9 | multiple_choice 32 |
| GRE-VR-02 | Text completion, two or three blanks | 30 | 4 | 14 | 12 | text_completion 30 |
| GRE-VR-03 | Sentence equivalence | 32 | 8 | 14 | 10 | multi_select 32 |
| GRE-VR-04 | Main idea and detail | 27 | 17 | 10 | 0 | multiple_choice 27 |
| GRE-VR-05 | Inference and author's purpose | 36 | 1 | 22 | 13 | multiple_choice 36 |
| GRE-VR-06 | Argument evaluation | 24 | 5 | 10 | 9 | multiple_choice 24 |
| GRE-QR-01 | Arithmetic and number properties | 40 | 14 | 15 | 11 | multiple_choice 22, quantitative_comparison 11, numeric_entry 6, multi_select 1 |
| GRE-QR-02 | Ratio, percent and rates | 35 | 17 | 9 | 9 | multiple_choice 21, numeric_entry 7, quantitative_comparison 7 |
| GRE-QR-03 | Equations, inequalities and absolute value | 33 | 11 | 15 | 7 | multiple_choice 17, numeric_entry 6, quantitative_comparison 5, multi_select 5 |
| GRE-QR-04 | Exponents and functions | 29 | 14 | 6 | 9 | multiple_choice 20, numeric_entry 5, quantitative_comparison 4 |
| GRE-QR-05 | Geometry | 47 | 20 | 18 | 9 | multiple_choice 29, quantitative_comparison 11, numeric_entry 7 |
| GRE-QR-06 | Statistics, counting and probability | 39 | 14 | 15 | 10 | multiple_choice 23, numeric_entry 9, quantitative_comparison 7 |
| GRE-AW-01 | Analyze an Issue essay | 20 prompts | 0 | 0 | 0 |  |
| GRE-QR-07 | Fractions, decimals and estimation | 29 | 12 | 15 | 2 | multiple_choice 16, quantitative_comparison 6, numeric_entry 4, multi_select 3 |
| GRE-QR-08 | Rates, work and word problems | 36 | 6 | 18 | 12 | multiple_choice 22, numeric_entry 10, quantitative_comparison 4 |
| GRE-QR-09 | Quantitative comparison strategy | 33 | 3 | 22 | 8 | quantitative_comparison 33 |
| GRE-QR-10 | Data interpretation sets | 23 | 9 | 9 | 5 | multiple_choice 17, numeric_entry 3, multi_select 3 |
| GRE-QR-11 | Coordinate geometry and function graphs | 35 | 12 | 18 | 5 | multiple_choice 18, numeric_entry 7, quantitative_comparison 7, multi_select 3 |
| GRE-VR-07 | Vocabulary building | 30 | 5 | 13 | 12 | multiple_choice 30 |

- quantitative_reasoning: 379 items, 199 distinct near-clone signatures; easy 132, medium 160, hard 87.
- verbal_reasoning: 211 items, 170 distinct near-clone signatures; easy 50, medium 96, hard 65.

## GMAT: 417 items

| Skill | Name | Items | Easy | Medium | Hard | Formats |
|---|---|---|---|---|---|---|
| GM-QR-01 | Number properties and counting | 26 | 11 | 9 | 6 | multiple_choice 26 |
| GM-QR-02 | Percents, ratios and rates | 27 | 12 | 9 | 6 | multiple_choice 27 |
| GM-QR-03 | Equations and inequalities | 44 | 17 | 18 | 9 | multiple_choice 44 |
| GM-VR-01 | Main idea and structure | 16 | 10 | 6 | 0 | multiple_choice 16 |
| GM-VR-02 | Inference and detail | 28 | 1 | 18 | 9 | multiple_choice 28 |
| GM-VR-03 | Assumption | 21 | 4 | 9 | 8 | multiple_choice 21 |
| GM-VR-04 | Strengthen and weaken | 25 | 5 | 10 | 10 | multiple_choice 25 |
| GM-VR-05 | Flaws and evaluation | 22 | 4 | 9 | 9 | multiple_choice 22 |
| GM-DI-01 | Data sufficiency | 43 | 19 | 18 | 6 | data_sufficiency 43 |
| GM-DI-02 | Table analysis | 22 | 1 | 18 | 3 | table_analysis 22 |
| GM-DI-03 | Graphics interpretation | 15 | 3 | 9 | 3 | graphics_interpretation 15 |
| GM-DI-04 | Two-part analysis | 25 | 7 | 14 | 4 | two_part_analysis 25 |
| GM-DI-05 | Multi-source reasoning | 25 | 7 | 13 | 5 | multiple_choice 25 |
| GM-QR-04 | Word problems and rates | 30 | 6 | 15 | 9 | multiple_choice 30 |
| GM-QR-05 | Counting, probability and statistics | 27 | 12 | 9 | 6 | multiple_choice 27 |
| GM-QR-06 | Mental maths and estimation | 21 | 12 | 9 | 0 | multiple_choice 21 |

- data_insights: 130 items, 70 distinct near-clone signatures; easy 37, medium 72, hard 21.
- quantitative_reasoning: 175 items, 72 distinct near-clone signatures; easy 70, medium 69, hard 36.
- verbal_reasoning: 112 items, 83 distinct near-clone signatures; easy 24, medium 52, hard 36.

## Mock capacity and limits

- A GRE form uses 42 items per scored section (part 1 plus both part-2 variants). The engine allows one item per near-clone signature per form, and items on one shared passage share a signature, so a form gets at most one question per passage. That is fewer passage questions than the real test; the engine thread was told.
- GMAT forms are refused by the engine until question-level routing exists. `form_blueprint.json` states the pool each section needs first (about 120 to 140 distinct items per section). GMAT Quant has 168 items but only about 70 distinct wordings, so it needs more templates or written items before GMAT mocks open.
- GRE hard Quant is the thinnest band; 34 hand-written hard items were added for it.

## Review still needed before any item is approved

1. Blind solve of every written item (verbal, multi-source, verbal two-part, hard GRE maths) by someone who has not seen the key.
2. Subject review of generated templates: one sample per `clone_group` covers its variants.
3. Originality check of passages, arguments and Issue prompts against the official published pools.
4. Fairness and wording check (names, topics, reading load).
5. Difficulty calibration from response data once learners use them (versioned, Atif's approval to change grading).
