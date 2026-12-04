import { plain } from "@/lib/blog";
import { POSTS, postHref } from "@/lib/blog-data";
import { SITE_NAME, abs } from "@/lib/site";

// RSS 2.0 feed of the study guides, for readers and for crawlers that follow feeds.
export const dynamic = "force-static";

const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const rfc822 = (iso: string) => new Date(`${iso}T00:00:00Z`).toUTCString();

export function GET() {
  const items = POSTS.map(
    (p) =>
      `<item><title>${esc(p.title)}</title><link>${abs(postHref(p.slug))}</link><guid isPermaLink="true">${abs(postHref(p.slug))}</guid><pubDate>${rfc822(p.published)}</pubDate><description>${esc(plain(p.description))}</description></item>`,
  ).join("");
  const xml = `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>${esc(SITE_NAME)} study guides</title><link>${abs("/blog")}</link><atom:link href="${abs("/blog/feed.xml")}" rel="self" type="application/rss+xml"/><description>Original guides to the Digital SAT, GRE, GMAT and CFA.</description><language>en</language>${items}</channel></rss>`;
  return new Response(xml, { headers: { "Content-Type": "application/rss+xml; charset=utf-8" } });
}
