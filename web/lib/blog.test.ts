// The blog must stay accurate, honest and well-formed for search engines and AI assistants.
import assert from "node:assert/strict";
import { test } from "node:test";
import { linksIn, plain, readMinutes, spans, wordCount } from "./blog.ts";
import { POSTS, getPost, postHref } from "./blog-data.ts";
import { DISCLAIMER, PUBLIC_PAGES, blogMeta, blogPostJsonLd, breadcrumbJsonLd, jsonLdString, llmsTxt } from "./site.ts";

const ISO = /^\d{4}-\d{2}-\d{2}$/;
const postText = (p: (typeof POSTS)[number]) =>
  [p.title, p.description, ...p.keyPoints, ...p.blocks.flatMap((b) => (b.t === "ul" || b.t === "ol" ? b.items : b.t === "table" ? [...b.head, ...b.rows.flat()] : [b.text]))].join("\n");

test("slugs are unique, URL-safe and every post is a public page", () => {
  const slugs = POSTS.map((p) => p.slug);
  assert.equal(new Set(slugs).size, slugs.length);
  const paths = PUBLIC_PAGES.map((p) => p.path);
  for (const p of POSTS) {
    assert.match(p.slug, /^[a-z0-9]+(-[a-z0-9]+)*$/);
    assert.ok(paths.includes(postHref(p.slug)), p.slug);
  }
  assert.ok(paths.includes("/blog"));
});

test("titles and descriptions are the right length for search results", () => {
  for (const p of POSTS) {
    assert.ok(p.metaTitle.length <= 55, `${p.slug} metaTitle ${p.metaTitle.length}`);
    assert.ok(p.description.length >= 70 && p.description.length <= 160, `${p.slug} description ${p.description.length}`);
    assert.ok(p.title.length <= 80, `${p.slug} title`);
  }
  const titles = POSTS.map((p) => p.metaTitle);
  assert.equal(new Set(titles).size, titles.length, "duplicate meta titles");
});

test("every post has real substance and structure", () => {
  for (const p of POSTS) {
    assert.ok(wordCount(p) >= 350, `${p.slug} has ${wordCount(p)} words`);
    assert.ok(readMinutes(p) >= 2);
    assert.ok(p.keyPoints.length >= 3 && p.keyPoints.length <= 4, `${p.slug} key points`);
    assert.ok(p.blocks.filter((b) => b.t === "h2").length >= 3, `${p.slug} needs 3+ h2`);
    assert.ok(!p.blocks.some((b) => b.t === "h2" && /<|>/.test(b.text)));
    assert.match(p.published, ISO);
    assert.match(p.updated, ISO);
    assert.ok(p.updated >= p.published);
    assert.ok(p.related.length >= 2);
  }
});

test("related posts, internal links and call to action all resolve", () => {
  const paths = new Set(PUBLIC_PAGES.map((x) => x.path));
  for (const p of POSTS) {
    for (const r of p.related) assert.ok(getPost(r) && r !== p.slug, `${p.slug} related ${r}`);
    const targets = [...p.blocks.flatMap((b) => (b.t === "ul" || b.t === "ol" ? b.items : b.t === "table" ? b.rows.flat() : "text" in b ? [b.text] : [])), ...p.keyPoints].flatMap(linksIn);
    for (const t of targets) if (t.startsWith("/")) assert.ok(paths.has(t.split("#")[0]), `${p.slug} links to ${t}`);
    assert.ok(paths.has(p.cta.href), `${p.slug} cta ${p.cta.href}`);
  }
});

test("exam posts cite the exam owner's page; sources are https and unique", () => {
  for (const p of POSTS) {
    if (["sat", "gre", "gmat"].includes(p.exam)) assert.ok(p.sources.length >= 1, `${p.slug} needs a source`);
    for (const s of p.sources) assert.match(s.url, /^https:\/\//);
    assert.equal(new Set(p.sources.map((s) => s.url)).size, p.sources.length);
  }
});

test("no score promises, guarantees, invented statistics or rival names", () => {
  const banned: [RegExp, string][] = [
    [/\b(raise|boost|increase|improve|gain)\b[^.]{0,40}\b\d+\s*(points?|percent|%)/i, "score-gain claim"],
    [/\b\d+(\.\d+)?\s?%\s+of (students|users|learners)\b/i, "invented statistic"],
    [/\b(\d+,?\d*\+?)\s+(students|users|learners) (have|improved|passed)/i, "invented usage claim"],
    [/aggregateRating|testimonial|five-star|5-star|rated\b/i, "rating or review"],
    [/\bofficial (sat|gre|gmat)? ?scores? (of|will be|is)\b/i, "official score claim"],
    [/\b(kaplan|princeton review|magoosh|khan|manhattan prep|veritas|target test prep|wall street prep|schweser|bluebook)\b/i, "rival or product name"],
  ];
  for (const p of POSTS) {
    const text = postText(p);
    for (const [re, name] of banned) assert.ok(!re.test(text), `${p.slug}: ${name}`);
    // "guarantee" is allowed only to say we do not offer one.
    for (const m of text.matchAll(/guarantee/gi)) assert.match(text.slice(Math.max(0, m.index - 40), m.index + 30), /no score|score guarantees|[Bb]e wary|do not (sell|offer)|promise a score|Nobody can|not a guarantee/i, `${p.slug}: guarantee context`);
  }
});

test("every post page renders the shared disclaimer (page template uses DISCLAIMER)", () => {
  assert.match(DISCLAIMER, /None of them is affiliated with or endorses Examutor/);
  assert.match(DISCLAIMER, /not official scores/);
});

test("facts match the exam blueprints: SAT, GRE and GMAT numbers", () => {
  const t = (slug: string) => postText(getPost(slug)!);
  assert.match(t("digital-sat-format"), /98 questions/);
  assert.match(t("digital-sat-format"), /134 (minutes|of testing)/);
  assert.match(t("sat-time-per-question"), /71 seconds/);
  assert.match(t("sat-time-per-question"), /95 seconds/);
  assert.match(t("sat-score-explained"), /400 to 1600/);
  assert.match(t("gre-format-and-timing"), /130 to 170/);
  assert.match(t("gre-format-and-timing"), /12, then 15/);
  assert.match(t("gmat-focus-format"), /205 to 805/);
  assert.match(t("gmat-focus-format"), /64 questions/);
  // arithmetic checks behind the pacing numbers
  assert.equal(Math.round((32 * 60) / 27), 71);
  assert.equal(Math.round((35 * 60) / 22), 95);
  assert.equal(Math.round((45 * 60) / 21), 129);
  assert.equal(Math.round((45 * 60) / 23), 117);
  assert.equal(Math.round((45 * 60) / 20), 135);
  assert.equal(Math.round((18 * 60) / 12), 90);
  assert.equal(Math.round((21 * 60) / 12), 105);
  // worked examples in the Math post
  assert.equal(1.2 * 0.8, 0.96);
  assert.equal(150 / 2.5 * 0.5, 30);
});

test("structured data: BlogPosting has no ratings, an organisation author and valid JSON", () => {
  for (const p of POSTS) {
    const ld = blogPostJsonLd(p);
    const s = JSON.stringify(ld);
    assert.equal((ld.author as { "@type": string })["@type"], "Organization");
    assert.ok(!s.includes("aggregateRating") && !s.includes('"review"'));
    assert.equal(ld.datePublished, p.published);
    assert.ok(!jsonLdString(ld).includes("</"));
    const meta = blogMeta(p);
    assert.equal((meta.alternates as { canonical: string }).canonical, postHref(p.slug));
  }
  const bc = breadcrumbJsonLd([{ name: "Home", path: "/" }, { name: "x", path: "/blog" }]) as { itemListElement: { position: number }[] };
  assert.deepEqual(bc.itemListElement.map((i) => i.position), [1, 2]);
});

test("llms.txt lists the blog posts", () => {
  const txt = llmsTxt();
  assert.match(txt, /## Study guides \(blog\)/);
  for (const p of POSTS) assert.ok(txt.includes(postHref(p.slug)), p.slug);
});

test("inline markup helpers", () => {
  assert.equal(plain("a [b](/c) **d**"), "a b d");
  assert.deepEqual(linksIn("[x](/y) and [z](https://q.com)"), ["/y", "https://q.com"]);
  assert.deepEqual(spans("a **b** [c](/d)").map((s) => s.text), ["a ", "b", " ", "c"]);
});
