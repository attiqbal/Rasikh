# Mocks, prep and question-bank expansion (2026-11-11)

Atif asked (2026-11-11): "make more mock tests, prep material and question banks for all the services, also start planning CFA". Branch only: no PR, no deploy. Every new item, lesson and deck is `draft` until a person reviews it.

## 1. Mocks: what limits them

Mocks are built fresh from the bank and never repeat a seen question, so the number of mocks is a property of the bank. `scripts/bank/mock_capacity.py` counts how many full forms each bank can fill at the engine's difficulty mix (SAT/GRE: module 1 plus both an easier and a harder module 2; GMAT: a third from each band as a planning figure).

| Exam | Approved items only | All items once drafts are reviewed, before | After this batch | What limits it now |
|---|---|---|---|---|
| SAT | 2 (R&W hard: 50 approved) | 9 | **14** | R&W easy items |
| GRE | 0 (nothing approved) | 2 | **8** | Verbal easy, Quant hard |
| GMAT | 0 (nothing approved) | 1 | **8** | Data Insights hard |

Hard questions were the limit in every exam. SAT Math is not a limit (21 approved forms).

Engine gaps that this content does not fix: GMAT mocks still need the question-level section runner (`docs/product/GRE_GMAT.md`, stage 3b); CFA needs a linear-section form builder (`docs/product/CFA_L1_PLAN.md`).

## 2. New questions (all draft)

| Exam | What | Items | File / generator |
|---|---|---|---|
| GMAT | Critical reasoning, 42% hard | 130 | `gre_gmat/verbal_gmat3.py` |
| GMAT | Reading, 24 passages | 84 | `gre_gmat/verbal_gmat_rc3.py` (both in `content/gmat/items/verbal-written-3.json`) |
| GMAT | Hard problem solving, keys computed | 70 | `gre_gmat/quant_hard2.py` -> `quant-hard.json` |
| GMAT | Hard Data Insights (DS keys by enumeration) | 61 | `gre_gmat/di_hard.py` -> `data-insights-hard.json` |
| GRE | Verbal batch 3 (TC, SE, 14 passages, arguments), 41% hard | 182 | `gre_gmat/verbal_gre3.py` -> `verbal-written-3.json` |
| GRE | Hard quant, keys computed | 60 | `gre_gmat/quant_hard2.py` -> `quant-hard-2.json` |
| SAT | Hard Reading and Writing, all 11 skills | 120 | `rw_topup_b12.py` (ids 0501+ per tag) |
| SAT | Hard Math for the 6 skills with fewest hard items | 120 | `math_hard5.py` (via `gen_math.py`) |
| | **Total** | **827** | |

GMAT Verbal grows from 157 to 371 items; GRE Verbal from 267 to 449.

**GRE Verbal length giveaway fixed:** 318 wrong options rewritten in `verbal_gre.py`, `verbal_more.py` (GRE lists) and `gre_rc.py`. Keys, stems, passages and ids are unchanged. The key is clearly the longest option in 0 items (was 103 counting every multiple-choice item; the audit's 76 counted fewer types).

## 3. Checks run

- Build reproducibility (`build.py --check`), backend suite (ruff, mypy, import contracts, 237 tests passed; database tests skip without PostgreSQL), static audit (`/mnt/project-files/review/audit-2026-11-11/static_check.py`): no new real issues. Its "accepted answers disagree" hits on SAT grid-ins are rounded/truncated forms that marking accepts on purpose; "mentions figure/table" hits are prose words ("the figure is closer to sixty", "round table").
- Blind solves with our own models, no keys shown (sheets and answers in `/mnt/project-files/review/expansion-2026-11-11/`, round 2 in `round2/`):

| Set | Items | Sonnet agrees | Fable agrees | Haiku agrees |
|---|---|---|---|---|
| Round 1: SAT, GMAT, hard maths | 603 | 583 | 333 of 334 (verbal only) | 593 |
| Round 2: GRE Verbal new + rewritten, 2 revised GMAT | 300 | 294 | 299 | 293 |

Most Sonnet misses in round 1 are a run of 13 consecutive GMAT flaw items where Fable and Haiku both match the key (an answer-sheet slip, not key errors). Every item where a strong solver disagreed or flagged was read by hand. Changed after the solves: GM-VR-05-X038 (key moved to the confound option; two distractors replaced), GM-VR-04-X043 (a second weakener replaced), GRE-VR-02-X026 ("pride" replaced), GRE-VR-06-W006 (key shortened). Left as is, with reasons in `compare.json`: SAT EOI1-0504/0510, IAI4-0507, GMAT X010, X022 (both keys stand on the argument's wording).
- Difficulty: Haiku answered 98% correctly, and 521 of 531 items tagged hard (6-7). That supports the earlier finding that AI solvers rate items easier than learners find them, so bands stay author estimates until response data exist.

## 4. Prep material (all draft)

- Lessons: every GRE skill (17 new, including the Issue essay) and every GMAT skill (14 new) now has one. Worked-example maths checked in Python.
- Flashcards, 6 new decks: `gre-words-2` (50), `gre-quant-formulas` (35, a formula sheet), `gre-verbal-moves` (25), `gmat-reading` (25), `gmat-mental-maths` (40, a no-calculator study sheet), `gmat-pacing-and-review` (15, verified facts only).

## 5. CFA

Plan in `docs/product/CFA_L1_PLAN.md`; blueprint files in `content/cfa-l1/blueprint/` with tests.

## 6. Not done / for Atif

- Approving: nothing new is approved. The 120 hard SAT R&W items passed three blind solves; approving them (delegated review as on 2026-10-31) would raise approved SAT mocks from 2 to about 7.
- The 723 held SAT re-tags: decision card in the thread; recommended to wait for real learner data.
- Review notes from solvers: GRE-VR-02-X021 has a mild wording cue ("this flexibility"); GRE-VR-01-W029 is close to GRE-VR-01-V005; GRE-VR-07-W001 uses "table" in the US sense (postpone).

## 7. Round 2: GMAT runner and more distinct mocks (2026-11-11, later)

Atif asked for more tests for SAT, GRE and GMAT, and for the GMAT section runner.

**GMAT runner (branch only).** GMAT mocks now run question by question: `assessment/adaptive.py`, pool forms in `forms.py`, `POST /exams/{id}/next`, `ExamAttempt.flow` (migration 0019), policy `gmat-route-v1`, the web screens `gmat-module.tsx` and `gmat-start.tsx`. Rules and checks are in `docs/product/GRE_GMAT.md`. A full 64-question mock ran in a browser at phone width, all five Data Insights answer types included. Backend 488 tests pass, web typecheck, tests and build pass.

**Mocks the bank can fill (drafts counted):**

| Exam | Before round 2 | After | Limit now |
|---|---|---|---|
| SAT | 14 | 19 | R&W hard |
| GRE | 8 | 19 | GRE easy quant |
| GMAT | 8 | 11 (pool sizes now as the engine builds them) | DI easy, quant hard |

Approved-only: SAT 2 then, now 6 (see below), GRE 0, GMAT 0.

**958 new drafts:** GRE verbal 410 (`verbal_gre4a/b/h.py`), GRE hard quant 120 (`quant_hard_tpl.py`), GMAT hard DI 90 (`di_hard2.py`), GMAT verbal 138 (`verbal_gmat4.py`), SAT R&W easy 130 (`rw_topup_b13.py`) and hard 130 (`rw_topup_b14.py`).

**Blind solves** (`/mnt/project-files/review/expansion-2026-11-11/round3/`): Fable 808 of 808, Sonnet 942 of 958, Haiku 937 of 958. Seven faults fixed: GM-VR-05-P005 (two options were entailed), GM-DI-05-U003 (wording), GRE-VR-03-K015 and GRE-VR-01-K023 (second defensible answer), EX-RW-IAI1-0709 (a stray place name), plus two length floors. Items where only Sonnet dissented and Fable and Haiku matched the key were left.

## 8. Approval of the hard SAT Reading and Writing items (2026-11-11, Atif's OK)

Atif approved the 120 hard Reading and Writing items of batch 12. 117 are approved in `content/sat/review/approvals-2026-11-11.json` (a second record next to the 2026-10-31 one; `apply_approvals` reads every `approvals*.json`). Three stay draft because Sonnet chose a different answer than the key in the blind solve and a person has not read them yet: EX-RW-EOI1-0504, EX-RW-EOI1-0510, EX-RW-IAI4-0507. The other items passed the automated gates and three blind solves. Approved-only SAT mocks go from 2 to 6 (R&W hard approved items 50 to 159). Approval is provisional until response data exist.
