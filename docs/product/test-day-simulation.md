# Test-day simulation: what the real Digital SAT is like, and how Examutor mirrors it

Status: draft for review. Researched 2026-10-30 against spec version `cb-2026-10-30`.
Everything below is paraphrased from public College Board pages (listed in Sources). No College Board text, screenshots, icons or brand names appear in the Examutor product. Items marked **OPEN** are not confirmed by an official source.

## 1. What the real test day is like

### 1.1 Before the test
- Students install College Board's testing app (Bluebook) on their own or a borrowed device, sign in, accept the testing rules and complete a short exam setup about five days before. Setup produces an admission ticket. [S1, S2]
- Arrival is by 7:45 a.m. (7:15 if borrowing a device). Students bring a charged device (about 3 hours of battery), a power cord or charger, an acceptable physical photo ID, a pen or pencil, and optionally an approved handheld calculator. Scratch paper is provided by the proctor. [S2]
- Phones are handed in; smartwatches, fitness trackers and Bluetooth devices are not allowed. [S2, S3]

### 1.2 Check-in and start
- Seats are assigned at random. Students show ticket and ID, check in to the app, confirm any accommodations, read reminders and type a security pledge. The device then sits on a start-code screen. [S3]
- The proctor reads a script and ends it with a 6-digit start code. Each student types it and their own test begins. Because of this, every student is timed individually by the app; the proctor does not keep time or announce time remaining. [S3, S4]
- Students write their name on their scratch paper when the app tells them to. [S3]

### 1.3 Structure and timing
| Part | Questions | Time |
| --- | --- | --- |
| Reading and Writing, Module 1 | 27 | 32 min |
| Reading and Writing, Module 2 | 27 | 32 min |
| Break | | 10 min |
| Math, Module 1 | 22 | 35 min |
| Math, Module 2 | 22 | 35 min |
| **Total** | **98** | **134 min + break** |

[S5, S6]
- Each module holds 2 unscored pretest questions that look like any other question; the rest are scored (25 R&W, 20 Math). [S7]
- Module 1 of each section has a broad mix of difficulty. Module 2 is a harder or easier version, chosen from Module 1 performance. Routing thresholds are not public. [S5, S7]
- R&W questions each have their own short passage (sometimes with a table or graph) and four answer choices, one best. Math is mostly four-option multiple choice plus some student-produced responses (SPR). A calculator is allowed on every Math question. [S6]
- Scores: 400-1600 total, 200-800 per section, computed with IRT, so two students with the same number right can get different scores. No penalty for wrong answers is stated and official guidance encourages guessing. [S7]

### 1.4 Inside a module
- **Timer**: one countdown per module, which the student can hide; it reappears with an alert when 5 minutes remain. [S4, S8]
- **Navigation**: Back/Next plus a question menu showing every question in the module, which are answered, unanswered and marked for review. The student can jump to any question in the current module. [S8]
- **Mark for review**: a bookmark-style flag per question. [S8]
- **Option eliminator**: cross out answer choices; undoable. [S8]
- **Highlights and notes**: highlight text in a question or passage and attach a note. [S8]
- **Line reader**: a reading mask to focus on a line. [S8, S9]
- **Calculator**: built-in Desmos graphing calculator, draggable, Math only. A handheld approved calculator is also allowed. [S3, S8]
- **Reference sheet**: common formulas, Math only. [S8]
- **Directions**: openable from every question screen. [S6]
- **Zoom and keyboard shortcuts**: browser-style zoom, shortcut list in a More menu, a shortcut to toggle the line reader. [S9]
- **Review**: if time remains the student can review and change answers within the current module. A review page sits at the end of each module. [S3, S6]
- **Timeout**: at zero the app moves on automatically. A module cannot be reopened once left. [S6]
- **SPR entry rules**: at most 5 characters for a positive answer, 6 for a negative (the minus sign counts). If several answers are correct, enter one. Fractions too long to fit go in as decimals; long decimals are rounded or truncated to fit; mixed numbers go in as improper fractions or decimals; no %, $ or commas. [S6] The app previews how the entry is read (assessment framework, see `official-specification.md`).

### 1.5 The break
- The 10-minute break starts automatically when Reading and Writing ends. It cannot be started early or ended early. When it ends, the student presses a button to begin Math; no proctor action is needed. [S3, S4]
- Students may leave the room with their ID and a snack; the device stays in the room, open. [S3]
- An unscheduled break is allowed but the module clock keeps running. [S4, S6]

### 1.6 Disconnects and device problems
- A momentary connection drop does not stop the test; answers are saved on the device. [S10, S11]
- An internet connection is needed to start and to submit. If time runs out while online, answers submit automatically and the student sees a completion screen. If the device is offline, closed or asleep, answers stay on the device and the student submits later from the same device. [S3, S11]
- If the app crashes or the student exits, the timer pauses **for a limited time** (duration not published, **OPEN**). The student reopens the app, chooses Resume Testing, and the proctor approves continuation; they return to the question they last viewed. A device swap is a last resort and never after time has run out. [S3, S11]
- Students stay until standard time ends and leave only once answers show as submitted. [S3]

### 1.7 Accommodations (affect timing)
- Extended time: +50% or +100% (total 3 h 21 min or 4 h 28 min plus breaks). Extended time for reading applies to the whole test; extended time for math applies to Math only. [S12]
- Since spring 2025, an extended-time student may move on once standard time has passed, after a confirmation that they cannot return. [S3, S13]
- Extra breaks (two extra 5-minute breaks), extended breaks (a 20-minute break) and breaks as needed (the only option with a Pause button). Break time does not count as testing time. [S6, S12]
- Built-in text-to-speech; screen reader support. [S12, S9]

## 2. Examutor design

### 2.1 Principles
1. **Faithful where it changes performance**: timing, module order, no-return rule, adaptive Module 2, the toolset, SPR rules and the break. These are what a mock is for.
2. **Server is the clock and the judge** (CLAUDE.md invariants 1 and 5). The browser only renders `deadline_at` sent by the server and submits responses; correctness, routing and scoring never run in the client, and answer keys never reach it before the module closes.
3. **Original look, no imitation**: our own UI, wording and icons. Never say "Bluebook", never show College Board marks, and label every mock "Examutor simulation; not an official SAT score" (invariant 9).
4. **Same behaviour in practice and mock, different rules**: one exam engine with a mode flag (section 2.8).

### 2.2 Exam flow (state machine, owned by `assessment`)

```
created -> preflight -> rw_m1 -> rw_m2 -> break -> math_m1 -> math_m2 -> submitted -> scored
                 \-> abandoned (from any active state, by timeout or user)
```

- `preflight` (optional, skippable): device check (screen size, connection), a short "test-day rehearsal" that mirrors check-in in Examutor's own words: what to bring, phone away, scratch paper and pencil ready, an honour pledge the student types, then a **start button**. No fake admission tickets or ID checks.
- Entering a module: server writes `module_attempt.started_at` and `deadline_at = started_at + allowed_seconds` (allowed seconds come from the form plus the student's timing profile, 2.7).
- Leaving a module (student confirms on the review page, or deadline passes): server closes the attempt, scores Module 1 with the versioned routing policy, picks the Module 2 variant, and records `routing_policy_version` and the inputs used (invariant 3).
- `break`: server sets a 10-minute `break_deadline_at`. Mock mode: **cannot be ended early**, matching the real test. Practice mode: an "End break early" button (decided 2026-10-30), with the real-test notice in 2.6.
- When the break ends the student presses "Begin Math"; Math Module 1's clock starts on that press, not at break end, mirroring the real flow. **OPEN**: real behaviour if the student does not press for a long time is not published; Examutor auto-starts Math after a 5-minute grace.

### 2.3 Timing rules
- All deadlines are server timestamps. The client receives `server_now` and `deadline_at` on every response and corrects drift; the displayed countdown is cosmetic.
- Any response received after `deadline_at` plus a small network grace (proposed 2 s, versioned) is rejected with a clear status and is not stored as an answer.
- Hide/show timer; forced reappearance plus a non-blocking alert at 5:00 remaining.
- On deadline the server closes the module even if the client is gone; next client request receives the new state.
- Unscheduled pause: not offered in mock mode (time keeps running, like the real test). Pause is available only in practice mode and for students with a breaks-as-needed timing profile.

### 2.4 Question screen and tools
Layout: R&W shows passage on the left and question with choices on the right; Math shows a single column with an optional calculator panel. Top bar: section and module name, timer (with hide), directions, tools. Bottom bar: Back, a question-number button that opens the question menu, Next.

| Tool | Examutor behaviour | Where state lives |
| --- | --- | --- |
| Question menu | Grid of numbers showing answered / unanswered / marked; jump to any question in the current module only | derived from responses |
| Mark for review | Toggle per question | server, with response |
| Option eliminator | Cross out / undo per choice; a crossed-out choice can still be selected | server (so it survives reconnects) |
| Highlights and notes | Highlight a span, attach a note; cleared when the module closes, like scratch work | server, per attempt |
| Line reader | Movable reading mask, keyboard toggle | client only |
| Calculator | Graphing calculator panel, draggable, Math only. Desmos API licensing is **OPEN** (needs Atif's decision and a commercial licence check); fallback is an open-source graphing calculator with a similar feature set | client only |
| Reference sheet | Our own formula sheet, written from standard maths, Math only. Content parity with the official sheet is **OPEN** (to verify from the framework without copying layout) | static content |
| Directions | Examutor-written directions per section | static content |
| Zoom and shortcuts | Respect browser zoom; shortcut list in a More menu | client only |
| Scratch paper | Real paper is encouraged in preflight; no on-screen scratch pad in mock mode | none |

### 2.5 Student-produced responses
- Input enforces the length rule (5 characters positive, 6 with a leading minus) and allowed characters (digits, one `.`, one `/`, leading `-`).
- A live preview renders the entry as the server will read it (for example `3/4` as a fraction).
- Equivalence (for example `0.75`, `3/4`, `.75`) and acceptable rounding are decided by the **server**, from the item's `accepted_answers` in `question.schema.json`, never by the client or an LLM.

### 2.6 Review page and submission
- After the last question: a review page listing every question with answered / unanswered / marked status; tapping one returns to it.
- "Finish module" asks for confirmation that the module cannot be reopened. Finishing early is allowed in mock mode (decided 2026-10-30); the confirmation shows the time remaining.
- **Real-test notice** (decided 2026-10-30): whenever a student finishes a module early or ends a break early, show a short notice in Examutor's own words: on the real SAT, a standard-time student cannot end a module before the timer runs out and nobody can end the scheduled break early. The notice links to this behaviour in the help page. Students with an extended-time profile see the variant that matches 1.7 (they may move on once standard time has passed).
- After Math Module 2 the server marks the attempt `submitted`; scoring runs as a deterministic job; the student sees a completion screen, then the report.

### 2.7 Timing profiles (accommodations)
Stored per student as a versioned `timing_profile`, applied to every module deadline:
- `standard`; `time_and_half` (×1.5); `double_time` (×2.0); scope `all` or `math_only`.
- Break options: `extra_breaks` (two extra 5-minute breaks), `extended_break` (20 minutes), `breaks_as_needed` (pause button).
- Extended-time students may finish a module early once standard time has passed, with a no-return confirmation.
- A profile is a self-declared practice setting, not an approved accommodation; we say so in the UI.

### 2.8 Modes
| Behaviour | Mock (test-day) | Practice |
| --- | --- | --- |
| Full 4 modules + break | yes | optional, can run a single module |
| Adaptive Module 2 | yes | yes when full section |
| Timer | enforced | enforced, untimed, or custom |
| Pause | no (unless profile allows) | yes |
| End break early | no | yes |
| Explanations | only after the whole exam | after each question or set (setting) |
| AI tutor | disabled during the exam | allowed |
| Pretest-style items | yes, 2 per module, unscored | no |

### 2.9 Pretest items
Each mock module has 27 (R&W) or 22 (Math) questions, of which 2 are unscored, matching the real count and pacing. Examutor uses these slots to calibrate new items (this is exactly what they are for), so they are drawn from reviewed-but-uncalibrated items. They are never revealed as unscored during the exam. Their position within a module is not published (**OPEN**); we place them at random, excluding the first 3 questions.

### 2.10 Disconnects and recovery
- Every answer, flag, elimination and highlight is saved to the server on change (idempotent `PUT` keyed by attempt + question, invariant 6) and queued locally if offline.
- **Clock policy (decision)**: the server clock **keeps running** while the student is disconnected or has closed the tab. This differs from the real test's limited pause on app exit, but the length of that pause is not public and a pausable clock in a browser is easy to abuse. Mitigation: a one-time, per-exam "resume grace" (proposed 3 minutes, versioned) that support can grant if an outage is ours (decided 2026-10-30).
- **Start again** (decided 2026-10-30): after a disconnect, the resume screen offers two choices: continue where you left off, or start the mock again. Starting again closes the old attempt as `interrupted` (kept for support and analytics, excluded from progress reports and from "mocks completed" counts) and opens a new attempt. The new attempt uses a different mock form when one exists that the student has not seen, because a restarted form would show questions they already read; if none is left, the student is warned that results will be inflated. Restart is idempotent per attempt (invariant 6) and limited to the attempt's owner (invariant 7).
- On reconnect: the client replays queued changes in order; changes stamped after `deadline_at` are discarded and the student is told which ones.
- Resume returns the student to the last viewed question of the current module.
- If the deadline passes while away, the server closes the module and routes using what it received; the student resumes at the break or next module.
- Opening the same attempt in a second tab or device: the newest session takes over, the old one becomes read-only. Ownership checked on every request (invariant 7).

### 2.11 Results
- After submission: raw correct per section and per module, Module 2 route taken (harder/easier, labelled as Examutor's policy), per-skill and per-domain breakdown, time used per question, marked-but-unanswered list.
- **No 400-1600 number** until the scoring policy is validated (`docs/assessment/SCORING_POLICY.md`). When one exists it must be labelled as an Examutor estimate.
- Review screen per question with the student's answer, the key and the explanation.

### 2.12 Data to record (for later scoring and learning analytics)
Per module attempt: `started_at`, `deadline_at`, `closed_at`, `close_reason` (finished, timeout, abandoned), `timing_profile_version`, `routing_policy_version`, `module_variant`.
Per question: final answer, correctness (computed server-side after close), first-seen and last-change times, total dwell time, visits, flag, eliminated options, `is_pretest`.

## 3. Decisions and open items
Decided by Atif, 2026-10-30:
- Ending the break early: practice mode only.
- Disconnect: the clock keeps running; support can grant a resume grace; the student may also start the mock again (2.10).
- Finishing a module early: allowed in mock mode, with the real-test notice (2.6).

Still open:
1. **Calculator**: Desmos (the calculator the real test embeds) versus a free open-source one. Desmos offers an embeddable API with keys from desmos.com/my-api and a partner programme, but the public pages do not state commercial terms or fees (checked 2026-10-30), so the cost is unknown until we ask.
   - Desmos pros: students practise on the same calculator they get on test day, which matters because many SAT maths questions are fastest to solve by graphing; polished and accessible; little build work.
   - Desmos cons: possible fee and a contract; an external dependency whose terms can change; the script loads from their servers.
   - Open-source pros: no licence cost or contract; full control.
   - Open-source cons: none match Desmos closely, so students learn a different tool; more build and test work.
   - Recommendation: request Desmos terms now and build the calculator panel behind an interface. If terms are unaffordable, ship an open-source graphing calculator and tell students to practise on the free desmos.com site too.
5. Unconfirmed facts: how long the real app pauses on exit, where pretest items sit, what happens if a student does not press "continue" after the break, official reference-sheet contents, SPR share per module.

## 4. Acceptance tests to write with the engine
- Module closes at `deadline_at` with no client connected; late writes rejected.
- Module 2 variant is chosen by the versioned routing policy and the version is stored.
- Answer keys are absent from every client payload before module close.
- Break cannot be ended early in mock mode but can in practice mode; Math starts on button press or after grace.
- Starting again after a disconnect marks the old attempt `interrupted`, excludes it from reports, and prefers an unseen form.
- Early finish and early break end show the real-test notice.
- SPR input rejects a 6-character positive entry and accepts a 6-character negative one; equivalence decided server-side.
- Reconnect replays queued changes and discards those after the deadline.
- Timing profile ×1.5 yields 48-minute R&W and 52.5-minute Math modules.
- Pretest items excluded from the raw score.

## Sources
- [S1] College Board, Bluebook: SAT Weekend, https://bluebook.collegeboard.org/students/sat-weekend
- [S2] College Board, SAT Registration and Test Day Guide, https://satsuite.collegeboard.org/media/pdf/digital-sat-registration-test-day-guide.pdf
- [S3] College Board, Fall 2026 SAT Weekend Proctor Manual, https://satsuite.collegeboard.org/media/pdf/sat-proctor-manual.pdf
- [S4] Bluebook help: How do breaks and timing work, https://bluebook.collegeboard.org/help-center/how-do-breaks-and-timing-work-bluebook
- [S5] SAT structure, https://satsuite.collegeboard.org/sat/whats-on-the-test/structure
- [S6] Fall 2026 SAT Bluebook Test Directions, https://satsuite.collegeboard.org/media/pdf/english-sat-test-directions-bb.pdf
- [S7] How are scores calculated, https://satsuite.collegeboard.org/scores/what-scores-mean/how-scores-calculated
- [S8] Bluebook testing tools, https://bluebook.collegeboard.org/students/tools
- [S9] Accessing Bluebook features, https://bluebook.collegeboard.org/students/accommodations-assistive-technology/accessing-bluebook-features-content
- [S10] Bluebook help: lost internet connection, https://bluebook.collegeboard.org/help-center/what-happens-if-students-lose-their-internet-connection
- [S11] SAT Suite Technical Troubleshooting Guide, https://satsuite.collegeboard.org/media/pdf/sats-technical-troubleshooting-guide.pdf
- [S12] Taking the SAT with accommodations, https://accommodations.collegeboard.org/how-accommodations-work/for-each-test/sat
- [S13] Extended time updates for spring 2025, https://allaccess.collegeboard.org/text-speech-and-extended-time-updates-bluebook-spring-2025-testing
- Bluebook practice tests (practice-mode behaviour: pause and resume, score details), https://satsuite.collegeboard.org/practice/bluebook

All sources accessed 2026-10-30.
