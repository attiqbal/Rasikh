# Rasikh migrations

Rasikh migrations are numbered `r0001` upward on the Alembic branch label `rasikh`, chained from
`r0000` (an empty base that follows `0030`, the last migration inherited from Examutor).
`backend/tests/test_rasikh_migrations.py` fails CI if there is more than one head or if a
Rasikh revision is not reserved below.

Rules:
- Use your reserved number. Need another? Add a row here in the same PR.
- File name `rNNNN_<slug>.py`, `revision = 'rNNNN'`.
- If your migration lands out of order, fix only your own `down_revision` when you rebase, so it
  chains on the latest Rasikh revision on main. Never renumber another thread's file.
- Prefer a Rasikh table keyed by the original row id over altering an inherited table.

| Revision | Owner | Contents |
|---|---|---|
| r0000 | WS0 | Base of the series (no schema change) |
| r0001 | WS2 | Standards frameworks, standards, competency tags, item-to-standard links, prerequisite links and weights (schema only), textbook references |
| r0002 | WS3 | Organisations with region, curriculum type, school type and voucher status; memberships with scope; classes, rosters, join codes; parent links; policy setting values, locks and audit |
| r0003 | WS4 | Learning loop (revises r0001 and r0002, joining them): assessment windows (supervised flag, measurement profile, authority lock), parallel forms, anchor items, class assignments, sittings, answers, answer-details table keyed by answer id (hints, time, confidence, integrity flags), per-standard attainment, focus standards, track history |
| r0004 | WS5 | Reports: period-end snapshots (versioned, settings and integrity), aggregate cells, frozen per-pupil results (school only), exclusions, teacher pack views, support plans and history, self-review notes |
| r0005 | WS1 | Language preference on accounts; per-item language and direction |
| r0006 | WS9 | Learner profile: weekly study-aid mastery snapshots, logged focus draws, class and small-group suggestions; adds the focus reason `review` to `learning_loop_focus` |
| r0007 | WS10 | National releases (versioned, real or synthetic) and their figures by nation, region, curriculum, voucher, school type and school, with hidden-figure records |
| r0008 | Phase 3 subjects | Standards worded in English or Arabic (`language` per framework, Arabic text optional when English is given), the `technical` stream; learning-loop assignments, sittings and focus carry their subject |
| r0009 | WS13 | Teacher-approved AI feedback: writing tasks with success criteria, pupil drafts (safeguarding flag), teacher-released feedback with the AI draft and edit share, AI draft request log, parents' AI consent (no marks) |
| r0010 | WS12 | Thinking skills: pupils' plan and review reflections (tapped choices, optional short note where allowed) and class-level thinking routine sessions |
| r0011 | P5 reading fluency | KG-3 reading fluency: readings (teacher-marked counts and error positions, server-timed, tier, benchmark band, method and profile keys), reading weeks, parents' audio consents (append-only), recording references with delete-after times. |
| r0012 | WS6 readiness | Pupils' secondary tracks (append-only history), pathway interests, stored readiness-v1 reviews (counts by status, guidance, next steps; no percentage or predicted score). |
| r0013 | B0 base (2031 design) | Files: stored objects in a Doha-region bucket (metadata, versions, owner, access scope, retention); standard tags on any object; privacy export and erase job log; NCSA special-nature permits; breach register; access log (who saw a pupil's data) |
| r0014 | B1 timetable | Subjects, teacher allocations, timetable periods and lesson slots, staff import records; attendance register and absence notices (only used where a school switches attendance on) |
| r0015 | B2 lessons and library | Lessons (Rosenshine template sections, standard tags, versions, publish state), resource library folders, items and versions (refs to files) |
| r0016 | B3 assignments | Assignments (standard tags, homework flag), submissions and drafts, rubrics, next-step feedback, gradebook entries and audit, retrieval sets, mastery bar and catch-up groups |
| r0017 | B4 identity | Staff SSO links (Microsoft, Google), MFA factors, OneRoster import runs |
| r0018 | B5 families and messages | Notifications and digests, notices, logged parent-teacher threads, weekly parent messages, KG-6 portfolio items |
| r0019 | B6 safeguarding | Welfare concern queue: concerns, flags from AI and messages, escalations, case audit |
| r0020 | B7 evidence | Supervised in-class and oral check records, school evidence packs |
| r0021 | B8 continuity and video | Closures, converted sessions, meeting-provider connections, external meeting ids, attendance reconciliation, offline lesson packs |
| r0022 | B9 AI layer | Teacher copilot drafts, class AI allow/restrict, tutor-mode session logs, lesson-grounded answers with citations, early-warning flags |
| r0023 | B10 open standards and exams | LTI 1.3 platforms and tools, QTI import runs, CASE export, Open Badges, qualifying-exam prep enrolments on the exam engine, agent API clients |
| r0024 | Study space (notebook) | Notebooks of sources per class, source snapshots split into passages, chat turns with checked citations, study tools (teacher-shared drafts), pupils' flashcard review state; adds `study_space` to the teacher's class AI controls |
| r0025 | Learner pathways (learning outcomes) | Teachers' changes to one pupil's route (pin, skip, confirm secure, clear), append-only with who, when and why; the pathway itself is worked out live and never stored |
| r0026 | Copilot lesson recaps | Widens copilot draft kinds with `lesson_recap` (B8 closure lessons, teacher-approved) |
| r0027 | Lessons ink | Pupils' handwriting on lesson worksheets and KG-3 letter formation (strokes in the Doha file store), the teacher's live pen marks per lesson section, the class plan's live-presenting state |
| r0028 | Study space PDF sources | Widens study source kinds with `pdf` (text read on the server, kept as passages with page numbers; the file is not stored) |
| r0029 | AI lab prompt studio | The log of prompt-studio runs (pupils Grade 8 and up with B9's permission, and class staff), with prompt and checklist versions, kept for the AI log period |
| r0030 | B7 oral transcripts | Teacher-confirmed transcripts of what a pupil said in an oral check (typed, or a draft from the server's own speech engine); no audio stored. B9 class feature `oral_transcribe` |
| r0031 | School questions | Questions schools and authorities write: who a question belongs to (nation, region or school), its author, whether it is kept for checks; the `school` section |
| r0032 | Student protection policy | A school's named protection officer and deputies, the school's own dates for each year (policy shared, staff trained, reviewed), five more kinds of concern, the member of staff an allegation is about, which outside body a case was referred to, investigation steps |
| r0033 | Wellbeing check-in | A pupil's tapped answers (belonging, worry, sleep, "I would like to talk") by school week, whether an adult looked in, and parents' yes or no (append-only) |
| r0034 | Staff names | The name a school gives a member of staff, on their school membership, shown to families and colleagues instead of a sign-in email |
