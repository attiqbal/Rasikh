# Learning loop (WS4)

Rasikh's core: every subject runs the same five steps, Arabic first. Code: `backend/app/modules/learning_loop`.
Tables: migration `r0003`.

| Step | What happens | Where |
|---|---|---|
| Check | A short start-of-period diagnostic in a window (one per WS3 term or semester). Two parallel forms (A/B) from the same standards, anchor items on both, order shuffled per pupil. No feedback and no hints during a check. | `windows.py`, `forms.py`, `service.start/answer/submit` |
| Plan | Per standard: N, share correct, 95% Wilson interval, band and band range (`attainment-v1`). Rasikh suggests up to N focus standards per pupil (below the minimum first, weak prerequisites before) and small groups for the teacher. The teacher can replace any pupil's focus, and Rasikh never overrides a teacher's choice. | `attainment.py`, `planning.py`, `service.set_focus/class_picture` |
| Practise | Short sessions on the focus standards with up to three hints per item, an optional "how sure are you?" and the item's explanation after each answer. Check items and anchors never appear in practice. | `service.assign_practice/hint/answer` |
| Feedback | Automatic and immediate in practice; after the check closes for checks. Written work gets teacher-released feedback, optionally drafted by AI ([AI_FEEDBACK.md](AI_FEEDBACK.md)); it never feeds attainment. | `app/modules/feedback` |
| Re-check | A short re-check on the form the pupil did not take, only on the standards still below the minimum, only for those pupils. A standard re-checked at or above the minimum is marked met. | `service.assign_check` with a `recheck` window |

## Evidence rule (red-team C1)

| Tier | Comes from | Feeds |
|---|---|---|
| `practice` | practice, and any unsupervised sitting | the pupil and teacher only; never reported |
| `school_check` | a supervised window the school created | the school's own reports (WS5) |
| `national_check` | a supervised window an authority pushed and locked | national and regional aggregates (WS10), as aggregates only |

A result is `reportable` only if its tier is a check, its band profile and form are official, and
its sitting was not flagged for implausible answer changes. The database refuses a reportable
practice row. While bands and items are placeholders, nothing is reportable, and every screen
shows the placeholder note.

## Who can do what

- Authority admins (nation, region) push windows and may lock them; a locked window's dates
  cannot be changed by a school, and only the level that created a window can delete it, before
  it opens. Authorities also mark anchor items.
- School admins and leaders create school windows and enter custom periods.
- Teachers set checks and practice for their classes, read the class picture, set focus and
  tracks.
- Pupils see and answer only their own sittings.

## Wellbeing

Practice: a suggested stop at the session guide (`loop.session_length_guide_minutes`, never
longer than the cap), the session ends at `wellbeing.practice_session_cap_minutes`, and the next
one may start after a 10-minute break. Assignment notices are timed outside quiet hours
(`wellbeing.quiet_hours_*`, Doha time).

## Links to WS2 and WS3

- **WS2 (standards).** Every `standard_id` is a foreign key to `standards_standards`. Practice
  items come from WS2's item links (`SqlStandardsService.items_for_standard`) through
  `learning_loop.ports.StandardsItems`. The 2018 Arabic standards text is machine-extracted and
  unproofed, so screens must not present it as official until it is proof-read.
- **WS3 (schools).** Organisations, classes and pupils are foreign keys to `schools_*`. A pupil is
  a `schools_pupils` row; the API maps the signed-in user to it with `Schools.pupil_of`. The loop
  reads memberships, classes, rosters and scope chains through `ports.SchoolsDirectory`, and
  settings through WS3's audited `DbSettingStore`. Semesters and terms are WS3's calendar
  (`Schools.term_on`); WS5 groups results by the term a window opened in.
- `r0003` revises both `r0001` and `r0002`, joining them into one head.

## HTTP API (`/api/v1/loop`)

| Who | Calls |
|---|---|
| Authority admins, school admins and leaders | `POST /windows`, `DELETE /windows/{id}` |
| Teachers | `GET /classes/{id}/windows`, `POST /classes/{id}/checks`, `POST /classes/{id}/practice`, `GET /classes/{id}/windows/{wid}/picture`, `PUT /classes/{id}/pupils/{pid}/focus`, `PUT /classes/{id}/pupils/{pid}/track` |
| Pupils (signed in through WS3) | `GET /classes/{id}/mine`, `POST /assignments/{id}/sittings`, `GET /sittings/{id}`, `PUT /sittings/{id}/answers/{qid}`, `POST /sittings/{id}/questions/{qid}/hint`, `POST /sittings/{id}/submit`, `GET /sittings/{id}/results` |

Creating calls take an `Idempotency-Key`. Anything the caller may not see answers 404. Answers
carry a client revision; a stale or repeated revision changes nothing.

Next: the pupil and teacher screens (Arabic first, through WS1's `t()`), and a content import that
builds the grade 5 forms from the blueprint once partner items exist.
