# Study space (Rasikh's notebook)

A teacher gathers sources for a unit in a notebook: released lessons, text resources from the
library, standards wording, their own notes and PDFs. Pupils of the class ask the notebook questions
and study with the tools the teacher shares. Every answer and every study-tool item cites the
exact passage it comes from, and a tap opens that passage with the quoted words marked.

Code: `backend/app/modules/study_space/` (service, API, Leitner review),
`backend/app/modules/ai_gateway/notebook.py` (prompts and citation checks),
`backend/app/modules/ai_gateway/safety_screen.py` (pupil message screen), migration `r0024`,
`web/components/study-space.tsx`, `web/lib/study.ts`. Screens: class tab **Study**
(`/app/school/class/[id]/study`), a notebook (`/app/study/[id]`), and a card on the pupil home.

## Who learns better, how we will know, what it costs

- **Who learns better:** pupils revising a unit get explanations from their own teacher's
  material (not the open web), retrieval practice (flashcards spaced by Leitner boxes, practice
  questions answered before the "what a good answer includes" check) and a question back in
  guide mode, which makes them think rather than copy. Teachers learn what pupils could not
  find in their sources.
- **How we will know:** the teacher's "What pupils needed" view (questions the sources could
  not answer, passages answers leaned on, cards three or more pupils found hard); flashcard
  review counts per card; study-tool edit share (how much teachers change AI drafts).
- **Cost in time:** a teacher spends a few minutes picking sources and reviewing each tool
  before sharing; pupils spend no time on setup. No marking work is added.

## How it differs from NotebookLM

| | NotebookLM | Rasikh study space |
|---|---|---|
| Citations | The model cites; nothing checks it | Code checks every quote is in the passage it names; uncited points are dropped, never shown |
| Sources | Anything the user uploads | Teacher-curated: released lessons (pupil text only, never check answers or teacher notes), library text, standards, notes |
| Pupil chat | Answers directly | Guide mode by default: explains from the sources and asks one question back; never solves exercises. Explain mode only where the school allows it |
| Safety | General model safety | Fixed, tested screen on every pupil message before any model; welfare lead gets a flag |
| Control | The user | Authority, school, teacher (per class), parent consent, minimum grade: B9's gate |
| Study tools | Shared at once | Drafts until the teacher edits and shares; edits re-checked |
| Practice | Quizzes with answers | Open questions with "what a good answer includes"; no answer keys or marks (invariant 1) |
| Flashcards | Flip cards | Spaced review (Leitner, deterministic); the pupil's own record, never evidence |
| Audio | Generated podcast audio on servers | Two-voice script read aloud by the device's own voices; no audio made or stored |
| Without AI | Not useful | "Find in sources" (plain word overlap) still works; refused or failed answers show the closest passages |
| Language | Multilingual | Arabic-first: MSA quality gate, RTL screens, Gulf voices preferred for listening |
| Insight | None for a teacher | What pupils asked that the sources could not answer; hardest cards (3+ pupils, never who) |

## Rules and where they are enforced

- Pupils see a notebook only when shared, and only enabled sources (`service._pupil_notebook`).
- Pupil AI goes through `contracts.ai_access` with feature `study_space` (teacher's class
  control, authority permission, school switch, minimum grade, parent consent). Teacher chat
  and study tools go through the copilot's permission.
- Model calls need a configured provider and either a model hosted in Qatar or the authority's
  PDPPL transfer permission (`feedback.ai_transfer_permitted`), as in B9.
- Pupil questions are masked, kept for `ai.pupil_log_days`, registered for PDPPL export and
  erase, classified C3. Refused questions keep none of the pupil's words.
- Settings: `study.pupil_questions_per_day` (20), `study.pupil_explain_mode_allowed` (off),
  `study.tools_per_teacher_per_day` (20).
- `import-linter`: the study space never reaches scoring, assessment, billing or the loop's
  services; nothing that decides attainment or reports reads it.

## PDFs as sources

A teacher can add a PDF (at most 10 MB and 200 pages). The server reads its text once with
deterministic code (`study_space/pdf_text.py`, pypdf, no AI), page by page. The text is masked
like a teacher's note (emails, links and numbers that look personal) and kept as passages, each
with its page number, so a citation opens on the right page. The file itself is not stored:
only the words are. Arabic presentation forms are folded to ordinary letters (NFKC). Scanned
PDFs (pictures of text), password-locked and broken files are refused with a reason the teacher
can act on. Some PDFs store Arabic in visual order, so the words can come out reversed. The
teacher should open the source after adding it and check that it reads correctly. Migration
`r0028` widens the source kinds.

## Safety screen

`screen-v3` normalises the text (letter forms, diacritics, elongation, chat spelling, digits
standing in for letters, letters typed one at a time) and
matches English, MSA and Gulf Arabic patterns for self-harm, abuse, inappropriate contact,
distress, bullying and (v3) first-person threats to hurt someone else or bring a weapon to
school. Measured in `tests/test_safety_screen.py`: all 32 dry-run phrases (the
older screen caught 15), 39 of 40 held-out phrases on first run (the miss, an overdose
phrasing, was then added), no false alarms on 27 ordinary school questions. It is a screen, not
a diagnosis; an Arabic-speaking safeguarding lead should review the patterns before pilots.
Since 21 Dec 2026 every other pupil-facing AI path (task tutor, ask this lesson, feedback
drafts, the exam-prep tutor) also runs this screen: `mentions_harm` and the tutor's check are
the screen or the older patterns, so they can only catch more. v2 stops treating "this question
is killing me" (schoolwork as the subject) as self-harm. The fixed reply, in Arabic and English,
names a trusted adult, 999 and the AMAN Centre's 919 line; the authority setting
`ai.safety_helpline` can leave out 919.

## Not yet

- Reading other files (Word, slides) as sources; reading scanned PDFs (needs on-server OCR).
- Pupils' own private notebooks and notes as sources.
- A real-model evaluation in Arabic with a teacher (the stub and checks are tested; the model
  is not).
- B9's `ask_lesson` endpoint still binds `NoLessons`; the study space binds B2 through
  `study_space.ports.B2Lessons`, which B9 could reuse.
