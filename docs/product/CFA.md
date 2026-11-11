# CFA Levels I, II and III as courses (plan and build notes, 2026-11-11)

Owner decisions (Atif, 2026-11-11): all three levels planned now, built in order I, II, III; build
on the 2027 curriculum; review by Claude-model blind solving plus code (no human reviewer); all
three Level III pathways; an AI marker for Level III essays, tested rigorously; our own financial
calculator (Desmos has no financial calculator and is not used for CFA); CFA stays unlisted
(`listed: false`) until the content is in proper form; same prices as the SAT; exam results are
asked for in feedback emails. No PR and no deploy without Atif's word. Full plan with effort and
risks: the Claude Doc "Examutor: plan for adding CFA Levels I, II and III".

## Exam facts (CFA Institute pages, read 2026-11-11)

| | Level I | Level II | Level III |
| --- | --- | --- | --- |
| Questions | 180 three-option multiple choice | 22 item sets x 4 = 88 | 11 item sets (44 MC) + 11 essay sets |
| Time | 2 x 135 min | 2 x 132 min | 2 x 132 min |
| Marking | equal weight, no penalty | same | each set 12 points; item-set question 3 points |
| Scored sets | all (trial status not stated) | 20 of 22 | 10 item + 10 essay sets scored, 1 + 1 unscored trial |

Calculators: TI BA II Plus (and Professional), HP 12C family only. 2027 topic weights:
`content/cfa-l1/blueprint/test_structure.json` (and L2, L3).

## How CFA grades (research, with source confidence)

Official (CFA Institute):
- Pass or fail against a Minimum Passing Score set by standard setting with the modified Angoff
  method and approved by the Board of Governors. It is criterion-referenced, not a curve; equating
  carries it across exam versions. Scale-score MPS: Level I 1600, II 2600, III 3600
  ("Understanding your exam results").
- Topic performance is reported only in bands against 50% and 70% of available points, with
  confidence intervals; strong topics can offset weak ones; there is no per-topic minimum.
  Retabulation is not offered. Ethics can tip borderline candidates.
- Level III essays: human graders score against a guideline answer, item by item; partial credit
  is available (Level III exam FAQ, via a prep provider quoting it).
- "You do not get extra credit for producing a lot of words." Calculation questions do not need
  working shown, but shown working "could conceptually result in partial credit". Bullet points are
  acceptable. Graders prefer one distinct concept per sentence and answers that mirror the
  question's parts. If the question asks for two reasons, give two; graders do not pick the best two
  (CFA Institute Level III exam tips and Quick Start Guide).
- From the 2026 cycle, mock exams include a rubric saying how many points each question carries.
- The command words (analyze, calculate, compare, contrast, define, demonstrate, describe,
  determine, discuss, estimate, evaluate, explain, formulate, identify, interpret, justify,
  recommend) have published definitions. Explain includes describe; compare includes describe and
  explain; discuss is the deepest and Level III only (CFA Institute command words PDF).

Prep-provider reports (not official; used as design inputs, labelled as such):
- Hand grading by charterholder volunteers in teams of one question each; junior, senior and
  "grader of graders" layers; the middle band of papers is re-graded; a third read when readings
  disagree; graders see no candidate names (Kaplan Schweser, 300Hours, AnalystPrep).
- A 1-minute-per-point rule of thumb; determination-plus-justification items give the reason
  credit only when the determination is right; wrong or off-case statements earn nothing;
  contradictory statements can lose credit; grammar and style are not graded.
- Pass rates for Level III have been about 47-51%.

Not found anywhere public (so we do not claim it): the exact guideline answers, whether errors
carried forward earn credit, rounding tolerance, how unscored trial sets are chosen, the actual MPS
percentage (prep sites guess 60-70%; CFA Institute does not publish it).

What the marker copies from this: content-only marking; one rubric point per idea; reasons count
only if the determination was right (`requires`); only the first N list items count
(`group_limits`); contradictions earn nothing; correct number alone earns the item; working shown
earns method points; topic results shown as bands at 50% and 70% like the real report; an overall
readiness estimate that never claims a pass mark.

## Essay marking (module `essay_marking`)

See ADR 0002. Pipeline: numbers by code (`numbers.py`); prose points judged by one or more markers
that must quote the answer (`marking.py`, `llm_marker.py`); disagreement takes the lower mark and
flags it; the answer is fenced as untrusted text; replies are parsed strictly. The evaluation
harness (`evaluation.py`) measures point agreement, exact total, within one point, kappa,
stability across repeats, bias and adversarial wins against answers with constructed truth.
Release gates (approved 2026-11-11): points 95%, exact total 90%, within one 98%, kappa 0.85,
stability 97%, |bias| 0.1, zero adversarial wins. Any change to a prompt, rubric or model bumps the
marker version.

Gold answers are produced by a Claude model other than the marker's, instructed to include and omit
named rubric points, and the instruction defines the truth. Marker pairs use different tiers.

## Quality checks without a human reviewer (Claude models only)

Models used: Fable, Opus, Sonnet, Haiku (Atif, 2026-11-11). Same-family models can share errors,
so the design does not treat their agreement as proof:
1. Numeric answers are decided by code solvers first; model agreement is secondary.
2. Authoring and solving use different tiers; the author never solves its own item.
3. Each item is solved blind by three tiers with options shuffled and different prompt framings;
   disagreement goes to a fix list.
4. Canary audit: a sample of items is given a deliberately wrong key; the pipeline must catch at
   least 95% of them or its agreement signal is not trusted.
5. Convention-heavy topics (ethics standards, performance reporting, IFRS vs US GAAP, fixed income
   conventions) carry a written convention note per skill and are not used in mocks unless code
   or the note supports the key, because correlated model error is most likely there.
6. Vignette numbers reconcile by assertion in code; coverage and mock-structure tests fail the
   build when topic mixes leave the official weight ranges.
7. After launch, response statistics flag odd items, and learner-reported results calibrate
   readiness bands.

## Build state (2026-11-11, local branch, no PR)

Done:
- `essay_marking` module (strict parser, quote check, two-marker lower-mark rule, evaluation harness) and ADR 0002.
- Registry entries and blueprints for Levels I, II and III (all three pathways), unlisted.
- Financial calculator engine (`web/lib/fincalc.ts`), checked against an independent mpmath reference on about 485 generated cases and published anchors; calculator screen and free page at `/tools/financial-calculator`.
- Level I: 338 draft calculation items from 29 families, with a four-tier Claude blind-solve record. Blind solves mainly confirm key arithmetic; a no-tools conceptual pass is still to do.
- Level III: 4 essays with rubrics and 88 gold cases. Marker evaluation: `content/cfa-l3/essays/review/MARKER_EVAL_2026-11-11.md` (Haiku and Sonnet, two runs each; pairs pass all gates; stability 0.989 and 1.0). Gold is synthetic, so this is not proof on real learner answers.
- Exam-results feedback: columns and migration 0016, behind `result_email_enabled=False`; email provider still undecided.

Not done: Level II item sets and exhibits, more Level III essays and item sets, conceptual Level I items, flashcards, formula sheets, lessons, study plans, readiness estimate, canary audit, videos (excluded for now).
