# Learner pathways: the eight learning outcomes

Atif, 17 Dec 2026: Rasikh's output should be these eight outcomes. This page says where each one
lives in the code. The `pathways` module joins existing streams for one pupil; it owns only one
table (`pathways_adjustments`, r0025).

| Outcome | Where it lives |
| --- | --- |
| Personalised learning pathways | `pathways.method.route` and `pathway` (pathway-v1): the class's grade standards for a subject, prerequisites first; teachers pin, skip, confirm or clear a step for one pupil (`pathways_adjustments`, append-only) |
| Progress based on individual mastery | `pathways.method.mastery` (mastery-progress-v1): secure only from reported evidence (latest results average at least `pathways.secure_percent`, from at least `pathways.min_reported_results`); secure work can slip; next steps follow mastery |
| Interactive and adaptive learning materials | `pathways.method.activity` (activity-v1) picks what to do next; each step lists lessons released to the pupil for that standard (`LessonsService.pupil_lessons_by_standard`) and adaptive practice |
| Continuous assessment | The learning loop hands every closed practice session (practice) and check (supervised if reportable, else practice) to B7's evidence record (`LearningLoopService._hand_on`); marks, oral and supervised checks and projects already did |
| Individualised exercises | `adaptive.method` (adaptive-pick-v1): a two-up, one-down staircase on the pupil's own practice orders items, stored on each sitting item as `pick`; `PathwayService.send_practice` gives each pupil practice on their own next steps (`assign_practice(..., pupil_ids=...)`) |
| Real time progress reports | Pupil, parent (`pathways.parents_see`) and teacher board views worked out on every read; staff views access-logged |
| Qualifications supported by skills | `PathwayService` skills record: standards secured in teacher-checked work, with evidence kinds and dates; can be issued as Open Badges (B10). Never called a qualification (LIC-10) |
| Integrated hybrid learning | Step materials say in class or anywhere; live lessons (meetings, B8) and offline packs (continuity, B8) already exist |

## Rules (each has a test)

- Practice never makes a step secure and is never reported evidence.
- No rankings, streaks or comparisons; the class board is in roster order.
- "Later" never locks a step; a teacher can open any step.
- Skip and confirm need a reason; a confirm writes teacher evidence and is retracted on clear.
- No AI anywhere in `pathways` or `adaptive` (import-linter).

## Adapting within a practice session (adaptive-live-v1)

With `loop.adapt_in_session` on (school setting, default on), each practice answer re-runs the
staircase for that standard: questions not yet answered are chosen again, easier after a wrong
answer and harder after a right one. A question taken off stays in the sitting marked
`"out": "adaptive-live-v1"` and can still be answered (answering brings it back), so nothing a
pupil has open is lost. New picks are tagged `adaptive-live-v1:<target>`. Checks and supervised
sittings never adapt, and practice still never secures a step. The pupil screen shows answered
questions plus the next one.

## Live lessons per step

A step's planned lesson shows any live lesson (B8 meeting) scheduled for the class on the same
school day, from today on, with its time. Pupils join from their own pathway through B8's join
endpoint by meeting id (checked and logged there); the join address is never in the pathway.

## Not yet

Web push to devices (open screens already refresh every minute while visible, item 21);
recognition of the skills record by the authority.
(Interactive simulations are in lessons: PhET and GeoGebra, `lessons.simulations_*`.)
