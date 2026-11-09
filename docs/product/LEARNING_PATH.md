# Learning path and the side tracker

Asked for by Atif on 2026-11-05: videos, lessons, practice and exercises compiled topic by topic and
subject by subject, in a flow that builds a strong base and clear concepts, with a side tab that
tracks progress.

## Each tab has one job (Atif, 2026-11-06)

- **Learn** is concepts only: the topic units of Math and Reading and Writing. Nothing about how
  the SAT is structured.
- **Practice** is speed and accuracy: timed sets at test pace, a "Your speed" tracker with each
  skill's median time against the test's pace, unit checks, flashcards and trap drills.
- **Mock** is familiarity with the digital SAT: the exam guide ("Know the digital SAT": how the
  test works, answer smart, ready for the day) with its own tracker, then the full mock.

## The order we teach in

`content/sat/learning_path.json` (version `learning-path-v2`) is the single source. It is a teaching
order, not the College Board question order. Each subject has units; each unit is foundation
(basics) videos first, then lessons, then a **unit check**.

| Subject | Units, in order |
| --- | --- |
| Math | 1 Number foundations (negatives, fractions, percents, powers; ratios, percentages) · 2 Equations and lines (one equation, two variables, linear functions, systems, inequalities) · 3 Beyond straight lines (equivalent expressions, nonlinear equations, nonlinear functions) · 4 Data and chance (graphs and tables; centre and spread, scatterplots, probability, sampling, claims) · 5 Shapes and triangles (lines/angles/triangles, area and volume, right-triangle trig, circles) |
| Reading and Writing | 1 Sentences that work (clauses, word jobs; boundaries, form and sense, transitions) · 2 Read for the point (claim and support; central ideas, structure and purpose, inferences) · 3 Words and evidence (context clues; words in context, textual and data evidence, cross-text, rhetorical synthesis) |
| Exam guide (Mock tab) | E1 How the digital SAT works (the 5 orientation videos) · E2 Answer smart (typed answers, calculator, backsolving, safe-answer routines) · E3 Ready for the day (last week, set-up, the day, if something goes wrong) |

Every skill appears in exactly one unit (checked by `backend/tests/test_learning_path.py` and
`web/lib/learning-path.test.ts`). To change the order, edit the JSON and run
`node web/scripts/build-catalogue.mjs`.

## Unit checks

`POST /students/{id}/practice-sets {"unit_id": "M2"}`. The server decides the questions
(`unit-check-v1`: about 10, at least 2 per skill, at most 20, interleaved) and stores `unit_id`,
`unit_check` and `path_version` on the set's selection. Marking is the normal practice engine.

## Pace (Practice)

`pace-v1` (`backend/app/modules/assessment/pace.py`): the test's pace per section is minutes x 60
/ questions from the blueprint (71 s Reading and Writing, 95 s Math). `GET /students/{id}/pace`
gives each skill's median seconds over its last 10 practice answers. A set started with
`"timed": true` shows a clock per question and stores `timed` and `pace_version` on its
selection; the finish summary reports the median time against the pace. Times are a study aid
and never change marking.

## Progress

- Lessons: not started / in progress (a block reached or a video watched) / done (finished).
- Videos: `PUT /students/{id}/videos/{label}/progress {"seconds", "completed"}` (table
  `learn_video_progress`, migration 0014). Only moves forward; the player saves every 15 s of play,
  on pause and at the end, and resumes where the student stopped.
- Skill mastery bars come from the skill map (a study aid, not a score).

## Screens

Tracker: sticky left column from `lg`; on phones a "path" bar under the header opens it as a
drawer. Practice sets show a numbered question strip (green right, red missed); answered questions
can be reopened to re-read the explanation. Screenshots: project folder `design/learn-practice/`.
