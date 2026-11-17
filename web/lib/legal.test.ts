// The checked-in legal pages must match docs/legal (run `npm run legal`), and nothing internal
// may be published.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { test } from "node:test";
import { legalDoc, legalDocs } from "./legal.ts";
import { parse } from "../scripts/build-legal.mjs";

test("lib/legal.json is up to date with docs/legal", () => {
  execFileSync(process.execPath, ["scripts/build-legal.mjs", "--check"], { stdio: "inherit" });
});

test("the documents sign-up asks people to accept are published", () => {
  for (const slug of ["terms", "privacy", "cookies", "guardian-consent"]) assert.ok(legalDoc(slug), slug);
});

test("no reviewer notes, placeholders or repo paths reach the public pages", () => {
  const all = JSON.stringify(legalDocs);
  for (const bad of ["LAWYER", "DRAFT", "docs/", ".md"]) assert.ok(!all.includes(bad), `found ${bad}`);
  assert.throws(() => parse("# Terms\n\nSomething (**LAWYER**).", "x.md"));
  assert.throws(() => parse("# Terms\n\nWrite to [CONTACT EMAIL].", "x.md"));
});

test("links between documents point at published pages", () => {
  const hrefs = legalDocs.flatMap((d) => JSON.stringify(d.blocks).match(/"href":"[^"]+"/g) ?? []);
  for (const h of hrefs) {
    const href = h.slice(8, -1);
    if (href.startsWith("/legal/")) assert.ok(legalDoc(href.slice(7)), href);
    else assert.match(href, /^(https:|mailto:)/);
  }
});
