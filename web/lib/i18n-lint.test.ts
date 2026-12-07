// The i18n lint must catch what it claims to catch, and leave logical classes and code alone.
import assert from "node:assert/strict";
import { test } from "node:test";
import { lintSource } from "../scripts/lint-i18n.mjs";

test("flags physical direction classes, with variants", () => {
  for (const c of ["ml-2", "pr-4", "md:pl-3", "text-left", "focus:left-3", "-mr-1", "rounded-l-lg", "border-r"]) {
    assert.equal(lintSource(`<div className="${c}" />`, { text: false }).length, 1, c);
  }
});

test("allows logical classes and unrelated words", () => {
  for (const c of ["ms-2", "pe-4", "start-3", "text-start", "rounded-s-lg", "border-e", "flex-row", "overflow-x-auto"]) {
    assert.deepEqual(lintSource(`<div className="${c}" />`, { text: false }), [], c);
  }
});

test("flags raw JSX text but not expressions, numbers or ignored lines", () => {
  assert.equal(lintSource(`<p>Start practice</p>`, { physical: false }).length, 1);
  assert.equal(lintSource(`<p>ابدأ التدريب</p>`, { physical: false }).length, 1);
  assert.deepEqual(lintSource(`<p>{t("practice.start")}</p>`, { physical: false }), []);
  assert.deepEqual(lintSource(`<p>{count} / 10</p>`, { physical: false }), []);
  assert.deepEqual(lintSource(`<p>Brand</p> {/* i18n-lint-ignore */}`, { physical: false }), []);
});

test("leaves arrows, comparisons and JSX ternaries alone", () => {
  assert.deepEqual(lintSource(`const f = (): Promise<void> => go();\nconst g = () => Promise<number>;`, { physical: false }), []);
  assert.deepEqual(lintSource("{`${delta > 0 ? \"up\" : delta < 0 ? \"down\" : \"\"}`}", { physical: false }), []);
  assert.deepEqual(lintSource(`{a ? (\n  <b />\n) : ok ? (\n  <i />\n) : null}`, { physical: false }), []);
  assert.equal(lintSource(`<p>\n  Start practice\n</p>`, { physical: false }).length, 1);
});

test("leaves bare email addresses and URLs alone", () => {
  assert.deepEqual(lintSource(`<a href="mailto:help@example.com">help@example.com</a>`, { physical: false }), []);
  assert.deepEqual(lintSource(`<a href="https://example.com">https://example.com</a>`, { physical: false }), []);
  assert.equal(lintSource(`<p>Write to help@example.com</p>`, { physical: false }).length, 1);
});
