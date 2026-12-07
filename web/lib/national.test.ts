import assert from "node:assert/strict";
import { test } from "node:test";
import { clamp01, labelOf, pct, points, range } from "./national.ts";

test("shares read as whole percentages and hidden figures as a dash", () => {
  assert.equal(pct(0.624), "62%");
  assert.equal(pct(null), "–");
  assert.equal(range(0.551, 0.683), "55–68%");
  assert.equal(range(null, 0.5), "");
});

test("changes carry their sign in points", () => {
  assert.equal(points(0.041), "+4");
  assert.equal(points(-0.03), "−3");
  assert.equal(points(0.001), "±0");
  assert.equal(points(null), "–");
});

test("labels follow the page's language and fall back to English, then the value", () => {
  const f = { label: { en: "Doha", ar: "الدوحة" }, value: "r1" };
  assert.equal(labelOf(f, "ar"), "الدوحة");
  assert.equal(labelOf({ label: { en: "Doha", ar: "" }, value: "r1" }, "ar"), "Doha");
  assert.equal(labelOf({ label: null, value: "british" }, "en"), "british");
  assert.equal(clamp01(1.2), 1);
});
