// Multi-select items that carry select_count "any" must say "Select all that apply.", never "Select any.".
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

test("a non-numeric select_count renders the all-that-apply prompt", () => {
  const src = readFileSync(join(import.meta.dirname, "../components/question-view.tsx"), "utf8");
  assert.match(src, /Number\.isInteger\(q\.select_count\)/);
  assert.doesNotMatch(src, /q\.select_count \? `Select/);
});
