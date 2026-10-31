# Question review workflow (design, draft)

Status: proposal for Atif's approval, 2026-10-30. Extends `QUESTION_QUALITY_STANDARD.md`; where they differ, this document is newer.

## 0. Why and what
The bank holds about 1,360 Math items (1,350 drill tier, 8 sample items) and about 476 Reading and Writing items (470 exam-grade candidates, 6 samples). Every one is `draft`. No item can reach a student until a person has reviewed it (invariant 1: an LLM never decides an answer key). Review is the critical path to launch, so this design spends human time where it matters: full review for anything that can appear in a mock exam, sampled review for machine-verified drill items.

Launch bar (`MVP_SCOPE.md`): about 500 reviewed items and 2 full mock forms.

## 1. Open decision: who reviews
The reviewer is not named yet. The workflow works in two staffing modes; the rest of this document applies to both.

| | Mode A: hired reviewer(s) | Mode B: Atif is the reviewer |
| --- | --- | --- |
| Subject review | Hired subject expert (one for R&W, one for Math, or one generalist) | Atif |
| Independent blind solve | A second person: hired reviewer, or a cheaper paid solver (strong student, tutor) | A paid solver if possible. If nobody else is available, Atif solves blind first and reviews later (section 4.3) |
| Approval | Atif (content owner) signs off on exam-grade; reviewer can approve drill families | Atif |
| Bias/sensitivity pass | Reviewer, using the checklist | Atif, using the checklist |
| Throughput | About 20 h/week per hire | Assume 6-8 h/week |
| Weakness | Cost; needs onboarding and a calibration set | One person's blind spots; slower; mock-grade items stay "provisional" until pilot statistics confirm them |

### 1.1 Decided 2026-10-30: ChatGPT review, Atif approves
Atif will review the bank with ChatGPT. Because Claude wrote the items, ChatGPT is a genuinely independent model, which is useful. It is still an LLM, so under invariant 1 it cannot decide a key or approve an item. The process:
1. `scripts/review/chatgpt_export.py` writes 37 batches of up to 50 items. Each batch has a blind-solve file (no keys) and a check file (keys, explanations, the checklist from section 5). The steps for Atif are in the packet's `HOW_TO.md`.
2. ChatGPT answers each batch blind, then checks it in the same chat. Atif saves its two CSV replies.
3. `scripts/review/chatgpt_import.py` stores ChatGPT's answers as advisory `ai_review` records (`content/sat/reviews/chatgpt-reviews.json`) and writes `TRIAGE.md`. An item goes on the triage list when ChatGPT's blind answer differs from the key, it calls the item ambiguous, any checklist line is N, its verdict is fix or reject, or its difficulty differs from the author's by more than one band.
4. Atif decides every triaged item (fix, reject or keep, with a reason). Clean items are approved in bulk after Atif spot-checks 5 random items per batch; one problem in the spot-check sends the whole batch to item-by-item review.
5. Items approved this way are recorded with `review_mode: chatgpt_plus_owner`. Mock-exam items approved this way stay provisional until response statistics confirm them (section 9). This mode does not meet the MVP rule of two human reviewers, so that rule needs Atif's explicit sign-off before launch.

**Added 2026-10-30: more model passes.** ChatGPT's limit ran out partway through the bank. On Atif's request, the rest was reviewed with the same packets by two Claude models that had not written or seen the items: Fable, then Sonnet. Each one solved every item blind before reading the keys.
- Coverage: the 142 Reading and Writing items ChatGPT had not reached, batch 032, and a 20% per-skill random sample of the Math drill items (462 items in all).
- Results: every key held. Items flagged by two models are the surest fixes.
- Recording: import with `chatgpt_import.py ... --reviewer fable` (or `sonnet`) so each model's records stay separate.
- Status: model reviews are advisory in the same way as ChatGPT's. Steps 4 and 5 still apply.
- One finding came from a script rather than a reviewer. It belongs in the automated gate (section 6): in any word problem with whole-number quantities, whole numbers must be able to reach the stated total. In the reviewed bank, 7 of 20 ticket items failed this check.

**Earlier recommendation (still valid if a person is added later):** hybrid. Atif is the approver, and one paid solver does the blind solves (cheap, high value: the blind solve is what catches wrong keys and two-answer items). Add a hired subject reviewer when throughput becomes the bottleneck.

## 2. Roles
| Role | Does | Must not |
| --- | --- | --- |
| Author | Writes or generates the item (currently Claude, recorded as AI-assisted) | Review or approve own item |
| Blind solver | Answers the item with the key hidden, under student conditions, records answer, confidence and time | See the key, explanation or other reviewers' notes before submitting |
| Subject reviewer | Runs the checklist (section 5) with the key visible; accepts, requests changes or rejects | Approve an item they authored or edited in this version |
| Adjudicator | Settles disagreements (section 7). Default: Atif | Be one of the two people who disagree, where avoidable |
| Approver | Moves an item to `approved` and sets tier | Approve without a completed blind solve and checklist on the current version |
| Pilot analyst (later, can be automated) | Reads item statistics and sends flagged items back to review | Change keys directly |

One person can hold several roles, but on the same item version the blind solver and the subject reviewer must be different people, except under section 4.3.

AI may assist (pre-screening, a second-model blind solve, readability or bias flags). Its output is advisory, is stored as such, and never counts as a human review.

## 3. Statuses
Item `status` (already in `question.schema.json`):

```
draft -> review -> approved -> retired
   ^        |
   +--------+  (changes requested: new version, back to draft)
```

The schema value `review` is what the plan calls `in_review`; no rename is proposed, to avoid churn in the files another thread is editing.

Review progress lives in review records (section 8), not in item status. A version in `review` has these sub-states, derived from its records:
- `awaiting_solve`, `awaiting_subject_review`: work outstanding.
- `key_dispute`: the blind solve disagrees with the key. Blocks approval.
- `needs_adjudication`: reviewers disagree on accept/reject.
- `ready_to_approve`: all required records are present and agree.

Rules:
- Every content change creates a new version (invariant 4) and resets that version to `draft`. Old versions and their reviews are kept.
- Edit classes: **cosmetic** (typo, spacing, formatting; meaning and key unchanged) needs one reviewer to confirm the diff. **Substantive** (stem, options, stimulus, key, figure) needs the full review again. The reviewer who makes the edit classifies it; the approver can overrule upward.
- `approved` items are immutable. A problem found after approval creates a new version; the old one is `retired` when the new one is approved (or immediately, if the key is wrong).
- `retired` items stay in the database for reports that used them; they are never served again.
- `tier` (`drill`, `exam_grade_candidate`, `exam_grade`) is set at approval. Only `exam_grade` items go into mock forms.

## 4. Review depth by tier
### 4.1 Exam-grade (anything that can appear in a mock or diagnostic): full review, every item
1. Automated gate (section 6) passes.
2. Independent blind solve by person 1.
3. Subject review with checklist by person 2.
4. Approver signs off. Atif in both modes.

### 4.2 Drill tier (parametric Math): review the template, sample the output
Drill items come from about 94 templates and every key is checked by SymPy. The risk is in the template (wording, contexts, distractor logic, difficulty), not in each item's arithmetic.
1. **Template review**: the subject reviewer reads the generator for one template family plus 3 rendered items, and runs the checklist on the family.
2. **Sample**: blind-solve and check a random sample of `max(5, 20%)` of the family's items, seeded and recorded so it can be reproduced.
3. **Accept rule**: zero key errors and zero two-answer items in the sample. At most one cosmetic issue, which is fixed in the generator.
4. **Any key error or ambiguity**: the whole family is blocked, the generator is fixed, the family is regenerated, and a fresh sample is drawn.
5. Accepted family: all its items move to `approved`, tier `drill`, with the template review record linked.
6. Afterwards, drill items are monitored through student reports and item statistics (section 9).

Prerequisite: each drill item needs a `template_id` (in `validation_results`). Items do not carry it today; adding it in `scripts/bank/` is a small follow-up.

A single drill item can be promoted to `exam_grade` through full review (4.1). This is the fastest route to the Math items the mock forms need, since no individually written Math exam-grade items exist yet.

### 4.3 Solo mode (Mode B with no second person)
If Atif is the only human:
- Atif blind-solves a batch first (keys hidden by the tool), then does the subject review of that batch on a later day. This is weaker than two people and is recorded as `solo_review: true`.
- An AI second solve (a different model from the author) is required as an extra check. A disagreement means `key_dispute`, which Atif must resolve in writing.
- Solo-approved exam-grade items are labelled provisional until pilot statistics pass (section 9). The MVP rule "two-reviewer approval" is not met in this mode; Atif must accept that explicitly for launch.

## 5. Reviewer checklist (version `review-checklist-v1`)
Each line is pass, fail or n/a, with a comment required on fail. The checklist version is stored on every review record (invariant 3).

**Answer and key**
1. The blind solve matched the key (from the solve record).
2. Exactly one defensible answer. No distractor can be argued correct by a strong student.
3. SPR: all equivalent forms are in `accepted_answers`, and each fits the entry rules (up to 5 characters positive, 6 negative; no %, $ or commas).
4. The explanation is correct, complete and reaches the key by a method a student would use.

**Distractors (MC)**
5. Each wrong option matches a real, plausible error and has a rationale.
6. No cueing: the key is not the longest, most specific or only grammatically fitting option; options are parallel in form; no "all of the above".
7. Options are distinct and ordered sensibly (numbers ascending).

**Alignment and difficulty**
8. Matches `skill_id` and domain in `content/sat/blueprint/skills.json`.
9. Reviewer's difficulty estimate (1-7). A difference of more than one band from the author's estimate is flagged.
10. Can be done in about the target time (R&W about 71 s, Math about 95 s per question in the real test).
11. Calculator assumptions are right (Desmos is available on all Math).

**Language and fairness**
12. Clear, concise, grade-appropriate; no unnecessary reading load in Math.
13. Bias and sensitivity: no stereotypes; no distressing or divisive topics (violence, disasters with casualties, contested politics or religion, personal finance hardship); no knowledge outside the test needed (sports rules, regional customs, US-only trivia); names and contexts varied.
14. Factual claims in R&W passages are accurate or clearly fictional.

**Originality**
15. `scripts/originality_check.py` passed on this version (recorded by the automated gate).
16. Reviewer does not recognise the item as a copy or close paraphrase of a College Board or commercial prep item.

**Accessibility**
17. Figures have `alt_text` that allows solving without seeing the figure, or the item is tagged `needs_tactile_or_audio_alternative`.
18. Information is not carried by colour alone; tables have headers; math is written so it can render to MathML.
19. Readable at 200% zoom (checked in the review tool preview).

**Decision**: accept, accept with cosmetic fix, request changes (substantive), or reject (with reason code: wrong key, ambiguous, off-blueprint, unfixable quality, originality, sensitivity).

## 6. Automated gate (runs before any human sees the item)
Already exists in part (tests in `backend/tests/`, `scripts/originality_check.py`):
- JSON Schema and blueprint mapping valid.
- MC: 4 distinct options, one key, a rationale for each distractor. Math keys verified by SymPy where the item is computable.
- Originality scan against the reference PDFs (kept out of the repo) and against the bank itself (near-duplicates within the bank are tagged as "enemies" so they never share a form).
- Bank-level cue checks (key-length bias guard, answer-position balance).
- Context realism (to add): totals in word problems must be reachable with whole-number counts, and results must stay in range (a test score is never above 100, an area is never negative).
- Results are written to `validation_results` with the tool version and date. A failing item cannot enter `review`.

## 7. Disagreement handling
- **Blind solve differs from the key**: status `key_dispute`. The subject reviewer checks it. If the key is wrong, or the solver's answer is defensible, the item is revised (new version) or rejected. If the solver simply erred, the reviewer records why, and the item continues. Two solver misses on one item trigger a mandatory rewrite, even if the key is right, because the item is likely confusing.
- **Reviewers disagree on accept/reject or difficulty**: the adjudicator decides and writes a rationale. The adjudicator should not be either of the two people who disagree.
- **Disagreement on difficulty only**: record both estimates; pilot data settles it later.
- Every dispute and its resolution is part of the audit trail. Solver-to-key agreement rates are tracked per reviewer and per author to find weak reviewers or weak item families.

## 8. Audit trail and data
Owned by the `question_bank` module (`TARGET_ARCHITECTURE.md`). Records are append-only.

`question_review` (one row per review action):
`review_id, question_id, question_version, role (blind_solve | subject_review | template_review | adjudication | approval), reviewer_id, checklist_version, started_at, completed_at, time_spent_s, blind_answer, blind_confidence (1-3), checklist_results (json), decision, reason_code, comments, solo_review, ai_assist (json, advisory)`

Status transitions also go to `admin_audit` (who, when, from, to, version). Approval requires, for the current version: one blind solve, one subject review, both by humans and by different people (or `solo_review`), no open dispute, automated gate passed.

Reviewer identity is stored as a user id, never a real name inside item JSON in the repo (invariant 8). The `reviewer` and `second_reviewer` schema fields hold those ids.

## 9. After approval: monitoring with student data
Each served item collects response statistics (owned by `assessment`, read by `question_bank` through its service). An item goes back to review automatically when, after at least 100 responses:
- proportion correct is below 0.10 or above 0.95 (exam-grade);
- point-biserial (correlation of correct-on-this-item with section raw score) is below 0.15;
- a distractor is chosen more often than the key by the top quarter of students;
- the median time is more than twice the target;
- students report a problem (a "report an issue" button on every item; three reports, or one "wrong answer" report confirmed by a reviewer).

Provisional (solo-approved) exam-grade items become regular exam-grade once they pass these checks.

## 10. Tooling and UI needs
Build order, smallest useful first:
1. **Interim, before the admin UI exists (about 1 day)**: a script that exports a batch as a review packet: a blind-solve sheet with no keys, then a checklist sheet with keys, as a web page or spreadsheet. Results are imported into `content/sat/reviews/*.json` and validated by a test. This lets review start now.
2. **Admin review queue** (Phase 1, `question_bank`): filter by tier, skill, sub-state; claim an item; see what is blocking it.
3. **Blind-solve screen**: renders the item as the student sees it (same component, Desmos included), key hidden, timer running, answer plus confidence. The key is never sent to the browser before submit (same rule as the exam).
4. **Checklist form** next to the item with the key, explanation, rationales, author difficulty, gate results and originality hits.
5. **Version diff view**, with the cosmetic/substantive choice.
6. **Template family view** for drill: generator summary, sample drawing, accept/block the family.
7. **Dispute and adjudication view**.
8. **Dashboard**: items per status and tier, reviewer throughput, solver-key agreement, progress to the launch bar.

## 11. Throughput estimate
Assumptions (to be checked against the first 50 reviews): blind solve 2 min, subject checklist 5 min, disputes and fixes average 1 min, so about 8 reviewer-minutes per exam-grade item. A drill template review takes about 25 min, and a sampled drill item about 2 min. Expect 15-25% of R&W candidates to need revision or be rejected.

| Work | Volume | Hours |
| --- | --- | --- |
| R&W exam-grade candidates, full review | 470 | about 63 |
| Math drill: template reviews | about 94 families | about 40 |
| Math drill: sampled items | about 470 | about 16 |
| Math exam-grade for mock forms (promote drill items or new items) | about 120 | about 16 |
| **Total to reach the launch bar** | | **about 135** |
| Remaining planned R&W items (about 680 more) | 680 | about 90 |

Two mock forms need about 135 scored exam-grade items each (R&W: Module 1 plus easier and harder Module 2, 25 scored each; Math: the same with 20 scored each), so about 270 with no overlap, plus pretest-slot items from the reviewed pool.

Calendar time to the launch bar: about 7 weeks at 20 h/week (Mode A, one hire), about 4 weeks with two people, or about 17-22 weeks at 6-8 h/week (Mode B). This is why the recommendation in section 1 adds at least a paid solver.

Suggested order: (1) a 50-item calibration batch reviewed by everyone involved, to agree on the checklist and measure real times; (2) items for mock form 1; (3) drill families by skill; (4) mock form 2; (5) the remaining bank.

## 12. Acceptance tests (when implemented)
- An item cannot move to `approved` without a human blind solve and a human subject review on the current version by different people (or a recorded solo review).
- A `key_dispute` blocks approval.
- Editing an approved item creates a new version; the approved version is unchanged.
- The blind-solve API never returns the key or explanation before the solve is submitted.
- A drill family with a key error in its sample cannot be accepted.
- Every review record stores `checklist_version`.

## Delegated review of 2026-10-31

Atif delegated the first review of the whole bank to an AI reviewer ("check everything in detail by yourself, and
consider it approved by me"). It approved 2,495 items, 36 trap pages and 2 lessons, held 12 items, and is **provisional**:
no human read the items, so the two-human rule above is waived, not met. What was done, what was held back and the
known risks are in `DELEGATED_REVIEW_2026-10-31.md`. The approved versions are listed in
`content/sat/review/approvals.json`; any edit to an approved item needs a new version and a new review.
