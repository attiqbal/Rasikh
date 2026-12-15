# Rasikh 2031 build: workstreams and merge plan

Design: "Rasikh 2031: target design" (https://claude.ai/artifact/NoFhrTUQdC2pQi25Rj5hcy), approved by Atif on 15 Dec 2026 with decisions D1-D7. Read CLAUDE.md and ADR 0003 first. Every PR answers: who learns better, how we will know, what it costs pupils and teachers in time.

## Branches

- `claude/rasikh-consolidated` (PR 31): today's Rasikh. Do not merge it into main and do not push to it.
- `rasikh-2031`: the integration branch for this build, cut from PR 31 at d067b72. Every workstream branches from it and opens a **draft** PR into it.
- Workstream branch names: `b2031/<id>-<slug>`, for example `b2031/b3-assignments`.

## Merge plan (to avoid rework)

1. **Contracts first (B0, within the first hours).** B0 lands `app/modules/contracts` with the shared interfaces below, as a small PR merged into `rasikh-2031` before anything else. Other streams code against these signatures from the start; they never import another stream's module internals.
2. **Merge order into `rasikh-2031`:** B0, B12, B1, B4, B2, B11, B3, B6, B5, B7, B8, B9, B10. A stream may merge out of order only if it depends on nothing unmerged.
3. **Integration cadence:** the integration thread merges each green draft PR into `rasikh-2031` as soon as its turn comes (merge commit, never squash or rebase of other people's commits). After each merge, every open stream runs `git merge origin/rasikh-2031` into its own branch within a few hours, not only at the end. No rebasing of shared branches.
4. **Migrations:** each stream owns exactly the number reserved in `RASIKH_MIGRATIONS.md` (r0013-r0023). Write it with `down_revision = "r0012"`. When merging `rasikh-2031` into your branch, change only your own `down_revision` to the current head. Single-head CI must pass before merge.
5. **Shared files** (edit only by appending, in your own clearly marked block, and expect merge conflicts there to be trivial): `backend/app/main.py` router list, `backend/pyproject.toml` import-linter contracts, `web/messages/{en,ar}.json` (keys prefixed with your stream id, for example `b3.`), `app/modules/policy` setting registry (one file per stream: `policy/catalogue_<id>.py`, imported from the registry).
6. **Done means:** backend and web checks from CLAUDE.md pass, i18n lint passes, WCAG 2.2 AA checked on new screens in Arabic and English, PDPPL export and erase cover your new tables (register with the B0 privacy hook).
   - **Every new table, in its models file:** `classify("<table>", Classification.C0|C1|C2|C3, "<retention rule in words>")` from `app.modules.contracts.privacy` (NCSA levels: C3 children's data, welfare, health, credentials; C2 staff personal data and school operations; C1 configuration, reference data, aggregates; C0 public). DATA-6.
   - **Every table holding a pupil's or a person's data:** `register_personal_data("<table>", "<column>", export_fn=None, erase_fn=None, keyed_by="pupil"|"user")`. Give `erase_fn` when erasing must also remove files from the store or keep an anonymised aggregate. DATA-2.
   - **Every screen or export that shows staff a pupil's data:** `log_access(db, viewer_id=..., pupil_ids=[...], what="<stream>.<screen>", organisation_id=...)` from `app.modules.contracts.privacy`. It feeds the parent and pupil privacy view ("who saw this child's data and when").
   - `tests/test_privacy_registry.py` (B0) fails for any unclassified table and for any table with a `pupil_id` column or a foreign key to `schools_pupils` that is not registered. Test against fakes in `app.modules.contracts.testing`.
7. When all streams are in, one PR `rasikh-2031` into `claude/rasikh-consolidated` (or main, if PR 31 has merged by then) goes to Atif for review.

## Shared contracts (B0 owns; others consume)

- `contracts.files`: `FileStore.put/get_signed_url/delete`, stored in a Doha-region bucket; local disk in dev.
- `contracts.standards_tags`: `StandardTag(framework_id, standard_code)` and `tag_object(kind, id, tags)`; every lesson, resource, assignment, item and mark carries tags.
- `contracts.evidence`: `EvidenceEvent(pupil_id, standard_code, source: practice|teacher|supervised|oral|project, score, at)`. Practice evidence never becomes reported evidence (ADR 0003).
- `contracts.notify`: `Notifier.send(recipient, template_key, data, urgency)`; honours quiet hours and digests (B5 implements; others call).
- `contracts.safeguarding`: `raise_flag(source, subject_ids, reason, excerpt_ref)`; B6 implements the queue, B5 and B9 call it.
- `contracts.meetings`: `MeetingProvider` adapter: `create_session/update_session/cancel_session/get_join_info/list_artifacts/get_attendance`.
- `contracts.ai_access`: `ai_allowed(class_id, pupil_id, feature)`: combines authority permission, school setting, teacher allow/restrict per class (D4) and under-13 rules.
- `contracts.privacy`: `register_personal_data(table, pupil_column, export_fn, erase_fn)`.

## Workstreams

| Id | Stage | Scope | Owns (module / web) | Migration |
|---|---|---|---|---|
| B0 | L0 | Contracts above; `files` module with Doha storage; privacy export and erase hook across existing modules; WCAG 2.2 AA audit and fixes of existing screens; confirm Examutor exam engine (assessment, scoring, question_bank) is the exam engine for Rasikh checks | `contracts`, `files`, `privacy` | r0013 |
| B1 | L1 | Subjects, teacher allocations, timetable periods and lesson slots, staff CSV import, class page tabs shell (overview, lessons, resources, assignments, grades) | `timetable`; `web/app/app/school/class/[id]/layout` | r0014 |
| B2 | L1 | Rosenshine lesson template tagged to standards, lesson publish and versions, resource library with folders, versions, search in Arabic and English | `lessons`, `library`; class tabs lessons and resources | r0015 |
| B3 | L1 | Assignments and homework, submissions (text, file), rubrics, next-step feedback, gradebook with audit, auto-built spaced retrieval, teacher-set mastery bar and catch-up groups | `assignments`, `gradebook`, `retrieval`; tabs assignments and grades | r0016 |
| B4 | L1 | Staff sign-in with Microsoft Entra and Google, MFA for staff, OneRoster 1.2 CSV import | `identity` additions in `identity/sso*.py`, `roster_import` | r0017 |
| B5 | L2 | Notifier implementation, notices, digests, logged parent-teacher messages with quiet hours and leader visibility, weekly teacher-approved parent message, KG-6 portfolio | `comms`, `portfolio` | r0018 |
| B6 | L1/L2 | Welfare concern queue: concerns, flags, escalation, case audit, need-to-know access for the welfare team | `safeguarding` | r0019 |
| B7 | L2 | Supervised in-class and oral checks feeding the learner profile; one-click school evidence pack for quality ratings | `evidence_pack`, additions to `learning_loop` via its service only | r0020 |
| B8 | L3 | Closure mode workflow, meeting-provider adapters (Zoom, Microsoft Teams, Google Meet, plus manual link), attendance reconciliation, printable and offline lesson packs | `continuity`, `meetings` | r0021 |
| B9 | L4 | Teacher copilot drafts, class-level AI allow/restrict (D4), tutor mode inside set tasks with logs, ask-this-lesson with citations, Arabic quality tests, explained early-warning flags | `ai_gateway` additions, `copilot`, `early_warning` | r0022 |
| B10 | L5 | AI-literacy standards strand, LTI 1.3, QTI 3 import/export, CASE export, Open Badges 3.0, qualifying-exam preparation on Examutor's engine (D3), scoped agent API | `interop`, `exam_prep` | r0023 |
| B11 | L1 | AI as a KG-12 subject (Atif, 15 Dec): standards framework, scope and sequence, hands-on activities within the under-13 AI rules. Owns the AI-literacy standards; B2's cross-subject AI tags map to B11 codes, and B10 no longer builds an AI-literacy strand | `content/standards/qa-ai-*.json`, `content/curriculum/ai/`, `docs/architecture/AI_SUBJECT.md`, one append-only line for subject `ai` (prefix `AI.`) in `standards/subjects.py` | none |
| B12 | L0-L1 | Rasikh 2031 experience and design system (see "Features from the future"): design tokens, Arabic-first typography, light and dark, motion with reduced-motion respect, the Today view shell, command bar, voice input shell, accessible component library every stream uses | `web/components/ui/`, `web/styles/tokens*`, `web/app/app/today/`, `web/components/command-bar*`, `web/components/voice*` | none |

Streams that need another stream's feature before it merges use the contract and a fake in tests; they never wait.

## Qatar national requirements (acceptance criteria)

Atif asked (15 Dec) that everything built meets or exceeds Qatar's national requirements: QNV 2030, NDS3, MoEHE strategy and curriculum, private-school licensing and quality rating, PDPPL, NCSA and MCIT AI rules. The traceability doc is https://claude.ai/artifact/Udvypu3Bf5AnZddrALcGXM. Its last section, "Acceptance checklist per build stream", lists the requirement IDs for each stream and for every stream. **A PR is done only when it meets those lines, or states in the PR description which line it cannot meet and why.**

Scope added by that review (no new stages):

- **B0:** PDPPL Article 16 makes children's, health and religion data "special nature". Real pupils need the NCSA permit first: add a hard gate setting (off until the permit is recorded). Also a 72-hour breach runbook, DPIA, record of processing, privacy notices, a processor agreement template, data classification per table, and an NIA gap assessment (needed for the ministry link, D2).
- **B1:** Weekly-minutes check against the 2027-28 rule (Arabic 300/270/120 by stage, Qatar History 45). Attendance stays a setting, off by default; when on, it includes the Law 25/2001 absence-notice workflow.
- **B2:** Add Islamic Education and Qatar History and Citizenship standards (placeholders labelled until official data) and an exemption record. Tag QNCF's 7 competencies and the AI-literacy and data-science strand from L1, not L5 (the ministry adds AI across stages from 2026-27). B10 keeps only the CASE export.
- **B7:** Map the evidence pack to the national identity rating's 16 criteria and 1-4 scale, and draft the data sections of the school educational plan used in licensing.
- **B9:** MCIT AI principles as release tests: bias checks, compute reporting, AI-use notices to users, a named owner per AI feature.

Open decisions for Atif (do not build either way yet; keep both behind settings): teacher-level results visible to school leaders, and the attendance default.

## Features from the future (Atif, 15 Dec)

Atif wants the whole platform to feel like it comes from the future. Every stream ships at least its signature features below, built on B12's design system. The rule that decides between two options: **the future-feeling one wins only if it also saves teacher time or deepens learning**. Never through more screen time, rankings, streak pressure, emotion or face analysis, or AI that decides marks; the safety, evidence and Qatar rules above still apply.

Common to all screens (B12): a Today view that shows each person only what matters now; a command bar where a teacher types or says in Arabic or English "set retrieval quiz on fractions for 7B Thursday" and sees a preview before anything happens; voice input everywhere; instant, offline-first screens; Arabic-first typography; full accessibility.

| Stream | Signature features |
|---|---|
| B0 | Parent and pupil privacy view: who saw this child's data and when, where it is stored (Doha), one-tap export; live compliance status for the school |
| B1 | Timetable solver: a deterministic engine that builds a clash-free timetable meeting the weekly-minutes rules in seconds, with drag to adjust and instant rule checks |
| B2 | Lesson studio: pick a standard, get a Rosenshine lesson draft in Arabic and English with worked examples and checks for understanding, ready for the teacher to edit and approve; living versions; read-aloud with a diacritics toggle; interactive simulations and 3D models embedded from approved sources |
| B3 | Knowledge map: each pupil's standards shown as a growing map, never a ranking; photo or handwriting submission read by OCR; voice feedback; retrieval quizzes that build themselves from what was taught |
| B4 | Passkeys for staff, picture or QR sign-in for KG to Grade 2, ready for national digital ID |
| B5 | Every message in the parent's own language, drafted by AI and approved by the teacher; a one-tap "how is my child doing this week" summary; voice notes; quiet hours honoured automatically |
| B6 | Pattern alerts that connect small signals across staff into one concern for the welfare lead, always to a person, never an automated judgement |
| B7 | Live rating-readiness tracker against the 16 national criteria; oral checks with transcription that the teacher confirms |
| B8 | One-tap closure that converts the timetable, sends notices and opens remote lessons in minutes; live Arabic and English captions; AI recap of a lesson from the teacher's notes, approved by the teacher |
| B9 | Class pulse: during a lesson, the teacher sees which misconceptions are appearing from pupils' answers; a Socratic tutor that speaks Arabic and never gives the answer first; copilot that carries out multi-step jobs after the teacher signs off |
| B10 | Learner passport: a portable wallet of verified achievements (Open Badges); a scoped agent API so approved AI assistants can work with Rasikh under school control |
| B11 | AI lab: safe, age-appropriate sandboxes where pupils train small models and test AI critically, inside the under-13 rules |

## Fully digital, any device; ink is a first-class input (Atif, 15 Dec)

Atif's picture: going to school should feel fully digital, the way a pupil with a tablet and pencil would experience it. That is an illustration, not a device rule. A laptop, a tablet with a stylus, a touch screen and a phone are all first-class, and printable packs keep paper possible. Each screen adapts to the device and input in hand: keyboard and mouse, touch, pen or voice. Pen ink is one first-class input among these, and where a pupil has a pencil it works everywhere. Writing by hand helps young pupils learn letters and remember content, so ink matters for learning, not only for looks.

Rules for every pupil-facing screen:

- **Every input works everywhere.** Keyboard, touch, voice and pen each work on every pupil task. Where a pen is present, any answer box, worksheet, maths step, diagram or Arabic letter can be written with the pencil. The teacher can require a particular input for a task (for example handwriting for letter formation); otherwise the pupil chooses.
- **Handwriting in Arabic and English**, including Arabic letter forms, diacritics and right-to-left lines, and maths notation. Recognition runs on the device where possible. Recognised text is shown back to the pupil to confirm; recognition never marks anything by itself (invariant 1).
- **Ink is the record.** Strokes are kept as vector data (format owned by B12, stored through `contracts.files`) so teachers see the working, not only the final answer. Handwriting is personal data: covered by the privacy hook and erase.
- **Pen behaviour:** pressure and tilt where available, palm rejection, undo, lasso, eraser on the pen's back where the device supports it, zoom, low latency. Full keyboard use on laptops; touch targets at least 44 by 44 pixels; large-type mode for KG to Grade 2.
- **Offline first.** Ink work saves locally and syncs later without loss; conflicts are shown, never overwritten silently.
- **Wellbeing still applies:** time caps, quiet hours and no streak pressure; tasks can be printed and photographed back.

Who builds what:

| Stream | Device and ink work |
|---|---|
| B12 | The ink canvas component and stroke format, handwriting-recognition adapter, pen and touch design tokens, responsive layouts for laptop, tablet (portrait and landscape) and phone, keyboard shortcuts, large-type mode |
| B2 | Lessons and worksheets as pages pupils can write on; teacher annotates slides live with the pencil |
| B3 | Typed, ink and file submissions; ink or typed marking by teachers, working shown in the gradebook, photo-of-paper submission as fallback |
| B7 | Supervised in-class checks answered on any device, typed or in ink, with recognition confirmed by the teacher |
| B8 | Offline lesson packs with ink work that syncs on reconnect |
| B9 | Tutor and class pulse read pupils' handwritten working (only where AI is allowed for that class and age) |
| B11 | AI lab activities that pupils draw and write into, for example training a small model on their own handwritten digits, on device |
| B2 (with the existing reading-fluency module) | Arabic letter-formation practice with stroke order for KG to Grade 3, teacher-confirmed |
