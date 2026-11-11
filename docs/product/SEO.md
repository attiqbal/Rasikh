# Search engines and AI agents (SEO and agentic search)

Added 2026-11-05 with the short home page. Everything here is in `web/lib/site.ts` (tested in
`web/lib/site.test.ts`) unless a file is named.

## What crawlers and agents get

| What | Where | Notes |
| --- | --- | --- |
| Title, description, canonical link, Open Graph and Twitter card per page | `pageMeta()` in `lib/site.ts`, used by each public page | Titles read "Page \| Examutor"; the home page has its own full title |
| Share image | `web/app/opengraph-image.tsx` | 1200x630, built at build time, nothing fetched |
| `robots.txt` | `web/app/robots.ts` | Public pages open to every crawler, AI agents included; `/app/`, `/api/`, `/consent/`, `/reset-password`, `/verify-email`, `/sign-in`, `/videos/` disallowed |
| `sitemap.xml` | `web/app/sitemap.ts` | From `PUBLIC_PAGES`; live courses are added from the catalogue |
| `llms.txt` | `web/app/llms.txt/route.ts` | Markdown map for AI agents (llmstxt.org): what Examutor is, every public page, the course outline and learning path, what is free and what a plan adds, the FAQ, the disclaimer. Built from the same catalogue as the pages, so numbers agree |
| Structured data (JSON-LD) | `components/json-ld.tsx` | Home: EducationalOrganization + WebSite. `/courses/sat`: Course (provider Examutor, free to start, disclaimer in the description). `/how-it-works` and `/packages`: FAQPage, from the questions shown on that page |
| No-index | `NO_INDEX` | The signed-in app (`app/app/layout.tsx`), sign-in, reset password, verify email, guardian consent |

Pages are server-rendered with real text and one `h1` each, so agents that do not run JavaScript
read the same content people do. The home page is now fully static (it no longer fetches prices).

## Rules

- No ratings, reviews, awards or score-gain claims in markup or copy until they are real (the
  test fails on `aggregateRating`/`review` keys). CLAUDE.md invariant 9.
- Never name the College Board as provider or partner; the disclaimer stays in `llms.txt` and in
  the Course description.
- FAQ markup only for questions actually shown on that page.
- `EXAMUTOR_SITE_URL` changes the address used in canonical links, the sitemap and `llms.txt`
  (default `https://examutor.com`). It is read at build time.

## At launch

The password lock is removed in `deploy/Caddyfile` (Atif, 2026-11-11), and the `noindex` header now
applies only to `/app/*` and `/api/*`. It goes live at the next deploy (needs Atif's go-ahead). Note
`/videos/*` is now open too; lesson videos were behind the lock before.

1. Check `https://examutor.com/robots.txt`, `/sitemap.xml` and `/llms.txt` answer 200 without a
   password.
2. Add the domain to Google Search Console and Bing Webmaster Tools (DNS TXT record on Cloudflare)
   and submit the sitemap. Bing also feeds several AI assistants' search.
3. Test a page with Google's Rich Results Test and a share preview (any chat app).

Before launch, also: legal review of the public copy (see the open items), and a real logo file
for the Organization `logo` property.
