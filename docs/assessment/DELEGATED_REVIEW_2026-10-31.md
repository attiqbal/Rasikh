# Delegated review of the question bank, 2026-10-31

Atif asked for the whole bank to be checked in detail and treated as approved by him ("check everything in detail by
yourself, and consider it approved by me"). This document records what was checked, how, what was approved, what was
held back, and what the public should not yet assume. It is an **AI review under delegation**. No human read the
items. Approval is therefore marked **provisional** on every item.

## Result

| | Items |
|---|---|
| Approved, Math drill tier | 1,895 |
| Approved, Reading and Writing, exam-grade tier (provisional) | 557 |
| Approved, generated Reading and Writing data-table items (stay `exam_grade_candidate`) | 30 |
| Approved, first sample batch (`EX-B001`, no tier) | 13 |
| **Approved in total** | **2,495** |
| Held back as draft | 12 |
| Retired (was already retired) | 1 |

Also approved: the 36 trap-library pages and 2 lessons (`MATH-ALG-01`, `RW-SEC-01`).

The reviewer recorded on each approval is `Atif (delegated, AI-verified)`, date `2026-10-31`, method
`delegated-ai-review-v1`. The record is `content/sat/review/approvals.json`.

## How approval works in the code

* `approvals.json` lists the exact **version** of every approved item. The generators stamp `status: approved`, the
  reviewer, the date and the method on those versions and no others (`apply_approvals` in `scripts/bank/common.py`).
* Approved versions are frozen (invariant 4): the importer already refuses a changed approved version.
  `scripts/bank/bump_versions.py` now counts **every** field of an approved item as a change (hints, steps, trap tags
  included), so any later edit gives the item a new version. The old approval no longer matches the new version, so
  the edited item returns to draft until it is reviewed again.
* Reading and Writing items that were individually written (no `clone_group`) move to `exam_grade`, which is what the
  review workflow calls "passed review and independent solve". Math stays `drill`. Generated data-table items stay
  `exam_grade_candidate`.
* To change the approved set: edit items, run `bump_versions.py`, run
  `cd backend && uv run python ../scripts/review/make_approvals.py`, then regenerate the banks.
* No grading, scoring, routing or cutoff code was changed. The 60% module-2 cutoff is still unapproved.

## What was checked

1. **Automated gates on all 2,508 items** (`scripts/review/delegated_audit.py`): schema, four lettered options that
   are distinct, a key that is one of them, a rationale for every wrong option, a typable student-produced answer
   in the accepted list, one blank (two for paired punctuation) in blank-completion items, formatting artefacts such
   as `- -3` or `+ 0`, three digit-free hints and a worked solution ending at the key for every Math drill. Result: 0
   failures after the fixes below. Also found no option equal in value to the key among 1,128 Math items with
   parseable options.
2. **Keys.** Math keys are computed and asserted by the generators with SymPy. Reading and Writing keys were
   **blind-solved without the key**. 369 items already had matching solves on identical text from ChatGPT, Fable 5 and
   Sonnet 5.5. The other 236 (changed since those reviews, or never covered) were solved by this reviewer from the
   text alone. Result: 0 disagreements with any key.
3. **Math templates.** All 120 template families were read in rendered form (wording, distractors, hints, worked
   steps, band). Every figure type was rendered to an image and checked against its key.
4. **Previously flagged items.** The 213 verdicts other than "accept" from the earlier three reviews were traced. Keys,
   wrong rationales, formatting artefacts and absurd distractors had been fixed in later versions. What the earlier
   reviewers raised that still stands is answer-length cues and unvalidated bands (see Risks).
5. **Originality.** `scripts/originality_check.py` against the 18 reference PDFs: no copied passages. The only hits
   were stock SAT stem phrases and a transition-word list.
6. **Facts.** Every dated real-world claim in the Reading and Writing passages was checked (Pinatubo 1991, John Snow
   1854, Leavitt 1912, Ada Lovelace, Gwendolyn Brooks, Dickinson, the 1973 Nobel, the Wright brothers, the Erie Canal,
   the Aral Sea and others). The Golden Gate fact in the video series (opened 1937, about 2.7 km long, International
   Orange) is correct.
7. **Lessons and trap pages.** All worked examples were recomputed. No copied text, no official-score claims.
8. **PR #46 trap mapping sheet.** 142 Math rationale patterns reviewed; 34 corrected (518 of 3,867 options).

## Defects found and fixed during the review

* `EX-RW-SEC1-0032` repeated its appositive in both the stimulus and the options. Rewritten with a single blank.
* Ten generated data-table items said "five" rows while the table showed four.
* Student-produced answers such as `12/120` and `8,000` were listed as accepted but cannot be typed in the answer box.
* Three Math hint sets pointed at the wrong method for some variants (30-60-90 triangles got the 45-45-90 hint; tangent
  questions got a cosine hint; "sum" versus "difference" of absolute-value solutions). Hints are now neutral or exact.
* Worked steps capitalised variables (`X = 13`, `Sqrt(108)`), printed `a(2)((-1))`, `1 centimeters`, `3/2 = 3/2`, and
  one worked solution used non-integer counts (`187` of `187.5`). One elimination item gave only the answer as its
  explanation.
* Grammar: "a 8-hour job", "If a adult tickets", "at 1 hours".
* The simplifying-radicals template offered two wrong options with the same value (`9sqrt(6)` and `3sqrt(54)`).
* The two-category percent chart showed a fraction (`68/3%`) as an option.

## Held back (12 items, left as draft)

The correct option is more than 30% longer than the next-longest option, which gives the answer away without reading:
`EX-RW-CAS1-0002`, `0012`, `0023`, `0056`, `0067`, `0074`, `0082`, `EX-RW-EOI2-0018`, `EX-RW-IAI2-0021`,
`EX-RW-SEC1-0063`, `EX-RW-SEC2-0019`, `EX-RW-SEC2-0052`. The fix is to rewrite the options, not the key. Until then
they are not served. Atif can approve them as they are by removing them from the hold rule in
`scripts/review/make_approvals.py`.

## Risks to know before the public sees these

1. **No human has read these items.** The reviewers are AI models, and the solver is the same model family that wrote
   many of the items. Shared blind spots are possible. The review workflow's two-human rule was waived by Atif's
   delegation, not met. Treat every approval as provisional until a person has sampled the bank and pilot statistics
   exist.
2. **Mock tests can now include drill items.** The review workflow says mock forms use only `exam_grade` items, but
   form assembly (`pick_for_form`) does not filter on tier. Now that Math drills are approved they are eligible for
   mock forms. Math has no `exam_grade` items, so a tier filter would leave no Math mock form. This needs Atif's
   decision; no code was changed.
3. **Answer cues remain in some families.** Beyond the 12 held items, the correct option is the longest in 79% of main-idea
   items (`RW-IAI-01`), 72% of support items (`RW-IAI-02`) and about 58% of structure and notes-synthesis items.
   Students who notice this can score above their skill.
4. **Weak numeric distractors.** About a quarter of numeric Math multiple-choice items (237 of 929) have two wrong options
   that are the key plus or minus one, or its negative. They are correct but teach little about misconceptions, so
   trap tags built from them are weak evidence.
5. **Bands are estimates.** The 36 rhetorical-synthesis items (`RW-EOI-02`) have author-set bands because the earlier
   band reviews predate their rewrite. All bands will need recalibration from response data. Scores built on them are
   labelled estimates, not official scores.
6. **Approved versions are frozen.** Any later edit, even to a hint, needs a new version and a new review. This is by
   design (invariant 4) but means fixes after launch cost a review each.
7. **The 60% module-2 cutoff is still unapproved**, and nothing here changes it.
