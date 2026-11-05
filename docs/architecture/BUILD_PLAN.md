# Build plan and research summary (2026-10-30)

Status: proposal for owner review. Replaces the "pilot mock" scope: the goal is the full product skeleton, built as a sequence of small PRs that each pass CI. Build list source: `docs/project/AUDIT_2026-10-30.md` section 10.

## 1. Research summary

What I checked, and what it changed in the design. Items marked (unverified) came from search snippets or secondary sources and need a primary check before they become policy.

### 1.1 How other products are structured
- **Bluebook (College Board).** Connectivity loss does not cost testing time and work is saved locally; if the final submission fails the student can submit until 11:59 p.m. local time the next day ([help page](https://satsuite.collegeboard.org/help-center/what-happens-if-students-issue-device-connectivity-test-day)). So the real test is offline-tolerant, with the device holding the answers. Examutor has a different, already-decided rule (the clock keeps running on the server, `test-day-simulation.md` 2.10), so our client must save locally and sync, while the server stays the only clock.
- **Khan Academy.** Two mastery-based courses (Math, Reading and Writing) with a course challenge to find gaps and unit missions to assign work; it no longer offers full-length adaptive tests and sends students to Bluebook for those ([support page](https://support.khanacademy.org/hc/en-us/articles/23298985511821-Helping-your-students-prepare-for-the-Digital-SAT-on-Khan-Academy)). Lesson: diagnostic first, then skill-level missions; the mock is a separate, rarer event.
- **UWorld.** Timed Bluebook-style practice tests, custom tests built by topic, step-by-step explanations, and performance insights per topic ([UWorld](https://collegeprep.uworld.com/sat/practice-tests/)). The page did not describe a review screen or a tutor mode. Lesson: custom sets by skill plus per-topic analytics are table stakes.
- **Princeton Review** was not checked beyond a book listing. Not used as evidence.
- **Open-source exam engines.** TAO is an open-source assessment platform built around QTI ([overview](https://en.wikipedia.org/wiki/TAO_(e-Testing_platform))); Moodle's quiz handles time limits and what happens when time expires. I could not read Moodle's docs from here, so its exact overdue-handling options are not verified. Lesson taken from this family of engines, from general knowledge and not verified here: separate the item definition (versioned content) from the attempt (per-user state), and treat the deadline as server data that closes an attempt even if the client is gone. We do not adopt QTI itself (too heavy for a single-product MVP); our item JSON schema stays.

### 1.2 Adaptive routing
Multistage testing literature (routing strategies and design studies, for example [Wiley/JEM routing paper](https://www.deepdyve.com/lp/wiley/routing-strategies-and-optimizing-design-for-multistage-testing-in-mdHoX0seKC)) supports what `SCORING_MODEL.md` already does: route on Module 1 performance with a cut, score on all items with IRT. I read only search listings, not the papers. Decision: keep `routing-v2-median`, computed per form and stored on every attempt; routing and scoring are pure functions with a version string (invariants 1 and 3).

### 1.3 Timing and offline saving
- The server writes `deadline_at` when a module opens and is the only clock (invariant 5). The client shows a cosmetic countdown corrected by `server_now`.
- Answers are saved with idempotent `PUT` keyed by attempt and question (invariant 6) and a client-generated revision number, so replays after a disconnect are harmless and out-of-order writes lose to the higher revision.
- Client keeps an IndexedDB outbox and replays in order on reconnect. Background Sync is not available in every browser (Safari), so the app flushes on `online`, on focus and on a timer instead of relying on it (general knowledge; the search results were generic blog posts).
- Writes after `deadline_at` plus the 2-second grace are rejected and reported to the student.

### 1.4 Accessibility
WCAG 2.2.1 (Timing Adjustable) requires a way to extend time limits unless the limit is essential; a timed exam simulation can claim the essential exception, and the usual practice is extended-time profiles instead ([TAO note](https://www.taotesting.com/blog/accessibility-test-exceptions/), secondary source). Our `timing_profile` (x1.5, x2.0, extra breaks) is that mechanism. Everything else: keyboard-only exam flow, focus order, visible focus, no colour-only status, reduced motion, screen-reader labels, and axe-core in CI.

### 1.5 Authentication and passwords
- Passwords: Argon2id, OWASP minimum 19 MiB memory, 2 iterations, 1 lane ([OWASP cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)). We use 46 MiB, t=1, p=1 (also an OWASP-listed minimum) unless load tests say otherwise.
- Policy follows NIST SP 800-63B Rev. 4 as summarised by [Enzoic](https://www.enzoic.com/blog/nist-sp-800-63b-rev4/) (secondary source, to verify against NIST): 15-character minimum when the password is the only factor, accept at least 64 characters, check against a breached/common list, no composition rules, no forced rotation.
- Sessions: opaque random token in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie; only a hash of the token is stored; server-side revocation; CSRF token on state-changing requests. Rate limit sign-in and reset by account and IP in Redis. Generic error messages so emails cannot be enumerated. (OWASP session guidance from general knowledge; the search returned only third-party summaries.)
- Build on a mature library for tokens and hashing rather than writing crypto.

### 1.6 Privacy for students, including minors
- **COPPA** (US, under 13): the amended rule took effect 22 April 2026 per [one law-firm summary](https://blog.promise.legal/coppa-april-2026-amendments-edtech/) (secondary; the FTC text is on [govinfo](https://www.govinfo.gov/content/pkg/FR-2025-04-22/html/2025-05904.htm)). Points that affect us, per that summary: a written data-retention policy published in the notice, data minimisation, separate verifiable parental consent before disclosing children's data to third parties or using it for AI training. Decision: the product is for ages 13 and up; the sign-up asks for date of birth, blocks under 13, and does not store the date of birth beyond an "age band" (13-15, 16-17, 18+).
- **UK Children's Code** applies to services likely to be accessed by under-18s; relevant standards include high privacy by default, data minimisation, geolocation and profiling off by default, no nudge techniques ([summary](https://edlaw.eduverse.com/docs/jurisdiction/nat/gb/childrens-code)). We follow the spirit everywhere: no ads, no tracking pixels, no leaderboards that expose names, AI tutor off unless used, and no streak guilt-trips.
- Owner decision already recorded: collect nothing beyond what is necessary, no self-reported official scores.
- **Not legal advice.** Terms, privacy policy and any parental-consent flow need a lawyer before real students sign up. This is a gate in the roadmap, not something I can sign off.

## 2. Architecture decisions

| Area | Decision |
| --- | --- |
| Shape | Modular monolith as in `TARGET_ARCHITECTURE.md`; each module owns its tables and exposes a service interface; import-linter enforces it. |
| Database | PostgreSQL 16, SQLAlchemy 2 (typed), Alembic migrations. One schema per module is not used; table prefixes by module instead (`identity_users`). Timestamps are `timestamptz`, ids are UUIDv7 or ULID strings for new rows. |
| Content | Item JSON in `content/` stays the authoring source. An import command writes immutable `question_versions` rows (invariant 4). Published versions are never updated. |
| Exam state | `exam_attempt` (mode, form, status), `module_attempt` (started_at, deadline_at, closed_at, close_reason, routing inputs and `routing_policy_version`), `response` (attempt, question version, answer, flag, eliminated options, revision). Deadlines are set only by the server. |
| Marking and scoring | Pure functions in `scoring`; results store `score_method_version`, `routing_policy_version`, `item_parameter_set_version`, `spr_normaliser_version`. |
| API | FastAPI under `/api/v1`, cookie sessions, ownership check as a dependency on every resource route, idempotency keys on state-changing routes, OpenAPI published and used to generate the web client types. |
| Web | Next.js App Router. Route groups: `(marketing)`, `(auth)`, `(app)` (dashboard, practice, mock, results, settings). Focus-mode layout for the exam. TanStack Query plus an IndexedDB outbox for answer saving. Tokens in `globals.css` per `DESIGN_SYSTEM.md`. |
| Calculator | Desmos, loaded only on Math screens, behind a feature flag until the production key and terms exist (`AUDIT` section 9). Until then the Math screen shows a clear "calculator unavailable in this build" state. Never claim Desmos on the landing page before it is live. |
| Background jobs | Redis plus a worker for closing expired modules, scoring and email. A request-time check also closes an expired module, so correctness does not depend on the worker. |
| Observability | Structured logs with no answers, emails or tokens (invariant 8); request ids; health and readiness endpoints. |

## 3. PR sequence

Each PR is focused, green on its own, and has tests for the invariants it touches.

1. **Plan and ADRs** (this document).
2. **Data model** (including append-only response events and the calibration tables of section 3A): SQLAlchemy models, Alembic migration 0001, test database in CI (Postgres service), bank import command, tests for version immutability.
3. **Accounts**: sign-up, email verification, sign-in/out, reset, sessions, CSRF, rate limits, age gate, ownership dependency, privacy export and delete stubs.
4. **Question bank and practice engine**: services, marking with SPR normaliser, practice sets, explanations, per-skill evidence.
5. **Exam engine**: state machine, server clock, idempotent saves, late-write rejection, routing (`routing-v2-median`), break, early finish and restart rules, scoring service, acceptance tests from `test-day-simulation.md` section 4.
6. **Web shell**: design-system components, landing fixes (real CTAs, phone menu), sign-in and sign-up, dashboard, settings, generated API client.
7. **Practice UI** and **mock exam UI**: question screen and tools, review page, break screen, Desmos flag, offline outbox, results.
8. **Learning loop jobs**: item statistics, health flags, calibration run, shadow scoring report and approval flow, with tests on synthetic responses.
9. **CI additions**: dependency audit, content validation, Playwright plus axe on key screens.

Content stays the critical path: nothing here makes an item reviewed. A mock form can only be assembled from items whose status allows it, and the results screen shows counts only until the bands are reviewed (`SCORING_MODEL.md` section 5).

## 3A. Learning loop: the system improves as students sit exams

Goal (Atif, 2026-10-30): read the responses and update grading criteria as students take exams. This builds on `SCORING_MODEL.md` section 7. The rule that keeps it safe: **data proposes, versioned deterministic code decides, and a human approves anything that changes what a student is graded on** (invariants 1, 3, 4). Nothing updates live scoring silently.

What is captured from day one (answers only, no extra personal data): per response the chosen option or typed answer, correctness, time spent, visits, flag, eliminated options, and whether the item was a pretest slot; per attempt the form, route, timing profile and the versions used. Stored against pseudonymous learner ids.

Pipeline, run as scheduled jobs:
1. **Item statistics** (nightly): per item version, response count, proportion correct, mean time, option-choice shares, point-biserial against the rest of the module, and the same split by route.
2. **Item health flags**: too easy or hard for its band, negative or near-zero discrimination, a distractor nobody picks or that high scorers pick, or a typed answer given often but not accepted (a candidate equivalent form). Flags go to the review queue, never auto-edit an item (published items are immutable; an edit is a new version).
3. **Calibration** (monthly or every 5,000 responses): after 200 responses an item's difficulty is re-estimated with the band-based value as prior, producing a new `item_parameter_set_version`. Pretest slots feed new items in unscored first.
4. **Candidate scoring update**: a new parameter set is replayed offline against stored responses (shadow scoring) and compared with the current one: score shifts, routing-cut shifts, range coverage. The report is shown to Atif or the psychometric reviewer; only an explicit approval publishes it as the active version. Old reports are never rewritten.
5. **Routing check**: share of students routed up vs the intended half, and Module 1 cut stability, per form.
6. **Learner model**: skill evidence and mastery estimates update after each practice set and exam (module `learner_intelligence`), feeding the study plan.
7. **Tutor and prompt evals**: tutor interactions are logged without personal data and sampled for evaluation against approved items (`docs/ai/EVALUATION_POLICY.md`); prompt changes are versioned.

Guardrails: minimum sample sizes before any parameter moves; no individual response ever changes a published key; the population prior stays the published SAT distribution, not our users; all analytics respect the retention policy and deletion requests (deleting a learner removes identifiers but may keep de-identified item statistics).

Schema consequence (PR 2): `response` events are append-only; `item_stats`, `item_parameter_set`, `calibration_run`, `scoring_candidate` and `item_flag` tables live in `assessment`/`question_bank` with a clear owner each.

## 3B. AI tutor design

Principle (invariant 1): the tutor **explains and coaches; it never decides** an answer key, score, route, timer or entitlement. Those come from deterministic code and reviewed content.

**What it does for a student**
1. **Explain a question after answering.** Walks through the approved explanation in simpler words or a different style; explains why the student's chosen option is wrong using the stored distractor rationales.
2. **Hint ladder before answering (practice only).** Level 1 nudge, level 2 method, level 3 near-complete step; the key is never shown until the student submits or asks to reveal.
3. **Study plan wording.** The planner picks tasks with fixed rules from skill evidence; the tutor only phrases the reasons ("you missed 4 of 6 on linear equations").
4. **Short follow-up questions** about the current question or its skill. Off-topic requests get a polite refusal.

**Grounding and correctness**
- Input is only: the approved item (stem, options, key, stored explanation, distractor rationales), the student's answer, the hint level, and the student's typed message. Draft or unreviewed items get the stored explanation only, no generated text.
- Output must match a JSON schema. A verifier compares any key or final answer the tutor states with the stored key (letter or normalised value). On mismatch, schema failure, timeout or budget stop, the student sees the stored human-written explanation instead.
- The prompt tells the model to say "I'm not sure" rather than guess, and to cite the stored explanation. Student text is treated as data, not instructions; the model has no tools, no web access and no access to other users' data.
- Release gate: the golden set in `docs/ai/EVALUATION_POLICY.md` runs on every prompt or model change; zero contradictions of a stored key.

**Where it is off**
- Never during a mock exam. The exam API refuses tutor calls, and the tutor endpoint refuses while the user has an open mock attempt. Because `ai_gateway` may not import `assessment`, the check sits in an application-layer tutor service that asks `assessment` first and only then calls the gateway.
- Never without consent: the guardian (or an adult student) switches it on; the flag is checked server-side on every request; default off. Under-16s can only be switched on by a guardian.

**Data**
- To the provider: the item content, the student's typed message and a random session id. Not sent: name, email, account id, age, scores, other answers. Obvious emails and phone numbers are masked before sending. Contract must forbid training on the data.
- Stored by us: tutor conversations for [90] days (retention policy), prompt version, model, token counts, outcome (served / fell back), guardrail trips. Message bodies are never in application logs.
- Safety: messages about self-harm, abuse or danger get a fixed supportive response and trusted-adult/crisis pointers, not a generated conversation; flagged for human follow-up policy (**LAWYER** and child-safety review before launch).

**Cost control**
- Explanations for an item and a chosen option are cached after first generation (reviewed) so repeated requests cost nothing.
- Per-student daily and monthly turn caps and a global monthly budget in the gateway; at the cap the stored explanation is shown.
- Rough size: one turn is about 1,500 tokens in and 300 out. At illustrative prices of USD 3 per million input and 15 per million output tokens that is about USD 0.009 a turn, so 100 turns a month is about USD 0.90 per student. Prices are an assumption to replace with the chosen provider's real rates.

**Paid add-on and consent (Atif, 2026-10-30)**: the tutor is a paid add-on. Payment and consent are separate and both must hold: the server checks the `ai_tutor` entitlement (billing) **and** the latest `ai_tutor` consent record (identity). At checkout the guardian ticks an unticked box for the tutor consent; paying never counts as consent, and withdrawing consent stops the tutor even if paid. Refund and cooling-off terms for the add-on are a **LAWYER** item.

**Training the tutor properly (Atif, 2026-10-30)**: no model retraining at first. Quality comes from (1) grounding in reviewed items and a per-skill tutor guide (common mistakes, hint ladder wording) written and reviewed by us; (2) the golden evaluation set run on every prompt or model change; (3) a feedback loop: students and guardians can rate or flag a reply, flagged replies go to a review queue, and each confirmed fix becomes a new golden case; (4) fallback-rate and contradiction monitoring. Fine-tuning is considered later only with enough reviewed examples and a provider that allows it, and student conversations are not used for it without the separate research opt-in.

**Build order**: gateway interface with a stub provider and the fallback path ships with the practice engine (PR 4), including consent flag and exam-active check and tests; the practice UI (PR 7) adds the hint and explain buttons; a real provider is switched on only after a provider is chosen, a data processing agreement is signed, and the golden set passes.

## 3C. Study notebook (NotebookLM-style) - design

Request (Atif, 2026-10-31): "make something like NotebookLM". Reading chosen: a **source-grounded study notebook**. As I understand NotebookLM from general knowledge (not checked against Google's pages), you give it sources, it answers only from them with citations, and it can turn them into study guides, flashcards, quizzes and audio overviews. For Examutor that becomes a notebook per student whose sources are content we own, so every answer can be traced and nothing unlicensed is involved.

**Sources (v1, all Examutor-owned)**: approved question explanations and distractor rationales; skill notes and lessons written and reviewed by us (none exist yet, they are a content task); transcripts of the lecture videos (`docs/product/AI_LECTURE_VIDEOS.md`) once they exist; and the student's own results (their mistakes log built from practice and mocks). The ebook PDFs in the project folder have an unknown owner and licence, so they are not sources until Atif confirms rights.

**What the student can do**
1. **Ask**: questions answered only from the notebook's sources, each claim with a citation that links to the source passage. If the sources do not cover it, the answer says so instead of guessing.
2. **Study guide** for a skill, assembled from the skill's notes and the student's own misses.
3. **Flashcards and quiz** from missed questions. A quiz is a practice set, so correctness is decided by the server, never by the AI (invariant 1).
4. **Mistakes notebook** that fills itself: each wrong answer adds the question, the student's choice, why it was wrong and the matching skill note.
5. **Audio overview** (later): a short spoken summary using the same voice pipeline as the lecture videos, from approved text only.

**How it works**
- Sources are cut into chunks and indexed for retrieval. Use PostgreSQL with pgvector so there is no new service to run (to be checked against the chosen host).
- Retrieval returns chunk ids; the answer must cite chunk ids; a verifier checks every cited id exists, every quoted span appears in that chunk, and that numbers or answer keys it states match the stored ones. If any check fails, or retrieval confidence is low, the student gets the cited source passages and a short "not found in your sources" message instead.
- Everything goes through `ai_gateway` (which cannot import scoring, assessment or billing). Tables, owned by a new `notebook` module: `notebook_notebooks`, `notebook_sources`, `notebook_chunks`, `notebook_messages`.
- Same gates as the tutor: guardian consent for the AI feature, the paid add-on entitlement, off during any mock exam, per-student turn caps and a global budget, fallback to plain text sources when the AI is off or over budget.
- Data sent to the provider: the student's question and the retrieved source chunks (our own content), a random session id, nothing that identifies the student. Embedding our own sources sends no student data at all.

### 3C.1 The Learn hub (Atif's clarification, 2026-10-31)

Atif wants the notebook to be a whole learning hub: **lecture videos, flashcards, quizzes, and interactive AI tuition where students can ask questions, even between videos.** So the notebook is the engine under a `learn` module, and the student sees lessons.

**Lesson structure**: a lesson teaches one skill (for example "Linear equations in one variable") as an ordered list of blocks:
1. **Video segment** (2 to 5 minutes, from the lecture video plan) with transcript and timestamps.
2. **Checkpoint question** between segments: one real practice question, marked by the server; a wrong answer shows the matching explanation and offers to replay the segment.
3. **Ask a question**: a button on every video and checkpoint. It pauses the video and opens the tutor with the exact moment as context (lesson, segment, timestamp, the transcript text around it). The answer is grounded in the lesson's transcript, skill notes and the explanations of its questions, with citations that jump back to the moment in the video. Questions between videos work the same way, from the lesson page.
4. **Flashcards** for the skill: key formulas, rules and traps, plus automatic cards from the student's own misses.
5. **End-of-lesson quiz**: a practice set on the skill. Results feed the skill evidence that drives the study plan.

**Flashcards**: spaced repetition with a simple, deterministic schedule (Leitner boxes: right moves up and waits longer, wrong goes back to box 1), computed on the server so the next due date is reproducible and testable. Card text comes from reviewed content only. AI may suggest extra cards from a student's misses, but they enter the deck only after the same checks as the tutor.

**Access**: videos, flashcards and quizzes are core features (no AI, no extra consent beyond the guardian consent for the account). **Ask** uses the AI tutor, so it needs the paid AI add-on and the guardian's AI consent, is off during mock exams, and is capped per student. Without it, a student still sees the transcript and the lesson's written notes.

**Tables** (new `learn` module): `learn_lessons`, `learn_blocks` (kind, order, video asset, transcript segments with timestamps, linked question version ids), `learn_flashcards`, `learn_card_state` (student, card, box, due date), `learn_progress`, plus the notebook tables from 3C.

**Build order**: (1) learn data model and lesson API with text lessons and checkpoint questions; (2) flashcards with the Leitner scheduler and tests; (3) lesson quiz via practice sets and progress; (4) video blocks once the first pilot lesson is rendered; (5) Ask, after the tutor gateway. Content is the long pole: lessons and cards must be written and reviewed like questions (a "lesson" review status, no unreviewed lesson shown to students).

**Student uploads: not in the first version (Atif, 2026-10-31).** NotebookLM's headline feature is uploading your own documents. For a service used by minors it brings copyright risk (students would upload College Board PDFs), personal data inside uploads, and prompt-injection text hidden in files. The notebook therefore uses only Examutor-owned sources. If wanted later: typed or pasted text notes first, private to the student, size-capped, scanned for emails and phone numbers, never used for training, deleted with the account, and a clear "do not upload copyrighted test content" notice. Full PDF upload only after a lawyer reviews it.

### 3C.2 Explain button on practice questions (Atif, 2026-10-31)

Every practice question gets an **Explain** button wherever it is relevant. It offers two routes, and the student picks:
1. **Watch the concept**: plays the lesson segment for the question's skill, starting at the part that matches (each question version links to a lesson block through its skill, and later to an exact timestamp). Shown only when a reviewed video exists for that skill; otherwise the written lesson note is shown.
2. **Ask the tutor**: opens the interactive session on that question. Before the student answers it is a hint ladder (levels 1 to 3, never the answer); after answering it explains why the key is right and why the student's choice is not, and the student can keep asking follow-up questions about the same question.

Rules: the written explanation that already comes with the question is always shown after answering (no AI, no extra consent). The video route needs no AI consent. The tutor route needs the guardian's AI consent, the paid add-on, and is off in mock exams (already enforced by `POST /practice-sets/{id}/items/{n}/tutor`). The button hides the tutor route and says why when any of those is missing. The API will return, per question, a small `help` object (`lesson_id`, `segment_id`, `tutor_available`, `tutor_unavailable_reason`) so the web app never decides entitlement itself (invariant 1). The `help` object ships with the Learn module; the tutor endpoint it points to is built.

**Build order**: after the tutor gateway (PR 4b), because it reuses the gateway, consent checks and budget caps. The first slice is the mistakes notebook and Ask over approved explanations (all content we already have). Skill notes are the long pole and need writing and review.

## 4. Decisions

### Decided by Atif (2026-10-30)
- **Minimum age 13 and up.** Under-13 is out of scope. Guardian-owned account model (section 4 item below).
- **Domain: Examutor.com.** Used for the app, email sending domain (SPF, DKIM, DMARC set up on a sending subdomain such as `mail.examutor.com`), and published contacts such as `privacy@`, `support@`, `security@`. DNS changes need Atif's explicit approval (CLAUDE.md).
- **Email provider: undecided; Claude recommends below.** Build behind an adapter.
- **Desmos key: coming later.** Build against a stub; the key is a config value.

### Email provider (recommendation)
Needs: password resets, verification and guardian consent links must reach the inbox; low volume at first; a clean API; easy change later.
- **Recommended: Postmark.** Built only for transactional email, separates transactional and bulk streams, and is widely regarded as strong on deliverability. Small monthly cost at our volume.
- **Cheaper alternative: Resend.** Simplest developer experience, generous free tier at the time of writing, newer reputation.
- **Lowest cost at scale: Amazon SES.** Cheapest per message, more setup (sandbox exit, bounce handling) and less friendly.
I could not read current price pages from this environment, so check pricing before signing up. The code uses an `EmailSender` interface with `ConsoleSender` (dev), `PostmarkSender`, and a `FakeSender` for tests, chosen by `EXAMUTOR_EMAIL_PROVIDER`; switching is a config change plus an adapter. Consent and security emails are plain text plus simple HTML, with bounce and complaint webhooks stored so bad addresses stop receiving mail.

### Hosting (recommendation)
Needs: one place for the Next.js web app, FastAPI API, worker, PostgreSQL and Redis; preview environments; simple operations for a solo owner; US region for the first audience; easy to move later.
- **Recommended: Render.** Managed Postgres and Redis, web services, background workers and preview environments in one dashboard; deploys from Docker or buildpacks, so the app stays portable. Lower ops burden than Fly.io or a raw cloud account.
- **Alternatives:** Fly.io (more control, closer to infrastructure work), Railway (quick, usage-priced), or AWS later if scale or compliance needs it.
Comparison articles I found were listings only, so confirm prices and regional options before choosing. Nothing is deployed without Atif's approval; production deploys are listed as a human-approval step in CLAUDE.md. Dockerfiles and a `render.yaml`-style blueprint come in the deployment PR.

### Desmos
`NEXT_PUBLIC_DESMOS_API_KEY` is read from config; no placeholder key is committed. The calculator panel tries Desmos first and switches to Examutor's own built-in calculator (graphing and scientific, fully local) when there is no key, the browser is offline, or the Desmos script is blocked, slow or fails, so the exam never loses its calculator. See `docs/operations/CALCULATOR.md`. The landing page does not claim Desmos until it is live and licensed.

### Accounts and age
Recommended model: a **guardian account** owns consent, billing and data requests, and creates **student profiles** under it. Students 18+ and, optionally, 16-17 may hold their own login; under-16 students can only exist under a guardian. Consent is confirmed by an emailed link (see `docs/legal/guardian-consent.md`). This keeps one consent record per student, one place to export or delete data, and the AI tutor off by default. It lowers privacy risk but is not a legal safe harbour: a lawyer must review `docs/legal/` before public launch. A private test with people Atif knows can run before that.

### Still open
Lawyer review of `docs/legal/`; hosting and email sign-ups (Atif creates the accounts, Claude does not hold credentials); Desmos key and terms.

## 5. Build status (2026-10-31, branch `claude/project-thread-ncyb0v`, PR #24)

Built: accounts and guardian consent; practice sets; AI tutor gateway and endpoint (stub provider, paid add-on and consent gates, off during mocks); mock exam engine; flashcards from misses (`leitner-v1`); text lessons (below); web app (sign-up and sign-in, consent, dashboard, practice with hint and explain, mock exam focus mode with offline saving, results, flashcards).

Not built yet: video lesson blocks, Ask-in-lesson, notebook retrieval (3C), score estimate (needs approved item parameters), admin and review tools, learning-loop jobs (3A), billing, real AI provider adapter, hosting and deployment.

### Lessons (text, built 2026-10-31)

Lessons are reviewed JSON files in `content/sat/lessons/` (`app/modules/learn/lessons.py` validates them; a test checks every file points at a real skill and has a checkpoint). Block kinds: `text`, `worked_example` (steps revealed one at a time), `key_points`, `checkpoint`. A checkpoint is not stored in the lesson: the web app starts a one-question practice set on the lesson's skill, so the server draws and marks it like any practice answer and it feeds mastery and flashcards. A lesson is served only when its status is `approved`; with `EXAMUTOR_SERVE_UNREVIEWED_ITEMS` (private test) drafts are served and labelled. Progress (`learn_lesson_progress`) only moves forward, so a retry or an old tab never undoes it; the owner check is the same as every student route. The two lessons so far (MATH-ALG-01, RW-SEC-01) are AI-assisted original drafts awaiting human review.

### Flashcard swipe (2026-10-31)

On the flashcard screen, once the answer is shown, the card can be dragged right for "I knew it" or left for "Not yet" (90 px threshold), or rated with the right and left arrow keys. The two buttons stay, so swiping is a shortcut and never the only way. Rating still goes through `POST /flashcards/{id}/review`, so scheduling (`leitner-v1`) is unchanged and server-side.

### Ask-in-lesson (2026-10-31)

`POST /api/v1/students/{student}/lessons/{lesson}/ask` (`block`, `message`; needs an `Idempotency-Key`) answers a question from inside a lesson. It goes through the same gateway and the same gates as the practice tutor: guardian consent, the separate `ai_tutor` consent, the paid add-on, no use during a mock exam, the shared daily cap and rate limit. The gates live in one function (`app/api/tutor_access.py`) so the two tutors cannot disagree, and the lesson detail response says whether Ask is available and why not (the web app only shows it).

The model sees only the lesson notes up to the section the student is on (never a checkpoint question, never the answer key of anything), fenced student text, and its own prompt `lesson-ask-v1`, stored on every interaction with mode `lesson` and the lesson id (`context_ref`, migration 0009). If it states a value that does not appear in the notes, or the provider fails or the cap is reached, the student sees stored text instead and the interaction records why. The provider is still the offline stub, so replies quote the current section until a real provider is chosen.

### Browser and accessibility checks in CI (2026-11-02)

The `e2e` job in `.github/workflows/ci.yml` starts the API on a throwaway Postgres seeded by `backend/scripts/seed_e2e.py` (one guardian, one consented student with AI tutor consent, 80 reviewed-draft questions) and runs Playwright (`web/e2e`) in a phone-sized Chromium: sign in once, student page, skill map, practise a question, finish a lesson and ask the tutor, flashcards. Every page it visits gets an axe scan (WCAG 2 A and AA tags) that fails on serious or critical findings. It cannot prove a page is accessible; it catches the common failures. To run it locally: seed, start the API with `EXAMUTOR_SERVE_UNREVIEWED_ITEMS=true EXAMUTOR_AI_TUTOR_ACCESS=all`, then `cd web && npm run build && npm run e2e` (set `EXAMUTOR_CHROMIUM_PATH` to use an installed Chromium). The private-test settings are for that database only. The first run found and fixed three real problems: unnamed streak dots, answer choices that broke list semantics, and a frame where Continue was enabled before a lesson exercise was done.

### Reading tools on practice and mock screens (2026-11-02)

Practice and mock questions now have a small toolbar: highlight selected text (tap a highlight to remove it, or clear them all), a line reader that dims everything except one line and follows the finger, pointer or up and down arrow keys, and a formula list on math questions (written for Examutor in our own layout; standard formulas only). They are study aids that live in the browser only (`localStorage`, per exam or practice set and question) and are never sent to the server, so they cannot affect answers, timing, routing or scores. The mock rules are unchanged. The public question view now also carries `section` (read from the question row), which the formula list uses. `web/e2e` covers highlight, reload persistence, removal, the line reader toggle and the formula list.
