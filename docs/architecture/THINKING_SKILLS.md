# Thinking skills (WS12)

Module `app/modules/thinking_skills`, migration `r0010`, API `/api/v1/thinking`.
Recommendation and sources: [Rasikh: sharper thinking, what works and what we built](https://claude.ai/artifact/FGoXFnVnvaB94adB4pttUH).

## Why this shape

The best evidence for sharper thinking comes from methods that change how pupils learn their
subjects, not from training "general" thinking on its own:

| Method | Evidence | In Rasikh |
|---|---|---|
| Metacognition and self-regulation (plan, monitor, evaluate) | Strong: about +8 months, EEF Toolkit, 355 studies | Plan and review reflections (reflect-v1); calibration (calibration-v1) |
| Retrieval and spaced practice | Strong (Dunlosky et al., 2013) | Spaced recall warm-up (spacing-v1) |
| Worked examples and self-explanation | Strong for novices | "Explain why" move; "Example, then twin" routine |
| Structured talk (oracy, dialogic teaching) | Moderate | Teacher routines |
| Philosophy for Children, CASE / Let's Think | Mixed: no attainment gain in recent large EEF trials | Optional routines only |
| Computational thinking puzzles (Bebras style) | Promising, transfer unproven | Logic puzzle routine |
| Brain-training, working-memory drills | Poor: no far transfer | Not built |
| Learning styles, IQ or ability labels | None, and harmful | Never built |

## Parts

- **Framework** (`content/thinking/framework.json`, `thinking-framework-v1`): 12 thinking moves,
  10 teacher routines, and the reflection choices, in Arabic and English. Moves carry the QNCF
  competency codes already tagged on WS2 standards (critical thinking, creative thinking, problem
  solving, inquiry, communication, cooperation), so a standard narrows the moves and routines that
  fit it. Arabic is `needs_review` until a Qatari Arabic teacher checks it.
- **reflect-v1**: before practice the pupil taps a goal and a strategy; afterwards an outcome
  and a next step. Always optional; it never blocks practice. Typed notes only when
  `thinking.reflection_notes` is on and the class grade is at least
  `thinking.reflection_notes_min_grade` (never below 7).
- **calibration-v1**: from the pupil's own practice answers marked sure, think or guess
  (`loop.ask_confidence`, WS4), one message: not enough yet, check your sure answers, you know
  more than you think, well matched, or keep noticing. Pupil only; never a score.
- **spacing-v1**: a standard joins the recall schedule on the first day the pupil answers at
  least 2 of its questions with 75% right, and comes back after 1, 3, 7, 14, 30 and 60 days. A
  pass on or after the due day moves it a step; a weak day resets it; passes before the due day
  earn nothing (cramming is not spacing). Rapid guesses are left out.
- **Routines**: teachers plan a routine for the class (optionally for a standard), then mark it
  done or skipped with a class-level note. No per-pupil field exists.

## Who sees what

| Who | Sees |
|---|---|
| Pupil | Own reflections (with notes), own calibration message and recall warm-up |
| Teacher / school staff of the class | Class totals of goals, strategies and how often each strategy helped; each pupil's reflections when `thinking.teacher_sees_reflections` is on (default on) |
| Parent | Own child's reflection choices, never notes, only when `thinking.parents_see_reflections` is on (default off) |
| Authority | Nothing from this module |

Anything else answers 404. Nothing here is reported evidence, and nothing leaves the school.

## Settings (`thinking.*`)

| Key | Default | Levels |
|---|---|---|
| reflection_prompts (`off`, `weekly`, `each_practice`) | weekly | authority, school, class |
| reflection_notes | off | authority, school |
| reflection_notes_min_grade (7-12) | 8 | authority, school |
| teacher_sees_reflections | on | authority, school |
| parents_see_reflections | off | authority, school |
| calibration_feedback | on | authority, school, class |
| calibration_min_answers (10-100) | 20 | authority, school |
| recall_warmup | on | authority, school, class |
| recall_standards (1-5) | 3 | school, class |
| spacing_method (measurement) | spacing-v1 | authority, school |
| routines | on | authority, school, class |

## Boundaries

- Import-linter: thinking_skills may not import `ai_gateway` or `essay_marking`, so reflections
  never reach a model; `learning_loop` and `learner_intelligence` may not import thinking_skills.
- Reads WS4 through `LearningLoopService.evidence_for` (which now also returns each answer's
  confidence mark), WS2 through `SqlStandardsService` (competencies, standard names), WS3 through
  WS9's `SchoolsProfileDirectory`.

## Screens

- Pupil home (`/app/pupil`): a thinking card per class with the plan or look-back (tap to
  choose; a note box only where allowed), the sure-or-guess message, and quick recall.
- Class learning page (`/app/school/class/[id]/learning`): a Thinking section with strategy
  totals and how often each helped, each pupil's plans by name when allowed, and the routine
  library with steps, planning and done/skipped logging.
- Parent child page (`/app/child/[id]`): a one-line summary of the child's plans, only when the
  school allows it.
- Strings in `rasikh.thinking.*`; Arabic is AI-drafted and listed in `needs-review.json`.

## Not built yet

- Feeding recall warm-up standards into WS4 practice sessions automatically (today the pupil page
  lists them; a teacher can assign them as practice).
- A pilot measure: compare classes using reflections and recall with classes that do not, on WS4
  check results one term later.
