# Structured study plans (paid packages)

Status: proposal for owner review, 2026-11-02. Nothing is built, bought or signed up for. Prices are suggestions, not decisions. Legal items marked **LAWYER** need review before any public sale.

## 1. The idea in one paragraph

Every resource stays free for members: the question bank, the 102 lecture videos, text lessons, flashcards, the trap library and Spot the trap, and the mock exams. What a family pays for is the **plan**: a day-by-day schedule to a test date that says exactly what to watch, read, try and practise today, checks progress every week, re-plans around missed days and weak skills, schedules and debriefs the mocks, and sends a weekly report to the student and guardian. Three packages: **Sprint** (1 month crash course), **Prep** (3 months) and **Mastery** (6 months of detailed lectures with exercises between them).

## 2. Recommendations (short)

1. **One-time passes, not subscriptions.** A plan has an end date, parents buy it, and many buyers are minors' guardians. A pass that does not renew avoids surprise charges and most cancellation complaints. Prices are now in PRICING.md (2026-11-05): Sprint USD 39, Prep USD 99, Mastery USD 159.
2. **Sell the structure, keep content free.** The paid entitlement is `study_plan` (with a tier and an end date). No video, question or lesson is ever locked behind it, so a free member never meets a paywall in the middle of learning.
3. **Placement by diagnostic plus test date.** A free 35 to 45 minute starting check places the student; the test date picks the package length. The check is free so the recommendation comes before the payment.
4. **Plans are versioned content.** Each package is a reviewed template in `content/sat/plans/`, filled in for each student by a deterministic `plan-v1` method. Template version and method version are stored on every enrolment (invariant 3). No LLM decides what is scheduled.
5. **Guardian pays for 13 to 17.** The student can request a plan; the guardian gets an email, sees the price and terms, and pays. Students 18+ buy for themselves.
6. **Payment provider: Stripe Checkout with Managed Payments (Stripe is the merchant of record), decided 2026-11-13; live since launch (see docs/operations/PAYMENTS.md).** Paddle and Lemon Squeezy were considered and not used. A merchant of record collects and pays sales tax and VAT worldwide, which a solo seller otherwise has to register for country by country. Code goes behind a `PaymentProvider` interface, so the choice can change later.
7. **14-day refund, no questions asked** (draft, **LAWYER**). No score guarantee of any kind (invariant 9).
8. **AI tutor stays a separate add-on** at launch, with an option to include it in Prep and Mastery once real costs are known (it is about USD 1 to 1.50 per active student a month at the assumed prices in PERSONALIZED_LEARNING.md). Payment never counts as AI consent.

## 3. What we already have to build from

| Resource | Today | Used by plans as |
| --- | --- | --- |
| Lecture videos | All 102 rendered (checked 2026-11-02 in Atif's folder: 101 series files at 720p plus the approved MATH-ALG-04 pilot, all with audio, about 6 hours in total, every length within its brief). Only the pilot has been content-reviewed so far | "Watch" blocks |
| Text lessons | 2 (MATH-ALG-01, RW-SEC-01), drafts | "Read" blocks; one per skill is needed |
| Question bank | 2,507 original items, all draft (1,903 Math, 604 R&W) | "Try" (checkpoint) and "Practise" blocks |
| Traps | 21 R&W and 13 Math trap codes, trap library, Spot the trap, trap profile | Weekly "trap drill" blocks |
| Flashcards | From misses, `leitner-v1` | Daily 5-minute review block |
| Mock exams | Adaptive engine; forms assembled from the bank; 60% routing cut approved 2026-11-11 (recalibrate after about 200 real mocks) | Scheduled full mocks with a guided debrief |
| Skill map | 30 skills, `mastery-v1` | Placement, weekly re-plan, progress report |
| Personal Daily 10, `plan-v1` idea | Designed in PERSONALIZED_LEARNING.md (item H) | The free plan's daily mix; paid plans extend it |

**Materials added with this PR (2026-11-02).**
- *Readings:* draft lessons for the 28 skills that had none (30 of 30 skills now have one), in the existing lesson format. Math answers are recomputed by a test. All status `draft`; none is human-reviewed.
- *Exercise sets:* `content/sat/exercises/video-exercises.json` gives each of the 102 videos a practice set rule (5 questions after a concept video, 8 after worked examples, 6 trap-focused after a traps video; 5 orientation videos have none). Three sets have too few fresh questions and are flagged: EOI-02 concept (7 questions in range), PSD-07 concept (0 in range) and PSD-07 worked (7).
- *New questions:* 32 Reading and Writing questions on word-for-word excerpts from public-domain novels (Austen, Edgeworth, Chesterton), licence `public-domain-literature` recorded per item with its source locator. Draft; a ChatGPT solve and check packet is in the project folder at `review/chatgpt-open-pd/`.
- *Licence findings:* OpenStax is CC BY-NC-SA (non-commercial), so it is **not usable** for a paid product. Illustrative Mathematics first edition is CC BY 4.0 and could supply Math lesson material with attribution, but nothing is imported. See `content/sat/blueprint/source_register.json`.

**Readings.** The ebook PDFs in the project folder (for example "Circles in the Coordinate Plane") have unknown authorship. Unless Atif wrote them or holds the rights, plans must not use them; readings come from our own lesson notes instead (decision D7).

**Bank depth per skill (drafts, before review).** Math is deep (35 to 351 per skill). R&W is thin in places: Cross-text 24, Textual evidence 25 (plus 8 new), Text structure 31 (plus 8 new), Rhetorical synthesis 36. A Mastery student does roughly 2,000 to 2,500 practice questions plus 6 mocks, so R&W needs about 40 more items in each thin skill before Mastery launches, and every scheduled item must be reviewed and approved first (the existing content-review bottleneck).

## 4. Placement

1. **Starting check (free, 35 to 45 min):** one short adaptive set per section covering all 8 domains, the "starting check" from PERSONALIZED_LEARNING.md item B. Not an SAT score; the result is a per-skill band (`new`, `shaky`, `solid`) and the trap profile.
2. **Two optional inputs:** test date and minutes per week (already approved as the only extra data we ask for). No target score, no official scores, no school.
3. **Package suggestion (deterministic):**

| Days to test date | Suggested | Also offered |
| --- | --- | --- |
| Under 21 | Free Daily 10 and one mock; Sprint compressed to the days left | Sprint |
| 21 to 60 | Sprint | Prep |
| 61 to 150 | Prep | Mastery if many skills are `new` |
| Over 150, or no date | Mastery | Prep |

4. **Within a plan,** `solid` skills get a short "test out" checkpoint instead of the full lecture block; a pass skips the block and frees time for weak skills.

## 5. The three packages

All three share one building block, the **session**:

| Block | What | Time |
| --- | --- | --- |
| Warm-up | Flashcards due (`leitner-v1`) | 5 min |
| Watch | One lecture video (concept, worked or traps) | 3 to 6 min |
| Read | Matching lesson notes, key points | 5 to 10 min |
| Try | Checkpoint: 3 to 5 questions, untimed, hints on | 5 to 10 min |
| Practise | Skill set (Learn days) or mixed timed set (Practise days) | 15 to 30 min |
| Fix | Review misses: written explanation, twin retry, trap tag | 5 to 10 min |

A day's session is built from the template's slot ("Learn MATH-ALG-04") and the student's state, so two students on the same day of Prep can see different videos.

### 5.1 Sprint: 1 month crash course

For students who already know most content. About 60 min a day, 6 days a week (6 hours a week), 4 weeks plus test week.

| Week | Focus | Contents |
| --- | --- | --- |
| 0 (day 1) | Start | Orientation videos 1 to 5; starting check; plan built |
| 1 | Highest-yield gaps | Weakest 6 skills ranked by (domain weight x gap); concept video + checkpoint + practice each; Spot the trap twice |
| 2 | Next gaps + timing | Next 6 skills; first timed mixed sets; **Mock 1** at the end of the week, then guided debrief |
| 3 | Mock fixes | Skills that Mock 1 exposed; trap drills from the trap profile; pacing video revisited |
| 4 | Test conditions | **Mock 2** early in the week; debrief; mixed timed sets only; last 2 days light review, test-day checklist |

Videos used: about 25 (orientation + R1 concepts for weak skills + trap videos). Practice: about 600 to 800 questions plus 2 mocks.

### 5.2 Prep: 3 months

The default package. About 5 hours a week (5 sessions of about 60 min), 13 weeks.

| Phase | Weeks | Focus |
| --- | --- | --- |
| A. Foundations | 1 to 6 | Every skill once, by domain, alternating R&W and Math days: concept video, reading, checkpoint, skill practice. Weak skills get the worked-example video too. Week 3 ends with a domain quiz per section |
| B. Apply | 7 to 10 | Mixed timed sets, traps videos, Spot the trap weekly, spaced review of Phase A skills. **Mock 1** in week 7, **Mock 2** in week 10, each followed by a debrief session |
| C. Sharpen | 11 to 13 | Re-plan from mocks; **Mock 3** in week 12; final week light, pacing and test-day routine |

Videos used: all R1 concepts (41), worked and trap videos for weak skills (typically 20 to 35). Practice: about 1,300 to 1,600 questions plus 3 mocks.

### 5.3 Mastery: 6 months of detailed lectures

For students starting early or with many `new` skills. About 4 hours a week (4 sessions of 60 min, or shorter daily), 26 weeks. Every skill gets the full lecture sequence with exercises between the videos.

| Phase | Weeks | Focus |
| --- | --- | --- |
| A. Orientation and Algebra + Information and Ideas | 1 to 6 | Per skill: concept video, reading, checkpoint, exercises, worked video, more exercises, traps video, trap drill, end-of-skill quiz |
| B. Advanced Math + Craft and Structure | 7 to 12 | Same sequence. **Mock 1** in week 8 as a baseline under test conditions |
| C. Problem-Solving and Data + Expression of Ideas | 13 to 17 | Same sequence. Cumulative review week 15. **Mock 2** in week 16 |
| D. Geometry and Trig + Standard English Conventions | 18 to 21 | Same sequence. **Mock 3** in week 21 |
| E. Integrate | 22 to 24 | Mixed timed practice, spaced review, harder Module 2 style sets. **Mock 4** in week 23 |
| F. Peak and taper | 25 to 26 | **Mock 5** in week 25; debrief; light final week |

Videos used: all 102. Practice: about 2,000 to 2,500 questions plus 5 mocks and 8 domain quizzes. The weekly "unit quiz" uses items held back from that week's practice, so it measures and does not just repeat.

### 5.4 What all paid plans add over the free experience

- The calendar to the test date, with today's session ready on opening the app.
- Weekly check-in: mastery change, adherence, trap profile change, and the re-plan with plain reasons ("we added 2 sessions on Percentages because 3 of your last 5 misses were the `m-percent` trap").
- Mock schedule and a guided debrief session after each mock (built from the mock's misses).
- Weekly email report to the student, and to the guardian for 13 to 17 (no answers, just time spent, sessions done, skills moved).
- Plan certificate of completion (not a score, invariant 9).

## 6. Adaptive rules (`plan-v1`, deterministic)

- **Missed sessions** roll forward. If more than 3 pile up, the planner drops the lowest-value blocks (by domain weight x gap) instead of stacking them; it never schedules more than 1.5x the chosen daily time.
- **Test date moves:** the plan is rebuilt with the same template, keeping completed work; if the time left fits a shorter package better, the student is told, but nothing is refunded or charged automatically.
- **Weekly re-plan** (server job, Sunday in the student's time zone): recompute skill priorities from `mastery-v1` and the trap profile; insert or remove extra blocks; record the reasons.
- **Test out:** a `solid` skill's lecture block becomes a 5-question checkpoint; 4 or more correct marks the block done.
- **Mocks** are never moved closer than 6 days apart. The plan does not change the mock clock, routing or scoring; it only schedules the mock.
- Every enrolment stores `template_id`, `template_version` and `method_version` (`plan-v1`). A change to the method is a new version, and Atif approves it (as with grading).

## 7. Pricing and packaging

Reference points (stated prices from COMPETITOR_COMPARISON.md, which change often): UWorld USD 99 for 30 days to USD 249 for 360 days, Kaplan from USD 199, Princeton USD 299, PrepScholar USD 397, Magoosh USD 49 a month, Test Innovators USD 49 to 199 a year. Khan Academy and Bluebook are free.

**Recommended: one-time passes.** Prices, founding, family, regional and scholarship rules are in PRICING.md, which replaces the prices that were here.

| Package | Price | Access | Includes |
| --- | --- | --- | --- |
| Sprint | see PRICING.md | 45 days | Plan, weekly check-ins, 2 scheduled mocks + debriefs, weekly report |
| Prep | see PRICING.md | 4 months | The same for 3 mocks |
| Mastery | see PRICING.md | 8 months | The same for 5 mocks + domain quizzes |
| AI tutor add-on | see PRICING.md | Prepaid, by the month or for the plan length | Needs guardian AI consent, unchanged |

- Access runs longer than the plan so a missed week or a moved test date does not cost the family the plan.
- **Upgrade:** Sprint to Prep, or Prep to Mastery, within the access period at the price difference.
- **Second try:** a student who finishes a plan and takes the SAT again can restart the same package at 50%. We never ask for their official score.
- **Regional pricing** (optional, decision D3): lower prices in some countries by purchasing-power tiers, which a merchant of record supports.

Alternatives considered: a single monthly subscription (simpler billing, but it renews on families who forgot and does not match a plan with an end date); a free plan with paid "pro" features (blurs what is free).

## 8. Entitlements and data model

Entitlements are decided only on the server (invariant 1). `app/core/entitlements.py` already has a config-based `has_ai_tutor`; billing replaces its inside without changing callers.

**`billing` module (owns):**
- `billing_customers` (guardian account or adult student; provider customer id; no card data, ever)
- `billing_orders` (product code, price, currency, provider order id, status)
- `billing_entitlements` (owner student profile, `kind` = `study_plan` or `ai_tutor`, `tier`, `starts_at`, `ends_at`, `source` = purchase / grant / refund-revoked, `order_id`)
- `billing_webhook_events` (provider event id unique, so every webhook is processed once: invariant 6)

**`study_planner` module (owns):**
- `planner_templates` (reviewed JSON templates, immutable once published; edits make a new version, like questions: invariant 4)
- `planner_enrolments` (student, template id and version, method version, test date, weekly minutes, start, status)
- `planner_sessions` (date, slot, blocks with content ids, reasons)
- `planner_block_completions` (idempotent on block id)
- `planner_replans` (week, inputs summary, changes, reasons, method version)

`study_planner` asks `billing` through its service interface ("does this student have `study_plan` until when?") and reads mastery through `learner_intelligence`/`learn`; it never reads their tables. `ai_gateway` may phrase reasons but never imports billing or decides the plan (invariant 2).

**Rules:** the free Daily 10 and every resource work with no entitlement. When an entitlement ends, the student keeps their progress and history; only the schedule, check-ins and reports stop. Every planner and billing route checks resource ownership (invariant 7).

## 9. Minors and guardian purchase

- 13 to 17: only the guardian account can buy. The student taps "Ask my guardian"; the guardian gets an email with the package, the full price, access length and refund terms, and buys in their own session. The student cannot enter payment details.
- 18+: buys for themselves.
- Checkout has no pre-ticked boxes; the AI tutor consent remains its own unticked box and its own record. Paying never grants consent.
- The weekly report to a guardian contains time and progress only, never the student's answers or tutor messages.
- Marketing to students under 18 stays off; plan emails are service emails (privacy-policy and guardian-consent already allow these).
- **LAWYER:** contracts with minors and consumer rules for digital services differ by country.

## 10. Payment provider options

Fees below are from memory of public pages and must be checked before signing up.

| Option | What it does | Fit |
| --- | --- | --- |
| **Paddle** (merchant of record; considered, not used) | Sells on our behalf; collects and pays VAT and sales tax; handles invoices, refunds and chargebacks; local prices | Best for a solo seller selling worldwide. Higher fee (about 5% + USD 0.50) |
| **Lemon Squeezy** (merchant of record; considered, not used) | Same idea, simpler; owned by Stripe | Similar fit; check that it still onboards new sellers |
| **Stripe Checkout + Stripe Tax** | We are the seller; Stripe processes; Stripe Tax calculates tax but we register and file | Lowest fees (about 2.9% + USD 0.30 in the US); needs a company in a Stripe-supported country and tax registrations as sales grow. MVP_SCOPE.md names Stripe |

Decision: Stripe Checkout with Managed Payments (Stripe as merchant of record). Either way we use hosted checkout (no card fields on our site) and verify signed webhooks. Atif creates the account; Claude never holds the keys.

## 11. Refund terms (draft, **LAWYER**)

1. **14 days, full refund, no reason needed,** from the purchase date, for any package. One refund per family per package.
2. After 14 days, no refund, except where the law requires one or where Examutor could not provide the service (for example, an outage longer than 48 hours in a week, which also extends access by a week automatically).
3. A refund ends the plan entitlement; the student keeps every free resource and their history.
4. Upgrades are refunded as the difference only.
5. No score guarantee and no refund linked to scores: Examutor is an independent practice tool and its mocks are simulations (invariant 9).
6. EU and UK: the 14-day withdrawal right for digital services may be lost once the service starts if the buyer expressly agrees; we choose to give the 14-day refund anyway, which is simpler and kinder. **LAWYER** to confirm the wording.

Terms of service section 9 gets these terms; the privacy policy and `subprocessors.md` get the chosen provider.

## 12. Build list (PRs)

Sizes are rough solo-engineer days, including tests.

| # | PR | Depends on | Size |
| --- | --- | --- | --- |
| 1 | Plan templates as content: `content/sat/plans/{sprint,prep,mastery}.json`, JSON schema, validator, a test that every slot points at a real skill, video label or quiz (built: see STUDY_PLAN_ENGINE.md) | none | 2 |
| 2 | `study_planner` core: enrolment, `plan-v1` schedule builder, today endpoint, block completions (idempotent), migration | 1 | 5 |
| 3 | Starting check and package suggestion (placement) | 2, personalized-learning item B | 3 |
| 4 | Weekly re-plan job with stored reasons; missed-day and test-date rules | 2 | 3 |
| 5 | `billing` module: `PaymentProvider` interface, fake provider for tests, entitlements table, webhook endpoint (signed, idempotent); `core/entitlements` reads it | none | 5 |
| 6 | Stripe adapter and checkout session (done, D1 decided) and checkout session | 5, D1, Atif's account | 3 |
| 7 | Guardian purchase flow: "Ask my guardian" email, guardian checkout, grants per student profile | 5, 6 | 3 |
| 8 | Web: pricing page, plan picker, Today view, calendar, weekly check-in, upgrade | 2, 4, 7 | 6 |
| 9 | Mock debrief session generator and weekly report emails (student and guardian) | 2, email provider | 3 |
| 10 | Admin: grant/revoke access, refund handling from provider events, comp passes for testers | 5 | 2 |
| 11 | Legal text: terms section 9, refund policy, privacy and subprocessors updates (drafts for the lawyer) | D1 | 1 |
| 12 | Content top-up: about 40 more R&W items in each thin skill, and a text lesson for every skill | review capacity | ongoing |
| 13 | Learning loop: plan adherence and outcome logging for calibrating `plan-v1` (changes need Atif's approval) | 2 | 2 |

About 38 working days for 1 to 11. A private test can run with PRs 1 to 5 and 8 using comp passes before any real payment is taken.

**Launch gates:** reviewed items cover every scheduled slot; R1 videos (41) content-reviewed for Sprint and Prep, all 102 for Mastery (all are rendered; review is the gate); 60% routing cut approved (mocks); email provider chosen; payment account live; lawyer review done.

## 13. Open decisions for Atif

| # | Decision | Recommendation |
| --- | --- | --- |
| D1 | Payment provider | Decided: Stripe with Managed Payments (2026-11-13) |
| D2 | One-time passes or subscription | One-time passes |
| D3 | Prices, and regional pricing | Moved to PRICING.md section 9 (P1 to P8) |
| D4 | Are mocks fully free, or capped for free members (for example 1 a month) with plans scheduling more | Free but capped at 1 a month; plans include their scheduled mocks. This is the one exception to "everything free", so it is your call |
| D5 | AI tutor inside Prep and Mastery, or always separate | Separate at launch; revisit after a month of real cost data |
| D6 | Refund terms | 14 days, full, no questions |
| D7 | The ebook PDFs in the project folder: are they yours to use as readings? | Use only if you wrote them or hold the rights; otherwise readings come from our lesson notes |
| D8 | Launch order | Prep first (largest market, needs only the 41 R1 videos reviewed), then Sprint, then Mastery once all 102 videos are reviewed and the R&W top-up is done |

## Desmos calculator as a paid feature (recommendation, 2026-11-05)

Status: proposal; Atif has decided Desmos is paid and the built-in calculator stays free. No price is
decided and nothing is billed yet.

- **Recommended: include Desmos in Prep and Mastery, and in Sprint too**, rather than selling it
  alone. It costs Examutor little per student (the key is shared; confirm Desmos's commercial terms
  first), a separate USD 3-5 line item would add checkout friction for a small amount, and "graphing
  calculator included" is an easy reason to choose a plan over the free tier.
- **If Atif prefers a stand-alone price:** a one-time add-on of about USD 9 for the plan's access
  period, shown in the same upgrade box.
- **Free forever:** the built-in calculator, for every Math question, in practice and mocks.
- **Before charging:** read Desmos's API terms (desmos.com/api-terms; the page did not load for me
  when I tried on 2026-11-05) and check that selling access to a calculator embedded through the API
  is allowed. If it is not, the built-in calculator is the fallback and this section is dropped.
- **Build:** `entitlements.has_desmos` today reads `EXAMUTOR_DESMOS_ACCESS`; when billing arrives it
  reads a `desmos` entitlement (or the plan tier) like `study_plan`.
