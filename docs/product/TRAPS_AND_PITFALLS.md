# Traps and pitfalls: content plan (2026-10-31)

Status: plan plus first draft of the library. Every page is `draft` until a person reviews it.

Request (Atif, 2026-10-31): "build a separate learning section for traps, pitfalls, confusions and how to stay safe from these confusing questions."

This section turns the trap codes already on our wrong options into something students can study. It is the student-facing half of the error fingerprint in `docs/product/PERSONALIZED_LEARNING.md` (4.1 A, J and L): the fingerprint says *which* trap catches a student, this section teaches *how to stop it*.

## 1. What the section contains

| Piece | What the student sees | Built from | PR |
| --- | --- | --- | --- |
| Trap library | One page per trap: plain name, a one-line summary, definition, "how it fools you", a 3 to 5 step safety checklist, a 3-second "quick check" and original worked examples | `content/sat/traps/*.json` | 1 |
| Safe-answer routines | One 5-step routine for Reading and Writing and one for Math | same folder, `kind: routine` | 1 |
| Browse by trap | Library grouped by family (word meaning, what the text supports, goals and data, grammar, Math) | trap API | 2 |
| Spot the trap | A game on real bank items: answer the question, then name the trap behind each wrong option. Answers and trap codes stay on the server until the student has answered each step | `distractor_traps` on approved items | 2 |
| Traps that catch me | The student's own trap counts from their practice answers: how often each trap was offered, how often it caught them | practice answer log | 2 |
| Safety card after a miss | After a wrong practice answer, a card naming the trap the chosen option set, its quick check and checklist, with a link to the full page | feedback after the answer is saved | 3 |

## 2. Trap codes

**Reading and Writing (21 codes, already on 593 of 605 R&W items as `distractor_traps`).** The codes and their one-line rationales are defined in `scripts/bank/rw_build.py`. Student-facing names are our own words:

| Family | Codes (student name) |
| --- | --- |
| Word meaning and tone | `opp` Flips the meaning, `tone` Right idea, wrong strength, `word` Near miss word, `fig` Literal versus figurative |
| What the text supports | `ovr` Goes too far, `und` Too timid, `unsup` Sounds smart, never said, `scope` Too big or too small, `part` Only half the story, `det` True but not the point, `irr` Off topic, `rev` Backwards |
| Goals, links and data | `rel` Wrong link word, `goal` Misses the goal, `data` Right number, wrong claim, `misread` Misread the chart |
| Grammar and punctuation | `agr` Mismatched pair, `tense` Time slip, `punct` Broken boundary, `par` Out of line, `mod` Dangling describer |

**Math (13 codes, pages only for now).** The taxonomy follows PERSONALIZED_LEARNING 4.1 A (approved 2026-10-31) plus one code Atif's request names explicitly, calculator and rounding:

`m-sign` Sign slip, `m-stop` Stopped one step early, `m-extra` One step too many, `m-factor` Off by a factor, `m-rule` Misused a rule, `m-formula` Wrong formula, `m-setup` Wrong equation from words, `m-asked` Answered a different question, `m-percent` Percent trap, `m-unit` Unit mix-up, `m-read` Misread the graph or table, `m-round` Calculator and rounding trap, `m-slip` Careless slip.

Math multiple-choice items carry these codes since 2026-11-02 (1,289 items). A script proposed a code per rationale pattern, the 142 patterns were reviewed (`content/sat/review/math_trap_mapping.csv`), and the Math generator writes the reviewed code onto every wrong option, so the tagged items are new versions (invariant 4). A Math miss on a multiple-choice item shows the card for the trap the student chose; typed-answer items have no options and keep the Math safe-answer routine. Spot the trap uses Math items too, with Math decoys only, and leaves out items with an `m-slip` option, because a careless slip cannot be spotted by reasoning about the options (693 Math items qualify).

## 3. Page format

Each file in `content/sat/traps/` is one page, named after its code:

```json
{
  "code": "ovr", "kind": "trap", "section": "reading_writing", "family": "support",
  "name": "Goes too far", "one_liner": "...", "definition": "...", "how_it_fools_you": "...",
  "checklist": ["3 to 6 short steps"], "quick_check": "one question to ask in 3 seconds",
  "examples": [{"text": "...", "question": "...", "trap_choice": "...", "better_choice": "...", "why": "..."}],
  "skills": ["RW-IAI-04"], "status": "draft", "version": 1,
  "provenance": "original_ai_assisted", "author": "...", "copyright_declaration": "..."
}
```

`skills` lists the skills whose bank items use the code, so a skill page can point to its common traps. The loader (`backend/app/modules/learn/traps.py`) validates every file; tests check that every code used in the bank has a page.

## 4. Writing rules

- **Original only.** Examples are short, made-up sentences and numbers written for Examutor. No College Board passages, items, names for trap types or explanation text (invariant 9). Each file carries a not-copied declaration.
- **Plain words.** Written for a 13 to 17 year old reading on a phone: short sentences, no grammar jargon without an example, names that describe the mistake ("Goes too far", not "hyperbolic distractor").
- **Actionable.** Every checklist step is something the student can do on the next question, not advice like "be careful".
- **Never decides anything.** Pages are study aids. Which option is wrong and which trap it sets come from the item version on the server, never from these files (invariant 1).

## 5. Review

All pages start as `draft`. Students see them only once a reviewer sets `status: approved` (or, during private testing with `EXAMUTOR_SERVE_UNREVIEWED_ITEMS`, labelled as drafts). Review checklist per page:

1. The definition matches how the code is used on bank items (spot-check 5 items per code).
2. Each example is original, correct and unambiguous, and the "better choice" really is better.
3. Checklist steps are short, concrete and correct.
4. Language is plain and friendly; no claims about official scores.

A change after approval bumps `version`, so the library can later record which version a student saw, matching invariant 3.

## 6. Rules the section keeps

| Rule | How |
| --- | --- |
| Answer hiding | Spot the trap uses its own reveal: before the first step the student sees only the public question fields (`SHOWN_FIELDS`); after answering, only the correct letter; trap codes, names, rationales and the explanation arrive only after the student names the traps. Practice feedback adds the trap of each wrong option only after the answer is saved. |
| Mocks | Nothing from this section appears inside a mock. Spot the trap refuses to start while a mock is open, and the tutor stays off in mocks as before. |
| Server decides | The correct letter, the trap codes and the trap-spotting score are marked by fixed server code, with the method version stored on each round. |
| Ownership | Every student-scoped call checks the student belongs to the signed-in account (invariant 7). |
| Draft content | Library pages and bank items stay hidden from students until approved. |
| Personal data | "Traps that catch me" is an inference about a minor: shown only to the student's own account, computed from existing answers, deleted with the account, never sent to the AI provider as a profile. |

## 7. Methods (versioned, invariant 3)

- `spot-trap-v1`: one point per wrong option whose trap the student names correctly, out of three. Each option offers four trap names: the true one and three decoys from Reading and Writing, same family first, shuffled when the round starts and stored on the round. Only items whose three wrong options all carry a trap code with a visible page are used. The version is stored on every round.
- `trap-profile-v1`: from the student's practice answers, each trap code on a wrong option counts as offered once per answered question, and as caught when the student chose that option. Top traps need at least 3 catches. Recomputed on request, nothing stored. Spot the trap results are shown beside it but not mixed in.

Neither feeds a score, routing or mastery.

## 8. Later

- Math trap tagging (separate task, see section 2), then Math items in Spot the trap and Math-specific safety cards.
- Short video clips per trap from the video series (PERSONALIZED_LEARNING 4.4 O).
- A "this doesn't sound like me" button on the safety card that feeds the review queue.
- Count mock misses in "Traps that catch me" after a mock is scored.
