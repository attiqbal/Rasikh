# SEO keyword plan and blog rules (2026-12-03)

Written with the blog build. **No search-volume numbers appear here.** The Google Ads Keyword
Planner connection in Supermetrics has no account attached, so volumes were not available and none
are invented. Rank candidates by intent match and by how much of the page we can make better than
what already ranks. Once Search Console is connected (see SEO.md, "At launch") its Queries report
replaces guesswork: impressions with no click are the next posts to improve.

## How pages map to keywords

One primary theme per URL; the others are variants that the same page may rank for. No two URLs
chase the same theme (cannibalisation).

### SAT (the biggest audience)

| Primary theme | Variants it should also serve | URL | Intent | Status |
| --- | --- | --- | --- | --- |
| Digital SAT prep course | digital sat practice test, sat practice questions, sat mock exam | `/courses/sat` | Commercial | Live |
| Digital SAT format | how long is the digital sat, how many questions on the sat, sat sections | `/blog/digital-sat-format` | Informational | Live |
| SAT time per question | sat pacing, how long per question sat | `/blog/sat-time-per-question` | Informational | Live |
| SAT score explained | how is the sat scored, sat 1600 scale, sat section scores | `/blog/sat-score-explained` | Informational | Live |
| Target SAT score | what sat score do i need, good sat score | `/blog/choosing-a-target-sat-score` | Informational | Live |
| SAT grammar | sat reading and writing tips, comma splice sat | `/blog/sat-reading-writing-mistakes` | Informational | Live |
| SAT math mistakes | sat math tips, common sat math errors | `/blog/sat-math-mistakes` | Informational | Live |
| SAT study plan | sat study schedule, how to study for the sat in 2 months | `/blog/sat-study-plan-8-weeks` | Informational | Live |

### GRE, GMAT, CFA, parents, general

| Primary theme | URL | Status |
| --- | --- | --- |
| GRE prep course | `/courses/gre` | Live |
| GRE format, timing, scores | `/blog/gre-format-and-timing` | Live |
| GRE quant topics | `/blog/gre-quant-whats-tested` | Live |
| GMAT Focus prep course | `/courses/gmat` | Live |
| GMAT Focus format and section order | `/blog/gmat-focus-format` | Live |
| GMAT Data Insights question types | `/blog/gmat-data-insights-question-types` | Live |
| GRE vs GMAT | `/blog/gre-or-gmat` | Live (fair comparison, no rival named) |
| CFA Level I basics | `/blog/cfa-level-1-at-a-glance` | Live; no CFA course yet, so it leads to the free calculator |
| Financial calculator (CFA, finance students) | `/tools/financial-calculator` | Live; WebApplication schema added |
| Parents | `/blog/parents-guide-to-test-prep`, `/packages`, `/how-it-works` | Live |
| Study method | `/blog/learn-from-your-mistakes` | Live |

## Next posts (not written; each needs the same fact check before it ships)

1. SAT Reading and Writing: transitions and "best achieves the goal" questions (Expression of Ideas).
2. SAT Math: systems of equations and quadratics, with calculator-checking tricks.
3. GRE: text completion and sentence equivalence method; a vocabulary-in-context routine.
4. GRE Analytical Writing: how to plan a 30-minute Issue essay.
5. GMAT Data Sufficiency walkthrough (the most searched GMAT-specific skill; original examples only).
6. GMAT Verbal: critical reasoning argument parts.
7. Test-day checklists per exam (documents, device, breaks), once each is checked against the owner's current page.
8. CFA Level I: ethics and the calculator keystrokes that save time (after the CFA course exists).
9. Parent guides per country when we know where the audience is (Search Console will say).

## Rules every post follows (also enforced in `web/lib/blog.test.ts`)

- Original text and examples. No copied exam content, no official question text.
- Exam facts only from the owner's public page (listed in `sources`) or arithmetic on it; any number
  we compute (seconds per question) is labelled as our own arithmetic.
- No score promises, no "raise your score by N", no invented statistics, no ratings or reviews, no
  testimonials, no rival named.
- Practice and mock scores are always called estimates.
- The shared not-affiliated disclaimer is printed under every post.
- Author is the organisation, not an invented person. Add real bylines only when a real reviewer agrees.
- Change `updated` only when the content changes. Re-check each post's facts at least every six
  months and on any exam change; a stale fact on a prep site is worse than a missing page.

## Ahead-of-search (AI answers) readiness

- Each post opens with a "The short answer" box of three or four plain sentences: what assistants
  and featured snippets quote.
- Headings are questions or plain statements; tables hold the numbers; sources are linked.
- `/llms.txt` lists every guide with its first key point. Public pages are open to AI crawlers.
- BlogPosting, BreadcrumbList, Course, WebApplication, FAQPage and Organization data are in the HTML.
- Honest limit: nothing here guarantees a ranking or a citation.

## Off-site and slow-burn (needs Atif or a real person)

- Search Console and Bing Webmaster verification, sitemap submission.
- A real founder or reviewer byline per post is a strong trust signal; add one only if true.
- Links earned from schools, teachers and student communities; not bought, not swapped.
- A Google Business-style profile is not relevant (no physical location). A YouTube channel
  (decision pending since 2026-10-31) would feed the same topics from the existing videos.
