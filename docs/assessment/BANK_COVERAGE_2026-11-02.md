# Question bank coverage against the study plans (2026-11-02)

Status: audit and top-up plan. Counts are draft items (none are human-reviewed). Written for the paid study plans proposal (`docs/product/STUDY_PLANS.md`, PR #50), which says Reading and Writing is thin in places.

## 1. How much one Mastery student uses

The 6-month Mastery plan schedules about 2,000 to 2,500 practice questions, 5 mocks and 8 domain quizzes. A student should not meet the same item twice, except deliberate "twin" retries after a miss. The estimate per skill:

- **Learn phase floor: 50 items per skill.** Each skill gets checkpoint (5), two exercise sets (about 15 each), trap drill (5) and an end-of-skill quiz (about 8), plus a few for test-out checkpoints.
- **Quiz hold-back: 4 per skill**, kept out of practice so the weekly quiz measures and does not repeat.
- **Mixed practice and mocks by official share.** Of about 1,125 practice items per section, what is left after the floor is spread by each skill's share of the real test (from `content/sat/blueprint/official_profile.json` for R&W, domain weights for Math). Five mocks add 5 x 54 items per section, by the same shares.

This is one student. Different students may overlap, so the targets are a minimum, not a ceiling. Mock forms do not yet exclude items a student has seen in practice; the planner should do that once plans are built.

## 2. Counts and gaps (draft items, updated 2026-11-04 after batch 11 and the public-domain set in `rw-open-public-domain.json`)

"Hard" = author difficulty 6 or 7 on the 1 to 7 band scale.

| Skill | Name | Items | Hard | Mastery needs | Gap |
| --- | --- | ---: | ---: | ---: | ---: |
| RW-CAS-01 | Words in context | 178 | 56 | 178 | 0 |
| RW-CAS-02 | Text structure and purpose | 142 | 61 | 142 | 0 |
| RW-CAS-03 | Cross-text connections | 68 | 20 | 68 | 0 |
| RW-EOI-01 | Transitions | 152 | 46 | 152 | 0 |
| RW-EOI-02 | Rhetorical synthesis | 152 | 74 | 152 | 0 |
| RW-IAI-01 | Central ideas and details | 104 | 32 | 104 | 0 |
| RW-IAI-02 | Command of evidence: textual | 113 | 49 | 113 | 0 |
| RW-IAI-03 | Command of evidence: quantitative | 105 | 45 | 105 | 0 |
| RW-IAI-04 | Inferences | 111 | 42 | 111 | 0 |
| RW-SEC-01 | Boundaries | 157 | 51 | 157 | 0 |
| RW-SEC-02 | Form, structure and sense | 157 | 50 | 157 | 0 |
| MATH-ADV-01 | Equivalent expressions | 150 | 20 | 106 | 0 |
| MATH-ADV-02 | Nonlinear equations and systems | 350 | 210 | 106 | 0 |
| MATH-ADV-03 | Nonlinear functions | 212 | 46 | 106 | 0 |
| MATH-ALG-01 | Linear equations in one variable | 110 | 20 | 85 | 0 |
| MATH-ALG-02 | Linear equations in two variables | 110 | 20 | 85 | 0 |
| MATH-ALG-03 | Linear functions | 134 | 20 | 85 | 0 |
| MATH-ALG-04 | Systems of two linear equations | 85 | 15 | 85 | 0 |
| MATH-ALG-05 | Linear inequalities | 85 | 45 | 85 | 0 |
| MATH-GEO-01 | Area and volume | 100 | 20 | 71 | 0 |
| MATH-GEO-02 | Lines, angles and triangles | 90 | 12 | 71 | 0 |
| MATH-GEO-03 | Right triangles and trigonometry | 95 | 20 | 71 | 0 |
| MATH-GEO-04 | Circles | 70 | 30 | 71 | 1 |
| MATH-PSD-01 | Ratios, rates, proportions and units | 80 | 20 | 64 | 0 |
| MATH-PSD-02 | Percentages | 86 | 20 | 64 | 0 |
| MATH-PSD-03 | One-variable data | 105 | 20 | 64 | 0 |
| MATH-PSD-04 | Two-variable data | 68 | 10 | 64 | 0 |
| MATH-PSD-05 | Probability | 75 | 25 | 64 | 0 |
| MATH-PSD-06 | Inference from samples, margin of error | 65 | 30 | 64 | 0 |
| MATH-PSD-07 | Evaluating statistical claims | 65 | 30 | 64 | 0 |

**Totals:** R&W and Math both meet the Mastery counts (batch 6 closed the six Math gaps).

## 3. What this means

1. **Every R&W skill is short for Mastery**, not only the four named in the plans doc. The whole R&W bank (about 680) is under half of what one Mastery student uses (about 1,440). Prep (1,300 to 1,600 questions in total, so about 750 R&W with 3 mocks) is close to what exists now.
2. **Hard R&W items were scarce.** Before batch 4, Words in context had none and Boundaries had 1; batch 4 adds 57 hard items across the three skills. Module 2 "harder" practice in Mastery phase E needs them.
3. **Math is deep but uneven.** Totals now meet Mastery for every skill (batch 6). Math items are parametric drills (`tier: drill`). Batch 12 gave the six skills that had no hard items 20 each at bands 6 and 7 (`scripts/bank/math_hard4.py`); PSD-04, GEO-02 and ALG-04 still have the fewest hard items.
4. **Review is still the gate.** Every new item is a draft until it passes the blind solve and human review (`docs/assessment/REVIEW_WORKFLOW.md`).

## 4. Sources

- **Original writing** is the main source, as before.
- **Public-domain literature (new, usable).** Short word-for-word excerpts and quotations from novels published 1811 to 1914 by authors who died before 1940 (Austen, Melville, Chesterton). The real test uses literary excerpts of this kind, so these make more authentic literary items. Registered as `public-domain-literature` in `content/sat/blueprint/source_register.json`. Each item records `provenance: licensed_open`, `license_source` and the work in `copyright_declaration`. Excerpts are checked word for word against the Gutenberg text when written. The quotations are public domain; the claims, stems, options and explanations are ours.
- **US presidential inaugural addresses (new, usable).** Speeches given in office are US government works (17 U.S.C. 105), and only those from 1925 or earlier are used. Registered as `public-domain-us-addresses`; text from the NLTK inaugural corpus, quoted word for word. Passages are chosen for civic themes, not partisan or sensitive ones.
- **OpenStax _Statistics_ (found 2026-11-03, usable).** The high-school book by Illowsky and Dean is CC BY 4.0 (the book's collection metadata and its source repository both say so), so it can be adapted commercially with attribution. Not used in an item yet; a candidate for statistics contexts.
- **OpenStax books that are not usable as-is.** The source repositories of _Introductory Statistics 2e_, _College Algebra_ and _Prealgebra_ carry CC BY-NC-SA 4.0 licences, which forbid commercial use, although OpenStax's website lists its books as CC BY. Treated as not usable until the licence is confirmed.
- **Not usable (non-commercial):** the Cambridge multiple-choice reading dataset (research licence only), RACE and similar research datasets, CK-12 (CC BY-NC).
- **Not used:** College Board PDFs (reference only, for skill coverage); the ebook PDFs in the project folder (rights unknown, decision D7); OpenSAT (provenance unconfirmed); other "free SAT" sites (all rights reserved). OpenStax is CC BY but its licence was not reachable from here to confirm, and Math does not need it yet.

## 5. Top-up plan (a series of reviewable PRs, about 80 items each)

| Batch | Skills | Items | Status |
| --- | --- | ---: | --- |
| 1 | Textual evidence (+40: 10 literary quotation, 30 finding incl. 10 "weaken"), Text structure and purpose (+40: 13 literary excerpt, 27 informational) | 80 | merged (#51) |
| 2 | Rhetorical synthesis (+41), Cross-text connections (+40) | 81 | merged (#51) |
| 3 | Central ideas (+40: 13 literary excerpt, 27 informational, a third detail questions), Inferences (+40, research-style, bands 5 to 7) | 80 | merged (#57) |
| 4 | Words in context (+40, half hard), Boundaries (+20) and Form (+20), 57 of the 80 at difficulty 6 or 7 | 80 | merged (#58) |
| 5 | Quantitative evidence (+40: support a hypothesis, weaken a claim, the exception for an example, highest share; keys checked by code and re-checked from the printed table in `test_rw_topup_data_tables.py`), Transitions (+40, longer texts and less common transitions) | 80 | this PR (with batch 6) |
| 6 | Math: PSD-06 (+30), PSD-07 (+30), ALG-05 (+25), ALG-04 (+15), GEO-04 (+10), PSD-04 (+10), all at bands 6 and 7 (`scripts/bank/math_topup6.py`) | 120 | this PR (with batch 5) |
| 7 | Public-domain presidential addresses (Words in context +6, Text structure +7, Central ideas +7) and conventions second pass (Boundaries +30, Form +30) | 80 | this PR (with batches 5 and 6) |
| 8 | Rhetorical synthesis (+40), textual evidence findings (+20), text structure and purpose (+20); invented content | 80 | this PR (with batches 5 to 7) |
| 9 | Words in context (+20), text structure and purpose (+15), rhetorical synthesis (+15), boundaries (+15), inferences (+15); invented content, blind solve 80/80 | 80 | merged (#75) |
| 10 | Text structure and purpose (+21), rhetorical synthesis (+20), textual evidence findings (+20), form, structure and sense (+19); closes those four gaps; blind solve 80/80 | 80 | merged (#75) |
| 11 | The last gaps: words in context (+18), transitions (+18), quantitative evidence (+14, code-checked templates), boundaries (+13), central ideas (+10), inferences (+10), cross-text (+4); blind solve 86/87; the miss and the flagged items were rewritten | 87 | merged (#75) |
| 12 | Math hard items (bands 6 and 7): ADV-01, ALG-01, ALG-02, ALG-03, GEO-03, PSD-03, +20 each; blind solve 120/120 | 120 | this PR |
| 13 | Exam-grade Math candidates (`math-exam-candidates.json`, written one by one, not templates): 66 for a full form plus 108 more (60 hard, 48 easy and medium for a second form); blind solve 174/174 | 174 | this PR |

Batches 1 to 6 bring Sprint and Prep to full coverage with headroom and halve the Mastery gap. Mastery needs batch 7 as well (decision D8 already puts Mastery last).

## 6. Checks each batch passes before its PR

- `backend/tests/test_rw_candidate_bank.py`: structure, unique ids and stems, answer positions balanced, key not systematically longest, key never much longer than every distractor, reproducible generation, open-licence items name a usable registered source.
- `scripts/originality_check.py` against the six College Board practice tests and the merged PDF: 0 shared 7-word runs (standard task wording ignored).
- Public-domain excerpts: every quotation and excerpt found word for word in the source text.
- Independent blind solve by a separate model with no key; disagreements fixed or explained in the PR.
- Then the usual human review (and the ChatGPT solve and check packets, if you want that pass too).


## 5. Mock capacity (added 2026-11-04)

One full mock form uses, per section, Module 1 plus both Module 2 variants: Reading and Writing 23 easy, 35 medium, 23 hard; Math 19 easy, 29 medium, 18 hard. Counting questions only (no reuse across forms):

| Pool | Forms it supports | Limit |
| --- | ---: | --- |
| R&W, drafts allowed | about 12 | easy items |
| R&W, reviewed only | 2 | only about 50 approved hard items |
| Math drill bank | about 22 | but every item is a template variant, so forms repeat patterns |
| Math exam-grade candidates | 2 | 174 hand-written items (sets 1 to 4); the second form is complete |

So the next gains come from reviewing the hard R&W drafts and writing more hand-made Math. An AI reviewer rated most hand-written "hard" Math items as medium; difficulty bands should be recalibrated from real student responses once the learning loop has data.
