# Adding a new exam (GRE, GMAT, CFA and others)

Examutor is built as a tutoring service with the Digital SAT as its first course. Accounts,
families, the five app tabs and the Test, Learn, Practise, Re-test loop are the same for every
exam. What changes per exam is content and the exam's own rules. This page says where each piece
lives and what a second exam needs (2026-11-04).

## What is already exam-agnostic

| Piece | Where | Keyed by exam? |
| --- | --- | --- |
| Exam list | `content/exams.json` (id, name, status `live`/`planned`, `listed`, content folder, disclaimer) | Yes |
| Content folder lookup | `backend/app/modules/curriculum/exams.py` (`content_dir(exam)`) | Yes; every content reader goes through it |
| Enrolment | `identity_enrolments` (student, exam); `PUT /students/{id}/enrolments` accepts live exams only | Yes |
| Accounts and families | learner or parent accounts, children, consent (`ACCOUNTS.md`) | Not needed: one account, many courses |
| Public course list | `/courses` and `lib/catalogue.json` `exams` | Yes; unlisted planned exams never reach the web bundle |
| Course switcher | account menu, "Course" (`web/components/app-nav.tsx`) | Yes, from the student's enrolments |

## What still assumes the SAT (do these with the second exam, not before)

These are deliberately left as they are until a second exam is real, so we do not build an
abstraction nobody uses yet. Each is a small, mechanical change.

1. **Question bank**: add `exam_code` to `question_bank_questions` (default `'sat'`), import per
   exam folder (`content/<exam>/items`), and filter by it in practice and mocks.
2. **Learner data**: add `exam_code` to practice sets, mock attempts, flashcards, lesson progress,
   trap rounds and study plans (default `'sat'`), and pass the current course from the web app.
   Skill ids must be unique across exams; prefix new ones (for example `GRE-QR-01`).
3. **Content readers**: `forms.py`, `lessons.py`, `skills.py`, `traps.py`, `videos.py`,
   `templates.py` and the importer call `exams.content_dir("sat")`; make them take the exam.
4. **Scoring and routing**: each exam gets its own versioned methods in `app/modules/scoring`
   (invariant 3) and its own `test_structure.json`. An LLM never decides them (invariant 1).
5. **Web**: the catalogue builder writes one outline per live exam (today only the SAT's), the
   course page becomes `/courses/[exam]`, and app pages read the current course from the switcher.
6. **Copy and legal**: the exam's trademark disclaimer (in `exams.json`), an official-specification
   record like `docs/assessment/official-specification.md`, and original content only (invariant 9).

## Steps for a new exam

1. Add the entry to `content/exams.json` with `status: "planned"`, `listed: false`.
2. Write `content/<exam>/` with the same layout as `content/sat/`: `blueprint/` (skills,
   test structure, question schema, source register), `items/`, `lessons/`, `plans/`, `traps/`,
   `scoring/`. Every item goes through `docs/assessment/REVIEW_WORKFLOW.md`.
3. Make the "still assumes the SAT" changes above in small PRs, each with tests.
4. Set `listed: true` when Atif approves naming it publicly ("Coming later" on `/courses`).
5. Set `status: "live"` when its bank meets the launch bar; it then appears on `/courses`, in
   sign-up and in "Add a course" for each student.
6. Run `node web/scripts/build-catalogue.mjs` and the full checks in `CLAUDE.md`.

`backend/tests/test_account_types.py::test_exam_registry_points_at_existing_content` fails if a
live exam is missing its content folders.


## Status after the GRE and GMAT work (2026-11-10)

Done on the way to the second exam: `exam_code` on questions, forms and attempts (migrations 0016 and
0017); per-exam importer, skill catalogue, lesson list, practice sets and mock forms; typed marking
for every GRE and GMAT answer type; a mock runner that follows each exam's section order and break
rule; deterministic GMAT flow rules; `buildExamOutline(exam)` in the web catalogue builder (checked
by tests, not in the bundle while an exam is unlisted). Still SAT-only: traps, videos, study plans,
the learning path, flashcards deck source, the web course page, GMAT section runner and GMAT scoring.
Full list and order: `docs/product/GRE_GMAT.md`.
