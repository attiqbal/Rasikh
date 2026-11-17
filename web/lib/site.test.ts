// What crawlers and AI agents read must match the site and keep to CLAUDE.md invariant 9.
import assert from "node:assert/strict";
import { test } from "node:test";
import { liveExams } from "./catalogue.ts";
import { FAQS, PRIVATE_PATHS, PUBLIC_PAGES, SITE_URL, abs, courseJsonLd, faqJsonLd, jsonLdString, llmsTxt, siteJsonLd } from "./site.ts";

test("every live course is a public page, and no public page is private", () => {
  const paths = PUBLIC_PAGES.map((p) => p.path);
  assert.equal(new Set(paths).size, paths.length);
  for (const e of liveExams) assert.ok(paths.includes(`/courses/${e.id}`));
  for (const p of paths) assert.ok(!PRIVATE_PATHS.some((x) => p.startsWith(x)), `${p} is listed as private`);
  for (const x of ["/app/", "/api/", "/consent/"]) assert.ok(PRIVATE_PATHS.includes(x));
});

test("absolute links use the site address", () => {
  assert.equal(abs("/"), `${SITE_URL}/`);
  assert.equal(abs("/packages"), `${SITE_URL}/packages`);
  assert.ok(!SITE_URL.endsWith("/"));
});

test("structured data makes no ratings, reviews or official claims", () => {
  const all = [siteJsonLd(), courseJsonLd("sat"), faqJsonLd(FAQS)].map((d) => JSON.stringify(d)).join("\n");
  for (const key of ['"aggregateRating"', '"review"', '"reviews"', '"award"']) assert.ok(!all.includes(key), `found ${key}`);
  assert.ok(!/official (sat )?score(?!s\b)|official scores(?! )/i.test(all.replace(/not official scores/gi, "")), "official score claim");
  const course = courseJsonLd("sat");
  assert.equal((course.provider as { name: string }).name, "Examutor");
  assert.match(String(course.description), /not affiliated/);
  assert.throws(() => courseJsonLd("nope"));
});

test("JSON-LD cannot close its script tag early", () => {
  assert.ok(!jsonLdString({ a: "</script><b>" }).includes("</"));
});

test("llms.txt lists every public page, the disclaimer and the FAQ", () => {
  const txt = llmsTxt();
  assert.ok(txt.startsWith("# Examutor\n\n> "));
  for (const p of PUBLIC_PAGES) assert.ok(txt.includes(`](${abs(p.path)})`), p.path);
  assert.match(txt, /None of them is affiliated with or endorses Examutor/);
  assert.match(txt, /not official scores/);
  for (const f of FAQS) assert.ok(txt.includes(`### ${f.q}`));
  assert.ok(!/\/app\/s\//.test(txt));
});
