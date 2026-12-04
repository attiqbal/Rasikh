# Examutor whole-site audit, 3 December 2026

Scope: `main` at 75a2ec9 (includes PR #105). Fixes are on branch `claude/project-thread-kvdlcm`. No PR, no deploy.
Earlier reviews (AUDIT_2026-10-30, PRODUCT_REVIEW_2026-11-12, site audit 2026-11-15, COMPETITOR_REVIEW_2026-12-03) are not repeated except where an item is still open.

## What I ran

- The whole app locally: Postgres, the API with the full SAT, GRE and GMAT banks, and the production web build.
- 22 public pages and 28 signed-in screens, each on phone (390 px) and laptop (1366 px), in light and dark. Every view got an axe scan (WCAG 2.0, 2.1 and 2.2 AA rules) and checks for horizontal scroll, headings, titles, console errors and failed API calls. I looked at the screenshots by eye.
- SEO: title, description, canonical, robots, sitemap.xml, robots.txt, llms.txt and every internal link and `#anchor`.
- Code review: sign-in redirect, cookies, origin checks, rate limits, the proxy header, CSP and HSTS, checkout, entitlements, email wiring and the legal text against the site's claims.
- Question spot check: 16 random approved items across SAT, GRE, GMAT and CFA, solved again by hand.
- Gates: web typecheck, 91 unit tests, build, and 24 browser tests (23 pass; the 1 failure is a test-data issue, see C8).

## The short version

The site is in good technical shape:
- Zero axe violations across all 200 views.
- No sideways scrolling anywhere.
- One `h1` and full metadata on every public page.
- No broken internal links or anchors.
- Every re-solved answer key was right.
- CI on GitHub runs green again (main, 3 Dec 20:52 UTC).

Most of the 12 November blockers are fixed. Those were the Docker image shipping only SAT content, a missing CSP, the forwarded-IP trust, mock pacing and the set builder.

The real risks now are **promises the site makes that the live setup may not keep**: "checked by people", the paid AI tutor, "pay now", free flashcards and the UK cancellation right. Those need your decisions (section A).

## A. Needs your decision (ranked)

1. **"Checked by people" claims.**
   - What the pages say: /how-it-works says *"Every question and lesson is written for Examutor and checked by people before students see it"*. Its FAQ says *"reviewed by people before it reaches you"*. /courses/sat says the same.
   - What is really true:
     - Question approvals are recorded as method `delegated-ai-review-v1`, marked `provisional`, with the reviewer listed as "Atif (delegated, AI-verified)".
     - Every lesson, deck, plan and essay prompt is still draft. They show only because `EXAMUTOR_SERVE_UNREVIEWED_ITEMS` is on.
     - Students can see this: "draft" appears beside the plan names on Study plans, and "Draft prompt" appears on Essay practice.
   - Why it matters: a claim that is not literally true is a consumer-law risk (UK unfair commercial practices rules).
   - Options:
     - (a) You review and release the content.
     - (b) Reword now, for example: *"Every question is written for Examutor, and its answer is checked by independent reviews before release. Anything still in review is marked draft."*
   - **Recommend (b) now and (a) when you can.**

2. **The AI tutor add-on can be sold with no AI behind it.**
   - Checkout sells the AI tutor packages (USD 9 to 49) whatever `EXAMUTOR_AI_PROVIDER` is set to.
   - The default setting is `builtin`, which the config itself calls "no AI".
   - If the server still uses `builtin`, a buyer pays for the same built-in tutor everyone gets free.
   - **Recommend:** hide the AI tutor packages, on the public page and at checkout, until a real AI provider is switched on. This is a billing change, so it needs your OK.

3. **UK 14-day cancellation consent at checkout.** `docs/legal/CLAIMS-TO-VERIFY.md` already flags this.
   - There is no step where the buyer asks for access to start now and accepts that this ends their 14-day right to cancel.
   - Without that step, a UK or EU buyer can cancel within 14 days and get a full refund even after using the plan.
   - Stripe Managed Payments, as seller of record, may already cover this. Ask the lawyer.
   - If it does not, add one required tick box before "Pay". This is a billing change.

4. **"When can I pay? Now."** (FAQ on /packages)
   - The in-app Buy box hides itself when Stripe is not set up on the server.
   - Confirm the server's Stripe keys before deploying (the GO_LIVE Part 1 report shows this). Otherwise this FAQ answer is false.

5. **Flashcards are promised free, but SAT decks are hidden on the live settings.**
   - SAT decks only show with `EXAMUTOR_SHOW_DRAFT_DECKS` on.
   - Without it, an SAT student sees "No decks yet", and only "Your misses" works.
   - This is the same release decision as item 1.

6. **The Content-Security-Policy is report-only and has no report address.**
   - The plan was to "watch a week, then enforce". It cannot gather anything, because reports only appear in each visitor's own browser console.
   - **Recommend:** enforce it now. Nothing from another site loads today, and Stripe is a full-page redirect. Add Desmos when its key arrives. Or add a small report endpoint first.
   - This is a one-line change, but a wrong policy can break pages, so it is your call.
   - HSTS still lacks `includeSubDomains`.

## B. Fixed on the branch (low risk)

| # | What was wrong | Fix |
| --- | --- | --- |
| B1 | The giant "EXAMUTOR" footer wordmark was cut off at the right edge on every phone (441 px of text in a 358 px box) and on 1024 px laptops | The size now follows the screen width with a cap (`min(14.5vw, 11.5rem)`); measured to fit from 320 to 1920 px |
| B2 | No "Skip to content" link anywhere, and the signed-in app had **no `<main>` landmark** (screen-reader users could not jump to the content) | A skip link on every page; the app frame is now `<main id="main">`, and a running mock keeps its own single `<main>` |
| B3 | A bad or old mock link showed *"Check the form and try again."* on a blank screen with no way out | Now *"We could not find this mock exam…"* with a "Back to mock exams" link |
| B4 | Study plans: pressing "Start this plan" on a plan you do not own puts the error at the top of the page, off screen on a phone, so nothing seemed to happen | The page scrolls up to the message |
| B5 | The skill map's "– s" placeholder was read aloud as a dash and the letter s | Screen readers now hear "No timed answers yet" |
| B6 | /why-examutor said *"The tutor is an AI"*, but the free tutor is the built-in one | It now says the tutor is software: a built-in tutor for everyone, an optional AI tutor, and neither works during a mock |
| B7 | /courses/sat said *"a closed tab never steals … minutes"*, but the clock keeps running when the tab is closed (your rule) | Now: *"It keeps running if you close the tab"*, matching the Mock tab |
| B8 | /tools/financial-calculator was public and indexable but linked from nowhere, and missing from the sitemap and llms.txt | Linked under "Free" in the footer and listed in the sitemap, llms.txt and SITEMAP.md. Say if you would rather hide it until CFA launches |

Checks after the fixes: typecheck clean, 91 of 91 unit tests, the build passes, and 23 of 24 browser tests pass (the same single failure as on main, see C8). axe still finds zero issues.

## C. Smaller issues, not fixed (recommended order)

1. **Study plans page:** every plan shows "Start this plan", even plans the student does not hold. The server correctly refuses them. It would be clearer to mark the plan they own ("Included in your Sprint") and turn the others into "Get Prep" links to Packages. About an hour, web only.
2. **Study-day counts are off by one.**
   - Prep says "thirteen weeks, six days a week" (78 days) but shows "79 study days".
   - Mastery says "twenty-six weeks, five days a week" (130 days) but shows "131".
   - Most likely the test day is counted. Align the plan text or the numbers (content files).
3. **Essay practice (a GRE prompt) opens for an SAT-only student** at `/app/s/<id>/writing` when the address is typed in. Nothing links there for SAT, but the page should send SAT students back.
4. **Generic descriptions on no-index pages.** Sign-in, join, reset, verify, offline and the 404 page reuse the site description. This does not affect search, but a shared /join link previews generically.
5. **Mixed locale signals.** `og:locale` is `en_US` while the copy is British English ("practise") and the company is in the UK. Fine if the US is the main market; otherwise switch to `en_GB`.
6. **Reminder emails are not sent yet.** The study reminder and plan-ending emails are designed, but nothing sends them. When they are wired up, they need an unsubscribe link and a `List-Unsubscribe` header (UK PECR rules).
7. **Floating tutor button.** On phones it sits over the right edge of whatever scrolls under it, such as the Level picker on Practice. It does not block the page, but a little extra bottom space on form cards would help.
8. **One browser test depends on its data.** "Build a practice set by skill and level" fails whenever the full question bank is loaded, as the dev container does, because it expects few hard questions. It fails on main too. Give it its own test data.
9. **Open security advisory.** `npm audit` still reports the PostCSS advisory bundled in Next 15.5.28. The fix is the Next 16 upgrade, open since 12 November.

## Still open from earlier reviews (no change)

- Off-site backups and a restore drill.
- Error tracking and an uptime check.
- A real email provider on the server.
- ICO registration.
- Your written approval to release the draft lessons, decks and plans.
- Video transcripts.
- Hard-question depth for GRE and GMAT.

## What looked good (so it is not re-checked next time)

- **Accessibility:** clean on every audited view.
- **Focus and motion:** focus rings and reduced-motion support are present.
- **Forms:** labelled fields, a show-password toggle, a 15-character password minimum, and age and terms tick boxes on sign-up.
- **Sign-in redirect:** `?next=` only accepts `/app` paths, so it cannot send people to another site.
- **Session cookie:** `httponly`, `secure` and `samesite=lax`.
- **Requests:** origin checks on billing, and Caddy overwrites `X-Forwarded-For`.
- **Plans:** the server enforces who can start a plan (402 or 403).
- **SEO:** robots.txt, the sitemap, llms.txt and the canonical links agree with each other. Every footer and page anchor resolves.
- **Page weight:** first-load JS is 103 to 150 kB on every route. Fonts are self-hosted with `swap`. The home page is about 110 kB of HTML.
- **Question keys:** all spot-checked keys were correct. The checks covered SAT linear systems, inequality counting and mean, GRE circle area and median, GMAT critical reasoning and word problems, and CFA credit default swaps and family governance.


## D. Atif's decisions (3 December 2026, 21:20 UTC) and what was done

1. **"Checked by people" claims reworded.** The new wording is "developed from careful research into the real test and cross-examined by independent reviews before release" on /how-it-works, its FAQ, /courses/sat and llms.txt. While there, "answer keys ... never by AI" became "marking, timers and scores come from fixed, checked rules on our server, never from an AI", which is the accurate version: the keys were written with AI help, but no AI marks anything.
2. **Switching the AI tutor on.** The step-by-step guide was given in the thread. `docs/ai/AI_GATEWAY.md` now explains the `off` and `all` access values and the restart command.
3. **Refunds and the 14-day consent, done.**
   - Checkout has a required tick box: "Start my access straight away. I understand that once it starts I lose my 14-day right to cancel, and that a package more than 20% used cannot be refunded."
   - The server refuses a paid checkout without the tick. A code that covers the whole price needs none.
   - Each order keeps the version of the wording that was ticked (`start_now_terms = start-now-refund-v1`, migration 0028). It is also sent to Stripe in the order's metadata.
   - Terms are now version 1.1. 9.2 covers access starting now and losing the 14-day right. 9.3 is the refund rule, with "20% used" defined: 20% of the access period has passed, or 20% of what the package includes has been used (study-plan days or AI tutor replies), whichever comes first. Faulty-content remedies are kept.
   - The /packages FAQ answer was changed to match.
   - The lawyer should glance at 9.2 and 9.3.
4. **Stripe.** Left as is. When the new Stripe account comes, only the keys in `deploy/.env` change.
5. **Draft content released.**
   - 140 items were released by `scripts/review/release_content_2026_12_03.py`, method `owner-release-v1`. They are SAT 28 lessons, 3 plans, 5 decks and 30 tutor playbooks; GRE 19 lessons, 3 plans, 6 decks and 20 essay prompts; GMAT 16 lessons, 3 plans and 7 decks.
   - Each file now records the approver, the date and the method. The full lists are in `content/<exam>/review/release-2026-12-03.json`.
   - CFA (not live) and the 236 newest draft questions were not touched. The questions still go through the key check.
   - Flashcards now show without the private-test switch.
   - After this commit is deployed, `EXAMUTOR_SERVE_UNREVIEWED_ITEMS` can be set to `false` (see GO_LIVE Part 4).
6. **The security policy now blocks.**
   - The Content-Security-Policy is enforced instead of report-only.
   - Every public and app page, plus a practice answer and a lesson, was loaded in a browser with it on. Nothing was refused.
   - A browser test now checks this on every run.
   - Desmos is added to the policy automatically when its key is set at build time, and the calculator falls back to the built-in one if Desmos is blocked.
   - HSTS `includeSubDomains` is still not set. Add it only once you are sure no examutor.com subdomain needs plain http.

Screenshots from this audit are in `/mnt/project-files/audit/2026-12-03/`.
