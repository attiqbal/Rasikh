import assert from "node:assert/strict";
import { test } from "node:test";
import { sectionName } from "./sections.ts";

test("CFA session codes read as names, not raw ids", () => {
  assert.equal(sectionName("session_1"), "Session 1");
  assert.equal(sectionName("session_2"), "Session 2");
  assert.equal(sectionName("verbal_reasoning"), "Verbal Reasoning");
});
