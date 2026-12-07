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
| r0007 | WS10 | National and regional aggregates and suppression records (reserved; after WS5) |
| r0010 | WS12 | Thinking skills: pupils' plan and review reflections (tapped choices, optional short note where allowed) and class-level thinking routine sessions |
| r0008 | Phase 3 subjects | Standards worded in English or Arabic (`language` per framework, Arabic text optional when English is given), the `technical` stream; learning-loop assignments, sittings and focus carry their subject |
| r0011 | P5 reading fluency | KG-3 reading fluency: readings (teacher-marked counts and error positions, server-timed, tier, benchmark band, method and profile keys), reading weeks, parents' audio consents (append-only), recording references with delete-after times. Chained on r0008 for now; re-chain after r0009/r0010 at consolidation |
| r0012 | WS6 readiness | Pupils' secondary tracks (append-only history), pathway interests, stored readiness-v1 reviews (counts by status, guidance, next steps; no percentage or predicted score). Chains on r0008 for now; r0009 to r0011 belong to other threads (AI feedback, thinking skills, reading fluency), so re-chain at consolidation |
| r0009 | WS13 | Teacher-approved AI feedback: writing tasks with success criteria, pupil drafts (safeguarding flag), teacher-released feedback with the AI draft and edit share, AI draft request log (no marks) |
