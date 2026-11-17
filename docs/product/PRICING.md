# Pricing recommendation

Status: prices approved by Atif on 2026-11-05 (no founding package; launch discounts come from voucher codes Atif issues, section 5). Nothing is charged, built into payments or shown on the site. This replaces the price lines in STUDY_PLANS.md section 7 and decision D3, so there is still only one price proposal. All prices are in USD; the payment provider converts them (see section 6).

## 1. The answer

| Product | Price (approved 2026-11-05) | Notes | Access |
| --- | --- | --- | --- |
| **Free** | USD 0 | | Everything that is content: question bank, all videos, lessons, flashcards, traps, built-in tutor, Daily 10, starting check, 1 mock a month (D4) |
| **Sprint** (30-day crash course) | **USD 39** | | 45 days |
| **Prep** (3 months) | **USD 99** | | 4 months |
| **Mastery** (6 months) | **USD 159** | | 8 months |
| **AI tutor add-on** | **USD 9 for 1 month**, or for the length of a plan: Sprint +12, Prep +29, Mastery +49 | | Prepaid, never renews by itself; fair use 300 AI replies a month |
| **Graphing calculator** (Desmos, Atif 2026-11-05: paid) | **USD 3 for 1 month**, or for the length of a plan: Sprint +5, Prep +10, Mastery +15 | | Prepaid, never renews by itself (section 3a) |
| **Plus bundle** (AI tutor + graphing calculator) | **USD 10 for 1 month**, or Sprint +15, Prep +35, Mastery +59 | | 8 to 17% less than buying both |
| Extra mock pack (optional, for free members) | USD 12 for 3 mocks with guided debriefs | | 6 months |
| Second and later child | 30% off any plan and the AI add-on | Does not stack with a voucher; the bigger discount applies | Same family account |
| Second try (same student, same package) | 50% off | | As STUDY_PLANS.md section 7 |
| Upgrade (Sprint to Prep, Prep to Mastery) | Pay the difference | | Within the access period |
| Regional prices | 3 tiers: 100%, 60%, 40% of the USD price (AI add-on never below 50%) | | Section 6 |
| Scholarship | Free plan (and AI add-on with a lower cap) by code | | Section 7 |
| Vouchers and codes | Percent off, amount off, free plan or free AI month, issued by Atif | One code per order | Section 5 |

Changes from the 2026-11-02 proposal: Prep 89 to 99 and Mastery 149 to 159 (both still well under every paid competitor's course price, and under USD 100 for the main package); the AI add-on gets plan-length passes and a monthly cap; family, voucher, regional and scholarship rules are new.

Plans stay **one-time passes, no monthly subscription** (D2). A plan has an end date and parents pay for it, so a renewing charge mostly creates forgotten-renewal refunds. Sprint is the "one month" option for anyone who wants to try paid for a short time. No annual plan either: the longest real need is Mastery's 8 months.

## 2. What the market charges

All checked 2026-11-05 unless a date is given. Prices are as stated by the source; competitors' own pages and review sites change often and some are written by rivals.

| Product | Stated price | What it is | Source (page date) |
| --- | --- | --- | --- |
| Khan Academy + Bluebook | Free | Official practice and lessons | (well known) |
| Khanmigo | about USD 4 a month, up to 10 children | Generic AI tutor | [aitoolsatlas.ai/tools/khanmigo/pricing](https://aitoolsatlas.ai/tools/khanmigo/pricing) (2026, undated) |
| Test Innovators Scholar | USD 49 / 12 months | 1 adaptive test, 1,700+ questions | [testinnovators.com/sat/pricing](https://testinnovators.com/sat/pricing) |
| Test Innovators Valedictorian | USD 199 / 12 months | 12 adaptive tests | same |
| Test Innovators AI Study Buddy | USD 59 / 365 days | AI add-on, sold separately | same |
| Magoosh SAT Premium | USD 129 / 12 months; USD 399 with classes | Self-paced | [collegeprep.uworld.com/sat/best-prep-course-comparison](https://collegeprep.uworld.com/sat/best-prep-course-comparison) (modified 2026-08-18) |
| Kaplan SAT self-paced | from USD 199 (another source says USD 650+ for the tier with its AI advisor) | Self-paced | same; [acely.com/blog/best-sat-prep-options-2026](https://acely.com/blog/best-sat-prep-options-2026) (2026-08-04, a competitor's page) |
| UWorld SAT course | USD 249 all-in-one; earlier noted USD 99 for 30 days to USD 249 for 360 days | Self-paced | same UWorld page; COMPETITOR_COMPARISON.md (2026-10-31) |
| Princeton Review SAT self-paced | USD 299 (flagship course up to USD 2,199) | Self-paced | UWorld page; Acely page |
| PrepScholar | USD 397 course; USD 895 live classes; USD 995 tutoring | Self-paced plan | UWorld page |
| Acely | USD 49 to 149 a month | AI-first SAT app | acely.com (2026-08-04) |
| Self-paced online courses (range) | USD 100 to 1,400, usually 6 to 12 months | | [privateprep.com/sat-test-prep-cost](https://privateprep.com/sat-test-prep-cost) (modified 2026-08-17) |
| Group classes | USD 600 to 1,900, 4 to 8 weeks | Live | same |
| Private tutoring | USD 45 to 500+ an hour (college students 45 to 75, specialists 200 to 400+) | Live | same |

**Where Examutor sits.** It is new, has no reviews or track record yet, and its question bank is still draft until reviewed. So it should price below the known brands (UWorld, Kaplan, Princeton, PrepScholar) and near the budget tier (Test Innovators, Magoosh), while offering more than any of them free. Prep at USD 99 for 4 months is under half of UWorld and a third of Princeton, and costs less than two hours of mid-range tutoring. The AI add-on at USD 9 a month sits between Khanmigo (USD 4, generic) and Acely (USD 49+, AI-first).

## 3. Cost to serve

Estimates for one student. Each line names its assumption; replace them with real numbers after launch.

**Payment and tax.** A merchant of record such as Paddle charges 5% + USD 0.50 per sale (we use Stripe Managed Payments instead; check its current fee in the Stripe dashboard before relying on these margins) ([dodopayments.com/blogs/paddle-fees-explained](https://dodopayments.com/blogs/paddle-fees-explained), 2026-03-21, a Paddle competitor; that page also estimates a 2 to 3% currency margin on foreign sales). In the UK and EU the shown price must include VAT (about 20%), so a USD 99 sale there nets about USD 82 before fees.

**AI tutor.** Today's code defaults to Claude Opus 5.5 (`ai_gateway/provider.py`), with a daily cap of 30 AI turns (`ai_tutor_daily_cap`) and no monthly cap. Anthropic list prices per million tokens (input / output): Opus 5.5 USD 4 / 20, Sonnet 5.5 USD 2 / 10, Haiku 5.5 USD 0.10 / 0.50; cached input USD 0.20 on Opus and Sonnet. Assumed turn: 1,500 input tokens (1,000 of them the cached system prompt and rubric) and 700 output tokens (300 visible plus about 400 for the model's thinking).

| Model | Per turn | Typical month (150 turns) | Heavy month at the 300 cap | Today's worst case (30 a day, 900) |
| --- | --- | --- | --- | --- |
| Opus 5.5 (current default) | about USD 0.016 | USD 2.40 | USD 4.80 | USD 14.40 |
| Sonnet 5.5 | about USD 0.008 | USD 1.20 | USD 2.50 | USD 7.40 |
| Haiku 5.5 | about USD 0.0005 | USD 0.08 | USD 0.15 | USD 0.45 |

So with only a daily cap, a heavy student on Opus costs more than the USD 9 they pay. Two fixes, both needed before AI is sold: **a monthly cap of 300 AI replies** (the student then gets the stored explanation and the built-in tutor, as at the daily cap today), and **an evaluation of Sonnet 5.5 or Haiku 5.5 on the tutor golden set**. Switching the model is a versioned method change and needs Atif's approval (invariant 3); this doc does not change it. With the 300 cap the monthly price is safe even on Opus: USD 9 less fees and VAT leaves about USD 6.50, against USD 2.40 typical and USD 4.80 at the cap. The plan-length passes are cheaper per month (Mastery's USD 49 nets about USD 4.70 a month in the UK or EU), so on Opus a student who hits the cap every month would cost slightly more than they pay; on Sonnet or Haiku every pass and the 50% regional AI price keep a clear margin.

**Hosting.** The Oracle server (1 core, 8 GB) is a fixed cost whatever the student count. Budget USD 50 a month once real traffic arrives (a larger server, backups, email), which at 500 active students is about USD 0.10 per student a month.

**Video.** About 6 hours (360 minutes) of lectures. Serving from our own server costs nothing extra until bandwidth runs out. Cloudflare Stream would be USD 5 a month for storage (per 1,000 minutes) plus USD 1 per 1,000 minutes watched ([developers.cloudflare.com/stream/pricing](https://developers.cloudflare.com/stream/pricing), checked 2026-11-05), which is about USD 0.15 for a Sprint student, 0.40 for Prep and 0.90 for Mastery.

**Email.** Weekly reports to student and parent: about 2 emails a week, well under USD 0.10 per plan at common transactional email rates (provider not chosen).

| Per sale (US buyer, no AI) | Sprint 39 | Prep 99 | Mastery 159 |
| --- | --- | --- | --- |
| Payment fee | 2.45 | 5.45 | 8.45 |
| Hosting share | 0.15 | 0.40 | 0.80 |
| Video (Cloudflare Stream) | 0.15 | 0.40 | 0.90 |
| Email | 0.05 | 0.10 | 0.10 |
| Refund allowance (5% of price) | 1.95 | 4.95 | 7.95 |
| **Left over** | **about 34 (87%)** | **about 88 (89%)** | **about 141 (89%)** |

A 30% voucher still leaves the plans about 85%. At the 40% regional tier, Sprint (USD 15.60) still keeps about 85%, but a fixed per-sale fee of about USD 0.50 grows quickly as a share below that, which is one reason tier C stops at 40%. The real cost not in the table is **people time**: content review, support emails and refunds. That, plus about USD 100 a month of fixed costs, is what the margin pays for. Two Prep sales a month cover the fixed costs.

## 3a. Graphing calculator (Desmos)

Atif decided on 2026-11-05 that the Desmos calculator is a paid extra.

**What Desmos's terms say** (Desmos Studio API Terms of Service, version 1.0, updated 2025-07-11, [github.com/desmosinc/policies/blob/main/api-terms.md](https://github.com/desmosinc/policies/blob/main/api-terms.md), read 2026-11-05):
- Any use that end users reach in production counts as commercial use and needs the paid **Commercial Tier**, by a self-service plan or a signed Commercial Addendum (sections 2(a), 3(a)). The free Trial Tier covers only personal non-commercial use or a 90-day internal test.
- Fees are paid **in advance** and cannot be cancelled or refunded (3(b)). So this is a fixed cost we pay whether or not students buy the add-on.
- We may not use the Desmos name or logo in marketing without Desmos's written consent (6(b)), and Desmos branding inside the calculator must stay visible (5(b)(iii)). So the pricing page says **"graphing calculator"**, not "Desmos", until consent is given.
- The terms do not say whether we may charge users for access to the calculator. Confirm this in the Commercial Addendum before selling it (**LAWYER**).

**What it costs.** Atif's Desmos quote (2026-11-05): **GBP 100 per 1,000 students**, bought as a block in advance, **paid monthly** (confirmed by Atif). So it is a fixed GBP 100 (about USD 130) a month. At full use it is only GBP 0.10 (about USD 0.13) per student. When the app has few students, though, the whole block falls on them: 20 calculator students pay for a block meant for 1,000. After fees and VAT, each USD 3 month of the add-on nets about USD 2 (about GBP 1.55).
- Sold alone at USD 3, it needs about 65 paying calculator students every month just to break even. Below that, it loses money every month.
- Included in the paid plans, it is small next to plan income once there are enough students. At about 100 students on paid plans, plan income averages about USD 2,500 a month (Prep is USD 99 for 4 months), and the calculator is about 5% of that.
- **Recommended (Atif's idea, 2026-11-05): launch without Desmos** and start the monthly block only when about 100 students are on paid plans. Until then every mock and practice set uses a basic on-screen calculator (a handheld calculator is also allowed on the real test). At that point, include the graphing calculator in every paid plan and the Plus bundle, and offer the USD 3 add-on only to free members. It stays a paid feature, and the monthly cost stays about 5% of plan income. Stop the block in any month where calculator students fall well below 65 and no plans are active.
- Either way, only paying members load Desmos at first, so the first block of 1,000 lasts. Once the app regularly passes 1,000 calculator students, the cost per student is so low that the graphing calculator could be included in every plan, or even in free mocks.

**Why the price is low.** Students already get Desmos free at desmos.com, and it is built into Bluebook on test day. What we sell is having it inside our timed mocks and practice, like the real test. A high price would push students to use desmos.com in another tab.

**Two things to watch.**
- A free member's mock should still have a calculator so it stays a fair simulation. Recommendation: free members get a basic on-screen calculator in mocks (or may use a handheld one, which the real test allows), and paid members get the graphing calculator. This keeps "mocks are free" true while Desmos stays paid.
- If the Commercial Tier costs the same for 1 or 10,000 users, putting the graphing calculator into every paid plan may earn more than selling it alone, because it makes the plans more attractive at no extra cost per student. Test this after launch (section 8).

## 4. Family and multi-child

- Each child needs their own plan, because a plan is one student's schedule.
- **Second and later child: 30% off** plans and the AI add-on, applied at checkout for children on the same parent account. Cost to serve is per student, so the discount still leaves over 80%.
- **How it is applied (built 2026-11-17, rule `siblings-discount-v1`, `backend/app/modules/billing/siblings.py`):** the "siblings discount" is taken off by the server at payment, with no code. The first student of the family is the one with the family's earliest paid order for a study plan or the AI tutor, and always pays the list price. Every other student on the same parent account gets the percent off any study plan and any AI tutor package. It never stacks with a voucher: the bigger discount applies and a losing code is not used up. A refunded first order no longer counts. The owner sets the percent (30 by default, 0 switches it off) in Admin under Packages. Each order records which discount it used and the rule version.
- A parent studying for themselves (the "for self" profile from the family accounts work) counts as a family member for the discount.
- No "family unlimited" bundle at launch: it is hard to price before we know how many families have 2 or more children taking the SAT in the same year.

## 5. Vouchers and codes (replaces the founding offer)

Atif decided on 2026-11-05: no founding package. Atif gives out voucher and discount codes himself.

- **Types of code:** percent off (for example 30% for early families, schools or partners), a fixed amount off, a free plan (scholarships, section 7, and testers), and a free month of the AI tutor or the Plus bundle.
- **Each code sets:** what it applies to (any plan, one package, the AI add-on, the calculator), its value, its expiry date, total uses, and uses per family. It may be single-use (a code for one family) or shared (a code for a school or a campaign).
- **Rules:** one code per order. A code does not stack with the second-child discount; the bigger discount applies. Codes never apply to an upgrade difference or a second try (already 50%). A refunded order frees the code's use again.
- **Where it lives:** with a merchant of record, codes are created in the provider's dashboard (we create them in our own vouchers table, not in Stripe, and the checkout records the code on the order). An admin screen for creating codes is item 10 in STUDY_PLANS.md section 12, so Atif does not need the provider's dashboard for everyday codes.
- **Showing a discount:** the checkout shows "Code SCHOOL30: -USD 30". The pricing page never shows a crossed-out "was" price, because UK and EU consumer rules limit reference prices that nobody really paid (**LAWYER**).
- **Tracking:** every order stores its code, so section 8 can compare families who used codes with those who didn't.

## 6. Regional prices

Merchants of record can show a different local price per country. Suggested tiers, by purchasing power:

| Tier | Share of USD price | Example countries (to confirm against real sales) | Prep |
| --- | --- | --- | --- |
| A | 100% | US, Canada, UK, EU west and north, Australia, New Zealand, Gulf states, Singapore, Hong Kong, Japan, Korea | USD 99 |
| B | 60% | EU south and east, Latin America, Turkey, Malaysia, Thailand, China, South Africa | about USD 59 |
| C | 40% | India, Pakistan, Bangladesh, Egypt, Nigeria, Kenya, Vietnam, Indonesia, Philippines | about USD 39 |

- The AI add-on never drops below 50% (USD 4.50 a month), because its cost is the same everywhere.
- Round to local charm prices once the currencies are set up.
- Start with tier A only at launch, add B and C when the first sales show where buyers are. A VPN can pick a cheaper tier, so watch for a mismatch between card country and price country.

## 7. Scholarships

- **Free plan codes** given through schools, counsellors and charities, who decide who qualifies. We collect no income or hardship documents (invariant 8 and data minimisation).
- A parent can also ask by a short form ("tell us in a sentence why"); Atif or a reviewer approves by hand.
- A scholarship includes the AI add-on capped at 100 replies a month (about USD 0.80 on Sonnet, USD 1.60 on Opus).
- Budget: up to 1 free plan for every 10 paid plans, reviewed every quarter.

## 8. What to test after launch

Run tests one after another (for example, one month at each price) rather than showing two prices at once, so no two families see different prices for the same thing on the same day.

1. **Prep price:** USD 89, 99 and 119. Measure the share of finished starting checks that buy a plan, and the refund rate.
2. **Plan mix:** how many pick Sprint, Prep or Mastery, and whether the placement suggestion (STUDY_PLANS.md section 4) is followed.
3. **AI add-on:** take-up rate, real replies per student, cost per student, how many reach the 300 cap. Revisit "AI included in Prep and Mastery" (D5) after one month of data.
4. **Refunds:** rate and reasons, especially in the first 14 days.
5. **Family discount:** how many families add a second child.
6. **Regional tiers:** sales and refunds per tier once B and C are open; any VPN abuse.
7. **Completion:** share of plan sessions done per week, by package. Low completion on Mastery would suggest selling it as Prep plus an extension instead.
8. **Graphing calculator:** take-up alone and in the Plus bundle; whether including it in every plan increases plan sales; total add-on income against the Desmos fee.
9. **Mock pack:** whether free members buy extra mocks, and whether the 1-a-month cap pushes them to a plan or away.

## 9. Decisions for Atif

| # | Decision | Recommendation |
| --- | --- | --- |
| P1 | Plan prices | **Approved 2026-11-05:** Sprint 39, Prep 99, Mastery 159, and the add-on prices in section 1 |
| P2 | Founding offer | **Decided 2026-11-05:** no founding package; Atif issues voucher and discount codes (section 5) |
| P3 | AI add-on price and cap | USD 9 a month or a plan-length pass (12 / 29 / 49), prepaid, 300 replies a month; add the monthly cap before selling it |
| P4 | Tutor model | Evaluate Sonnet 5.5 and Haiku 5.5 against the golden set before launch; keep Opus 5.5 only if the cheaper models fall short |
| P5 | Family discount | 30% off for the second and later child |
| P6 | Regional prices | Tier A only at launch, tiers B (60%) and C (40%) after first sales |
| P7 | Scholarships | Free codes through schools and charities, up to 1 in 10 paid plans |
| P8 | Extra mock pack | Sell it at USD 12 for 3, only if D4 (1 free mock a month) is chosen |
| P9 | Graphing calculator (Desmos) | Launch without it (GBP 100 a month block). Switch it on at about 100 paid-plan students, included in plans; USD 3 a month or 5 / 10 / 15 per plan, plus a Plus bundle with the AI tutor at USD 10 a month or 15 / 35 / 59. Quote is GBP 100 a month per 1,000 students; confirm in writing that we may charge for access. Basic calculator for free members in mocks |

Still open from STUDY_PLANS.md: payment provider (D1), refund terms (D6), and the lawyer review before any public sale.
