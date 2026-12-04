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
| Study guides (blog) | `web/app/blog/`, posts in `web/lib/blog-posts/`, registry `web/lib/blog-data.ts`, rules in `web/lib/blog.ts` | 15 original posts (2026-12-03). Each has a key-points box, sources, related guides and the disclaimer; `BlogPosting` + `BreadcrumbList` data; its own share card (`[slug]/opengraph-image.tsx`); RSS at `/blog/feed.xml`. Checked by `lib/blog.test.ts` (lengths, links, banned claims, facts vs blueprints). Plan: `SEO_KEYWORD_PLAN.md` |
| Breadcrumbs | `breadcrumbJsonLd()` | On posts, the blog index, course pages and the calculator |
| Other schema | `calculatorJsonLd()`, Organization `legalName`/`logo`/`contactPoint` | Calculator is a free WebApplication, no ratings |
| No-index | `NO_INDEX` | The signed-in app (`app/app/layout.tsx`), sign-in, reset password, verify email, guardian consent |

Pages are server-rendered with real text and one `h1` each, so agents that do not run JavaScript
read the same content people do. The home page is now fully static (it no longer fetches prices).

## Added 2026-12-03 (branch only)

- Blog and keyword plan (above, and `SEO_KEYWORD_PLAN.md`); footer link and "Study guides" bands on the courses pages.
- `sitemap.xml` carries `lastmod` for posts only (we do not track the other pages' dates, so none is claimed). The calculator and blog are in it.
- `/plans` now redirects permanently (308) to `/packages`.
- Root metadata allows large image previews and long snippets for Google.
- Home title and several page titles were rewritten to lead with the keyword and stay under about 60 characters; descriptions under 160.
- Organization data gains the legal name, the 512px logo and the support contact.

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
4. After indexing starts: in Search Console check Pages (indexed vs not), Sitemaps (read OK), and
   request indexing for the home page, `/courses/sat` and the first posts. Add the same site in Bing
   Webmaster Tools (it can import from Search Console).
5. Check `https://examutor.com/blog/feed.xml` loads and `www.examutor.com` redirects to the bare
   domain (add a redirect in Cloudflare or Caddy if it does not; two live hostnames split ranking).
6. In Cloudflare keep the A record DNS-only (as now) or, if proxied later, leave `/sitemap.xml`
   and `/robots.txt` uncached for a day after changes.

Before launch, also: legal review of the public copy (see the open items), and a real logo file
for the Organization `logo` property.
