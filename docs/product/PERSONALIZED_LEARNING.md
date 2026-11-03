# Personalized learning and the adaptive tutor (plan, 2026-10-31)

Status: proposal for Atif's review. Nothing here is built yet. It extends `docs/architecture/BUILD_PLAN.md` (3A learning loop, 3B tutor, 3C Learn hub) and `docs/architecture/PRACTICE.md`.

Request (Atif, 2026-10-31): "make it more interactive and personalized ... a system that is versatile and helps learning, with explanations and a customized tutor experience, unlike every other offering out there."

## 1. The idea in one paragraph

Most SAT prep tells a student **what** they got wrong (a skill, a percentage). Examutor will know **how** they get things wrong. Every wrong option in our bank is already tagged with the trap it sets (R&W) or has a written reason (Math), so each miss tells us which trap the student fell for: "picks answers that overstate the text", "drops the negative sign", "answers the wrong quantity". From that we build an **error fingerprint** per student, and everything else (what to practise next, which flashcards and video clips to show, how the tutor talks, what the study plan says) is driven by it. The tutor then works the way a good human tutor does: it asks before it tells, lets the student choose how things are explained, makes the student explain the idea back, and comes back to old mistakes at the right time with a fresh twin question.

The important design choice: **almost all of the personalization is deterministic code over data we already store**, not AI. That keeps it cheap, testable, available to students without the AI add-on, and inside invariant 1. The AI layer adds conversation on top; it never decides what is correct, what is scored, or what the student must do.

## 2. What already exists on main (and what each idea builds on)

| Already built or in the bank | Use in this plan |
| --- | --- |
| `distractor_traps` on 593 of 605 R&W items: 21 trap codes (`opp`, `ovr`, `unsup`, `rel`, `punct`, ...) defined in `scripts/bank/rw_build.py` | Core of the R&W error fingerprint |
| `distractor_rationales` on every Math item (142 distinct rationale patterns, e.g. "Right size, wrong sign", "Squared the answer instead of stopping") | Source for a Math trap taxonomy (none exists yet, section 4.1) |
| `hints` (3-level ladder) and `solution_steps` on 1,895 Math items | Hint ladder, worked-example fading, teach-back rubric |
| `evidence_span` on 61 R&W items | "Show me where" highlighting, teach-back for evidence questions |
| `clone_group` on 1,895 Math items | "Twin" retries: same trap, new numbers |
| `prerequisites` on skills (and the item schema field) | Step-back paths when a student is stuck |
| `common_distractor_patterns` per skill in `skills.json` | Per-skill tutor guide and trap names shown to students |
| Mastery rings (`mastery-v1`), focus skill, one-tap practice | Mastery input to the next-question engine |
| Streaks, Daily 10 (`streak-v1`) | Becomes the personalized daily mix |
| Flashcards from misses (`leitner-v1`) | Merged into one spaced review queue |
| Practice answers with `time_ms`; mock `Response` with dwell, visits, eliminated options, flags | Pacing profile, confidence signals |
| AI tutor gateway (stub provider), `tutor-v1` prompt with hint/explain modes, consent + add-on gates, off during mocks | Tutor modes, explain-it-my-way, teach-back |
| Learn hub and lecture video plan (102 videos, pilot approved) | Clips chosen per weakness |
| Empty modules `learner_intelligence`, `adaptive`, `study_planner` | Homes for the learner model, path engine and planner |

Gaps found while reading the code: practice answers do not record which hint level was used, whether steps were revealed, or how confident the student was; Math items have no trap codes; 12 R&W items have no trap tags; about 1,000 Math rationales are generic arithmetic slips ("Off by one"), which carry little diagnostic signal.

## 3. What the research says (and what it changes)

Short, and only what changes the design. Sources were found on 2026-10-31; the findings below are the well-known results of these papers, not a fresh reading of each.

- **Practice testing and spacing work best.** The Dunlosky et al. (2013) review of ten study techniques rated practice testing and distributed (spaced) practice as the only two "high utility" techniques; interleaving and self-explanation were moderate; re-reading and highlighting low ([APS summary](https://www.psychologicalscience.org/news/releases/which-study-strategies-make-the-grade.html)). So: questions over reading, spaced re-tests over one-off sets, mixed sets over blocked ones.
- **Confident errors are the best ones to correct.** The hypercorrection effect: errors made with high confidence are more likely to be fixed after feedback than low-confidence ones ([Butterfield and Metcalfe line of work, review](https://pmc.ncbi.nlm.nih.gov/articles/PMC3079415)). So: ask for confidence, and give confident misses special feedback and priority review.
- **An unrestricted AI tutor can hurt learning.** In a high-school math field study, students with plain GPT-4 access did better on practice but worse on a later exam without it; a version with tutoring guardrails (hints, no direct answers) largely removed the harm ([Bastani et al., PNAS 2025](https://ideas.repec.org/a/nas/journl/v122y2025pe2422633122.html)). So: Socratic by default, answers only after an attempt, and we measure learning on work done **without** the tutor.
- **What competitors offer** (from `COMPETITOR_COMPARISON.md` and listing pages): reasons for every wrong choice (UWorld, Test Innovators), hints (Khan, Kaplan, UWorld), a Socratic "AI study buddy" (Test Innovators), a general Socratic tutor (Khanmigo, many third-party listings, not checked against Khan's own pages). None we read describes a per-student trap profile, teach-back checking, confidence calibration, or video clips picked per mistake type. Those are our gap to own.

## 4. The pieces

Effort: **S** about one small PR, **M** two or three PRs, **L** a phase of work. AI column: whether it needs the paid AI add-on and the guardian's AI consent.

### 4.1 Diagnose: know how the student goes wrong

**A. Error fingerprint (trap profile)**
- *Student value*: "You lose most R&W points to answers that **go further than the text** (ovr, 7 of your last 12 misses). In Math you mostly **stop one step early**." Specific, fixable, and nobody else says it.
- *How*: each wrong answer adds its option's trap code to the student's profile; a deterministic, versioned rule (`trap-profile-v1`) weights recent misses, needs a minimum count (for example 5 misses with that trap and 3 opportunities) before naming it, and compares against how often the student *avoided* that trap when it was offered, so a trap that appears on many items is not over-blamed.
- *Data*: chosen option, `distractor_traps` of the item version, time. Already stored for R&W; Math needs codes.
- *Math trap taxonomy (new content task)*: about 12 codes derived from the existing rationales, e.g. `m-sign` (sign error), `m-stop` (stopped one step early or answered an intermediate value), `m-extra` (one step too many, e.g. squared again), `m-factor` (off by a factor, e.g. forgot to divide by 2), `m-rule` (misapplied an exponent or algebra rule), `m-formula` (wrong or misremembered formula), `m-setup` (translated words into the wrong equation), `m-asked` (answered a different quantity than asked), `m-percent` (percent change mistakes), `m-unit` (units or conversion), `m-read` (misread a graph or table), `m-slip` (arithmetic slip). A script proposes a code from each rationale; a person reviews the mapping per rationale pattern (142 patterns, not about 5,700 wrong options), so the review is small. `m-slip` is reported to students as "careless slips" and drives pacing advice, not concept work.
- *Effort*: M (taxonomy + mapping review + profile rule + screen). *AI*: no.
- *Risks*: wrong tags give wrong advice (mitigate: minimum counts, show the evidence questions, "this doesn't sound like me" button that feeds review); generic Math rationales need rewriting to be useful; trap names must be our own words, not any provider's taxonomy.

**B. Starting check (diagnostic)**
- *Student value*: a 20-minute first session that gives a skill map and a first fingerprint instead of an empty dashboard.
- *How*: 2 questions per domain at middle difficulty, then one easier or harder per domain based on the answer (deterministic, `diagnostic-v1`). Raw results and skill levels only, no SAT-scale number (MVP rule).
- *Data*: practice answers. *Effort*: S to M. *AI*: no.
- *Risks*: too short to be reliable (say so on screen, and let the profile keep updating); needs reviewed items in each domain at bands 3 to 5.

**C. Confidence calibration**
- *Student value*: before submitting, one tap: **Sure / Think so / Guessing**. Weekly view: "When you're sure, you're right 92% of the time in Math, but only 61% in R&W inference." Teaches students when to slow down, and confident misses get a "this is worth a second look" card (hypercorrection).
- *Data*: one small field per practice answer. *Effort*: S. *AI*: no.
- *Risks*: one more tap can feel slow (make it optional, default on for Daily 10, off in timed sets); never used in scoring or mastery in v1 (a mastery change would be a versioned method change for Atif to approve).

**D. Pacing profile**
- *Student value*: "You're accurate but slow on Geometry; you rush Standard English Conventions and miss easy ones." Separates **rushing** (fast and wrong) from **stuck** (slow and wrong) from **slow but sure**.
- *Data*: `time_ms` per practice answer, `dwell_ms` and visits in mocks, the item's `estimated_time_seconds`. *Effort*: S. *AI*: no.
- *Risks*: time on a phone includes distractions; use medians and cap outliers (already capped at `MAX_TIME_MS`).

### 4.2 Adapt: what the student does next

**E. Next-question engine (adaptive path)**
- *Student value*: practice that feels made for them: after a miss, a **twin** of the same question (same `clone_group`, new numbers) a few minutes later; after a streak of hits, a harder item; when stuck, a step back to a prerequisite skill; items that set the student's own top trap appear more often until it fades.
- *How*: a deterministic, versioned selector (`path-v1`) in the `adaptive` module, choosing from approved items only, with stated weights for mastery, top traps, due reviews, and variety (unseen first, no two clones in a set, already a rule). Every choice stores its reason code ("twin of a miss", "your top trap", "due review") so the UI can say why.
- *Data*: mastery, trap profile, review queue, clone groups, prerequisites. *Effort*: M. *AI*: no.
- *Risks*: a narrow bank makes twins repetitive (Math has 337 distinct stems, R&W has no clone groups yet; R&W twins need hand-written parallel items); over-targeting one trap can be demoralising (cap it at about a third of a set).

**F. One spaced review queue**
- *Student value*: one "Review" stack each day mixing flashcards, missed questions (shown again as a twin, not the same item where possible) and confident misses, at growing gaps (1, 3, 7, 14, 30 days).
- *How*: extend `leitner-v1` into `review-v1`: a miss enters box 1; answering its twin right moves it up. Deterministic, reproducible due dates.
- *Data*: existing card state plus missed item versions. *Effort*: M. *AI*: no.
- *Risks*: the queue can pile up after a break (daily cap and "catch-up" mode).

**G. Personal Daily 10**
- *Student value*: the existing Daily 10, now built by `path-v1`: about 4 weak-skill items, 3 reviews, 2 interleaved from other domains, 1 stretch item. Interleaving is the research-backed part.
- *Effort*: S once E and F exist. *AI*: no.

**H. Study plan to the test date**
- *Student value*: "Your test is in 41 days. You have about 30 minutes on weekdays. This week: inference, linear functions, and one timed R&W module on Saturday." Re-plans automatically after each session.
- *How*: `study_planner` module, deterministic `plan-v1`: inputs are the optional test date and minutes per week the student chooses, the skill map, the fingerprint and the official domain weights. The tutor only phrases the reasons (already the rule in 3B). Without a test date, a rolling 2-week plan.
- *Data*: optional test date and weekly minutes (new, see decisions); nothing else. **No official scores, no school, no extra personal details.** *Effort*: M. *AI*: wording only, falls back to template text.
- *Risks*: plans that are too ambitious get ignored (start small, adapt to minutes actually spent); a target score could read as a promise (show targets as practice goals such as "solid in 20 of 30 skills", never as an SAT score).

### 4.3 The tutor experience

**I. Tutor modes and "explain it my way"**
- *Student value*: the student picks how they want help, and can switch per question:
  - **Coach** (default): Socratic. Asks one question at a time and lets the student find the step. After two hint levels, a "just show me" button appears.
  - **Direct**: shows the worked steps from `solution_steps` with a short explanation per step.
  - **Quick**: one or two lines, for review sessions.
  - **Explain it my way** styles: plain words, step list, an everyday example, a picture or diagram description, "explain like I'm new to this", or simpler English for English learners.
  - Coach/Direct and the style are remembered as a preference (no personal data, just a setting).
- *How*: one versioned prompt per mode (`tutor-v2-coach`, `tutor-v2-direct`, ...), all grounded only in the item, stored explanation, rationales, steps and the per-skill tutor guide, with the existing key verifier and fallback to the stored explanation. Before an answer is submitted, every mode is hint-only (Bastani lesson).
- *Data*: mode and style setting; the item; the student's message. *Effort*: M. *AI*: yes; without the add-on, Direct and Quick are still available because they are just our stored steps and explanation.
- *Risks*: style variety raises the chance of a wrong statement (golden set per mode); "explain like I'm new" can become condescending (review tone in the golden set).

**J. Trap-aware explanations**
- *Student value*: after a miss, the explanation starts from **their** mistake: "You chose C. C is a classic *goes-too-far* answer: the text says 'some', C says 'most'. You've hit this trap 4 times this week; here's the 3-second check." Then a twin question.
- *How*: no AI needed for the core: stored rationale + trap name + a short "check" sentence per trap code (written once, about 33 codes, reviewed) + the student's count from the fingerprint. The AI tutor can expand it in the chosen style.
- *Effort*: S. *AI*: optional.

**K. Teach-back ("explain it to me")**
- *Student value*: after a correct answer (or after reviewing a miss), the tutor asks "Tell me in one or two sentences why B works." The tutor checks the explanation against the stored solution steps and evidence span and says what was solid and what was missing. Explaining is one of the best ways to learn and nobody in SAT prep does it.
- *How*: a rubric per item built from `solution_steps` (the key steps) and `evidence_span` (R&W). The model returns which rubric points the student covered, as JSON; a verifier checks it cites only real rubric points. The feedback is formative: **it never changes correctness, mastery or any score** (invariant 1). Opt-in, about one teach-back per session so it does not get tiring.
- *Data*: the student's typed explanation (stored as a tutor message under the existing 90-day retention). *Effort*: M. *AI*: yes.
- *Risks*: the model may praise a wrong explanation or reject a right one in different words (golden set with real student-style answers, a "the tutor got this wrong" flag, lenient wording such as "I couldn't find X in your answer" rather than "wrong"); typed text might contain personal data (existing masking before sending).

**L. Spot the trap (new practice mode)**
- *Student value*: a game-like drill: the question shows with the answer already marked, and the student must say **why each wrong option is wrong** by picking the trap ("goes too far", "true but not asked", "wrong sign"). Fast, trains the exact skill the fingerprint flags, and works great on a phone.
- *How*: entirely from `distractor_traps` and the Math codes; marked by the server. *Effort*: S to M. *AI*: no.
- *Risks*: trap tags must be right (only reviewed items); some options fit two traps (accept a reviewed second code).

**M. Worked-example fading**
- *Student value*: for a new skill, the first item shows all steps; the next hides the last step for the student to fill; then two steps; then none. A proven way to move from watching to doing.
- *How*: from `solution_steps`; each blank is a short typed or multiple-choice step marked by the server (step answers need to be written for the first items per skill). *Effort*: M (content-heavy). *AI*: no.

**N. Mistake journal**
- *Student value*: a private notebook that fills itself: every miss with the student's choice, the trap, the right reasoning, and an optional "next time I'll ..." note the student writes. Weekly, the journal shows "your 3 most repeated traps" and re-tests one of each.
- *How*: this is the "mistakes notebook" of BUILD_PLAN 3C; reuse its tables. The student's own note stays private, is never sent to the AI unless the student opens the tutor on that entry, and is deleted with the account.
- *Effort*: S to M. *AI*: no (optional Ask).

### 4.4 Video, pacing and live-feeling practice

**O. Clips chosen per weakness**
- *Student value*: "You keep falling for *goes-too-far*. Watch 90 seconds on it" from the right moment of the right video, not a whole lesson.
- *How*: tag each lecture video segment with skill and trap codes and timestamps when it is produced (the 102 video prompts already include trap videos); the Explain button's `help` object (BUILD_PLAN 3C.2) gets a `clip` pointing to the best segment for the item's skill and the student's trap. Deterministic lookup.
- *Effort*: S per video batch once tags exist. *AI*: no.
- *Risks*: depends on videos being produced and reviewed; until then, show the written trap check.

**P. Timed sets with a pacing coach**
- *Student value*: practice that feels like the real thing without the pressure of a full mock: a 10 or 15-question timed set with the module clock, and gentle pacing cues ("you're 2 minutes behind; consider flagging and moving on"). After the set, a pacing replay: where time went, which questions to skip-and-return, and "you changed 3 right answers to wrong ones".
- *How*: server clock as in the exam engine (invariant 5); cues come from fixed rules (`pacing-v1`) against `estimated_time_seconds`. **Inside a mock there are no cues and no tutor** (unchanged rule); the pacing replay is offered only after the mock is submitted.
- *Data*: per-answer times, revisions, flags. *Effort*: M. *AI*: no (optional tutor wording after the set).
- *Risks*: cues could stress some students (can be turned off).

**Q. Session and weekly recap**
- *Student value*: a 30-second "here's what changed" after each session: skill ring moved, trap fading, next step. Weekly: a short recap card. Optional guardian copy later with the parent dashboard (deferred in MVP scope).
- *How*: deterministic facts; AI only phrases them, falling back to templates. *Effort*: S. *AI*: optional.

## 5. The learner model (`learner_intelligence`)

One place that holds what we believe about a student, recomputed from answer events so it can always be rebuilt and audited:

| Part | Method (versioned, invariant 3) | Inputs |
| --- | --- | --- |
| Skill mastery | `mastery-v1` (built) | practice and scored mock answers |
| Trap profile | `trap-profile-v1` | wrong options' trap codes, times each trap was offered and avoided |
| Confidence calibration | `calibration-v1` | confidence tap vs correctness |
| Pacing | `pacing-v1` | answer times vs item estimates, revisions |
| Help use | `help-v1` | hint levels used, steps revealed, tutor opened |
| Preferences | none (settings) | tutor mode, explanation style, confidence prompt on or off |

New fields on practice answers (schema change, small): `confidence` (null or sure/think/guess), `hint_level_used` (0 to 3), `steps_revealed`, `tutor_used`, `selection_reason`. Mastery and the trap profile should **not** count an answer as fully independent if the student used level 3 hints first; that is a mastery method change, so it ships as `mastery-v2` only with Atif's approval.

These are study aids. None of them feeds scoring, routing or the score estimate, and the module boundary keeps it that way (`learner_intelligence` reads answers through `assessment`'s service; `ai_gateway` still imports none of them).

## 6. How it fits the existing rules

| Rule | How this plan respects it |
| --- | --- |
| No official scores or extra personal details asked | Only new inputs are an optional test date, weekly minutes and tutor preferences; goals are practice goals, not SAT scores |
| Minors and guardian consent | AI pieces (I, K, Ask, AI wording) need the guardian's AI consent and the add-on, checked server-side; everything else works under the account consent |
| AI tutor off during mocks | Unchanged; pacing cues and recaps also off inside a mock, offered only after submission |
| Scores are labelled estimates | Nothing here produces a score; recaps show raw counts and skill levels |
| Grading changes only with Atif's approval | Mastery v2 (hint discount) and any use of confidence in mastery are listed as decisions; teach-back never affects correctness |
| Deterministic decisions (inv. 1) | Selector, planner, profile, pacing cues and spot-the-trap marking are all fixed code with stored version and reason codes |
| Original content only | Trap names, checks, rubrics and clips are written by us; no provider's taxonomy or text |
| Published items immutable (inv. 4) | Adding Math trap codes or step answers creates new item versions |

## 7. Privacy notes

- **Inferred profiles are personal data.** A trap profile and calibration chart are inferences about a minor. Show them to the student (and guardian when the parent view exists), include them in the data export, delete them with the account, and never use them for advertising or anything outside study. Add them to `docs/security/DATA_MAP.md` and the privacy policy (lawyer review item).
- **Free text** (mistake-journal notes, teach-back answers, tutor messages): masked for emails and phone numbers before any AI call, never in application logs, teach-back and tutor text kept for the existing 90-day retention, journal notes kept until the student deletes them or the account.
- **To the AI provider**: the item, rubric points and the student's message only, with a random session id. Not the fingerprint as a profile: the prompt gets at most "the student chose C; this option's trap is ovr; they have seen this trap often" as a phrase, never ids, names or history dumps.
- **No dark patterns for minors**: streaks and recaps stay encouraging, with no loss-framing pushes; notifications (if any later) are off by default and guardian-controlled for under-16s.

## 8. AI cost notes

Most of the value is free to run: A to H, J, L, M, N, O, P and Q work with no AI at all. That matters because the AI tutor is a paid add-on, and students without it still get a clearly personalized product.

Using the rough rate in BUILD_PLAN 3B (about USD 0.009 per turn at illustrative prices):

| Use | Turns per active student per month (guess) | Cost |
| --- | --- | --- |
| Hints and explanations (already planned) | 100 | about USD 0.90 |
| Explain-it-my-way restyles | 30, mostly cached per item, option and style | under USD 0.15 after caching |
| Teach-back checks (one per session, about 20 sessions) | 20, slightly larger prompts | about USD 0.25 |
| Recap wording | 0 (templates) or 20 small turns | under USD 0.05 |

So roughly **USD 1 to 1.50 per active add-on student per month** at those assumed prices, within the existing per-student caps and global budget. Cost controls: cache restyled explanations per item version, option and style after their first generation passes the verifier (and review the most-served ones); short prompts that send the rubric, not the whole item history; teach-back limited per day; at a cap, students get the stored steps and the written trap check. Prices must be replaced with the chosen provider's real rates.

## 9. Phased build order

Each phase is a few small PRs that pass CI on their own.

1. **Capture the signals** (S to M; done 2026-11-02 apart from steps revealed and selection reason, which arrive with worked-example fading and `path-v1`: confidence, hint level used and tutor used are captured; the 142 Math rationale patterns are reviewed and 1,289 Math items carry trap codes; trap names and checks shipped with the Traps section, `TRAPS_AND_PITFALLS.md`): new practice-answer fields (confidence, hint level, steps revealed, tutor used, selection reason); confidence tap in the UI; Math trap taxonomy, script-proposed mapping and the review sheet for Atif's reviewer; trap names and one-line checks for all codes.
2. **Show the fingerprint** (M): `trap-profile-v1`, `pacing-v1`, `calibration-v1` in `learner_intelligence`; "How you get things wrong" screen; trap-aware explanations (J); mistake journal (N).
3. **Practise against it** (M): spot-the-trap mode (L); `path-v1` next-question engine with twins and reason codes (E); one review queue `review-v1` (F); personal Daily 10 (G); starting check (B).
4. **Plan to the date** (M): optional test date and weekly minutes; `plan-v1` study plan with weekly re-plan (H); session and weekly recaps (Q).
5. **Tutor modes** (M, needs a real AI provider): Coach, Direct, Quick and explain-it-my-way prompts with golden sets per mode (I); teach-back with rubrics (K).
6. **Video and timed practice** (M): clips per trap and skill as videos are reviewed (O); timed sets with pacing coach and post-mock pacing replay (P); worked-example fading for the first skills (M).
7. **Prove it works** (ongoing): measure on work done *without* help: does a named trap recur less after 2 weeks; do twins get answered right; does calibration improve; do repeated mocks change in raw score (shown as an estimate only). Use these to tune weights in new versions, with Atif approving anything that changes mastery.

Phases 1 to 4 need no AI provider, so they can start now. Content is again the long pole: Math trap mapping review, R&W twins, per-trap checks, teach-back rubrics and step answers all need writing and review like questions.

## 10. Decisions

### Approved by Atif (2026-10-31)
1. **Math trap codes**: a script proposes a code per rationale pattern and a person reviews the 142 patterns, using the roughly 12 codes in 4.1 A.
2. **Test date and weekly minutes**: the study plan may ask for these two optional inputs.
3. **Goals**: practice goals only ("solid in 20 of 30 skills"), never a target SAT score.
4. **Hint discount in mastery** (`mastery-v2`): an answer reached after a level 3 hint counts as half evidence.

### Still open
5. **Default tutor mode**: Coach (Socratic) by default with "just show me" after two hints. (Recommended.)
6. **Teach-back**: part of the AI add-on only, opt-in, about once per session. (Recommended.)
7. **Start order**: begin with phases 1 to 3 now, before choosing an AI provider. (Recommended.)
