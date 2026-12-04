import assert from "node:assert/strict";
import { test } from "node:test";
import { correctAnswerText, correctParts } from "./answer-text.ts";
import type { Question } from "./api.ts";

const base = { stem: "x", section: "verbal_reasoning" } as unknown as Question;

test("a three-blank answer is shown as the words", () => {
  const q = { ...base, answer_type: "text_completion", blanks: [
    { options: ["vociferous", "tepid", "mute"] }, { options: ["tabled", "shelved", "aired"] }, { options: ["wary", "keen", "glad"] },
  ] } as Question;
  assert.equal(correctAnswerText(q, "A|B|A"), "vociferous, shelved, wary");
});

test("sentence equivalence shows both words, not B,C", () => {
  const q = { ...base, answer_type: "multi_select", options: ["A) brisk", "B) terse", "C) curt", "D) long"] } as Question;
  assert.equal(correctAnswerText(q, "B,C"), "terse, curt");
  assert.deepEqual(correctParts(q, "B,C"), ["B", "C"]);
});

test("two-part columns and yes/no statements", () => {
  const cols = { ...base, answer_type: "two_part_analysis", columns: ["First", "Second"], options: ["one", "two", "three"] } as Question;
  assert.equal(correctAnswerText(cols, "C|A"), "three, one");
  const yn = { ...base, answer_type: "table_analysis", statements: ["s1", "s2"] } as Question;
  assert.equal(correctAnswerText(yn, "Y|N"), "Yes, No");
});

test("a single choice keeps its letter", () => {
  const q = { ...base, answer_type: "multiple_choice", options: ["a", "b"] } as Question;
  assert.equal(correctAnswerText(q, "B"), "B");
  assert.equal(correctAnswerText(q, undefined), "");
});
