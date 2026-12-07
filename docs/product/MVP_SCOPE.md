# MVP scope

## Rasikh (Qatar) pilot scope (7 Dec 2026)
Goal: one private-school pilot runs a full period of the Arabic learning loop (diagnostic,
catch-up practice, re-check), with teachers saying it saves or repays their time. See ADR 0003 and
the goals plan (Phase 0 to Phase 5).

- **Phase 0, foundations (WS0, WS1):** policy settings at five levels with locks and audit;
  memberships and tenancy; Arabic-first right-to-left interface; evidence tiers. Gate: settings,
  roles and Arabic layout pass tests, and a policy change needs no code change.
- **Phase 1, Arabic learning loop (WS2, WS3, WS4):** Arabic standards map with bands; native and
  additional-language tracks with placement; start-of-period diagnostic linked to catch-up;
  re-checks; practice tagged to book and page; schools, classes and rosters.
- **Readiness track (WS6):** Qatar University English readiness (IELTS 5.5 and ACCUPLACER ESL
  waiver), planned and unlisted, original items only.
- **Later:** teacher and school views (WS5, WS9), more subjects and teacher-approved AI feedback,
  national view on generated data (WS10), Grade 12 readiness and KG-3 fluency.
- **Out of scope for the pilot:** government schools, real pupils under 13 until Atif and legal
  advice decide, leaderboards or any ranking of pupils, national figures from practice data.

## Inherited Examutor scope (exam preparation)

## Must have
Registration, email verification, sign-in, reset, sign-out; onboarding; diagnostic; baseline report (raw + per-skill, no SAT-scale number); practice sets with explanations; AI explain/hint grounded in approved items; study plan with reasons; mock exam labelled as an Examutor simulation; admin content workflow with two-reviewer approval; Stripe billing with server-side entitlements; privacy export/delete.

## Later
Parent dashboard, lessons beyond one per skill, IRT/Bayesian mastery, score estimate, referral programme, additional paid tiers.

## Out of scope (first release)
Other exams, native apps, self-hosted models, voice, tutor marketplace, school integrations, official-score claims, unreviewed generated content, microservices.

## Launch content bar
~500 reviewed items and 2 full mock forms (each needs Module 2 easier/harder variants). 2,500 is a later target.
