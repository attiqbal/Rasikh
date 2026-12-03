# Exam engine (mock and exam-style practice)

Code: `backend/app/modules/assessment/{forms,exam,exam_api}.py`, `scoring/routing.py`. Design source: `docs/product/test-day-simulation.md`.

## Flow
`POST /students/{id}/exams {mode}` opens Reading and Writing Module 1 (27 questions, 32 minutes) -> Module 2 (easier or harder, chosen by routing) -> 10-minute break -> Math Module 1 (22, 35 minutes) -> Math Module 2 -> `scored`. Needs guardian consent; one live exam per student; the call is idempotent.

## Rules enforced on the server
- **Clock**: deadlines are written when a module opens. Every request first *settles* the attempt: a module past `deadline + 2 s` is closed as `timeout` at its deadline, even if the browser is gone. The next module starts when the previous one ended, so being away never adds time. After the break, Math starts when the student presses Begin, or by itself 5 minutes after the break ends. Timing profiles (x1.5, x2) scale deadlines (`timing-v1`).
- **Saves**: `PUT /exams/{id}/items/{n}` carries section, module, answer, revision, flag, eliminated choices. Same revision and content is a harmless repeat; an older revision is ignored (`stale`); after the module closed it is refused (`module_closed`). Every attempt is appended to `assessment_response_events`.
- **Keys**: answer keys, explanations and rationales are not sent until the exam is scored; pretest slots (2 per module, never shown as unscored) are marked but not counted.
- **Routing**: `routing-v1-fraction`, cut stored per form and section (60% of scored Module 1 items, approved by Atif 2026-11-11, recalibrate after about 200 real mocks); raw score, cut and chosen variant are stored on the module attempt.
- **Break**: mock cannot end early; practice can.
- **Restart**: closes the old attempt as `interrupted` (excluded from reports), opens a new one on a form the student has not used; a retry returns the same new attempt.
- **Leaving**: a student can leave in two ways (Leave button in the exam header and on the break screen).
  *Leave for now* only closes the page: answers are already saved and the server clock keeps running, so
  the exam carries on (and can time out) while they are away. `GET /students/{id}/exams/current` returns
  the live exam (settled, clock only, no questions) so the home screen shows Resume / End this test.
  *End the test* is `POST /exams/{id}/abandon`: the open module closes as `abandoned`, the attempt becomes
  `abandoned` with `counts_in_reports = false`, nothing is marked, routed or scored and no report or keys
  are shown. Saved answers stay in the database for the learning loop. A repeat returns the same ended
  attempt; an exam the clock already finished cannot be abandoned (`409 not_running`). The student can
  start a new mock straight away, on a form they have not used.
- **Scoring**: counts per section, module, domain and skill with `raw-counts-v1`. `estimate` stays null until an approved item-parameter set exists; every report is labelled "Examutor simulation; not an official SAT score".
- **Pacing and trend** (`assessment/mock_pace.py`, `mock-pace-v1`, 2026-12-03): the report carries `seconds` and `pace` (`rushed` under 40% of the target, `slow` over 175%, else `steady`) for each answered question and a `pacing` summary per section (target, median, rushed misses, slow misses, slow but right). The target is the module's own allowed time divided by its questions, so extended time is respected. Seconds come from the exam page (`dwell_ms`, added up over every visit to a question); they are a study aid and never touch the clock, marking, routing or scores (invariants 1 and 5). `GET /students/{id}/exams/history?exam=` lists the scored mocks oldest first with exact counts taken from the stored score reports; an ended or restarted test never appears. The Mock tab shows it as "Your mocks so far", which is also the way back to an old report.
- **Ask examiner**: `POST /exams/{id}/help {topic, message}` (idempotent) and `GET /exams/{id}/help`, in `exam_help.py`. Like raising a hand on test day: the web sheet shows fixed written answers about timing, tools, the break, connection and feeling unwell, and says the examiner never helps with the questions. A message is stored in `assessment_exam_help_requests` with the server's own seconds left on the open module, for a person on the support team. No AI, and it never changes the clock; extra minutes stay a separate staff decision. Only while the exam is live; at most 20 per attempt; owner only.
- **Forms**: assembled from the bank by `forms.assemble_form` (30/40/30 easy/medium/hard in Module 1, easier and harder variants for Module 2, domains balanced, no near-clones). Unreviewed drafts are used only when `EXAMUTOR_SERVE_UNREVIEWED_ITEMS` is on; such forms are marked `fully_reviewed = false`.

## Not built yet
Early finish confirmation text and "start again" prompts (web), pause for breaks-as-needed profiles, support-granted resume grace, a staff view to read and close Ask examiner messages, highlights/notes storage, the score estimate, form publishing by an admin.
