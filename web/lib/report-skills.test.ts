import assert from "node:assert/strict";
import { test } from "node:test";
import type { Question } from "./api.ts";
import { rankSkills } from "./report-skills.ts";
import { reviewParts } from "./review-answers.ts";

test("a skill with one question never outranks one that lost more marks", () => {
  const { ranked, tooFew, toWork } = rankSkills({
    one: { correct: 0, scored: 1 },
    four: { correct: 4, scored: 8 },
    clean: { correct: 5, scored: 5 },
    three: { correct: 1, scored: 3 },
  });
  assert.deepEqual(ranked.map(([k]) => k), ["four", "three", "clean"]);
  assert.deepEqual(tooFew.map(([k]) => k), ["one"]);
  assert.deepEqual(toWork.map(([k]) => k), ["four", "three"]);
});

const q = (over: Partial<Question>) => ({ question_id: "x", stem: "s", section: "verbal_reasoning", ...over }) as Question;

test("a text completion review shows each blank's words with your pick and the key", () => {
  const parts = reviewParts(
    q({ answer_type: "text_completion", blanks: [{ options: ["calm", "tense", "brisk"] }, { options: ["rare", "common", "odd"] }] }),
    "B|A", "C|A",
  )!;
  assert.equal(parts.length, 2);
  assert.deepEqual(parts[0].options.map((o) => [o.code, o.yours, o.right]), [["A", false, false], ["B", true, false], ["C", false, true]]);
  assert.deepEqual(parts[1].options.map((o) => [o.yours, o.right]), [[true, true], [false, false], [false, false]]);
});

test("multiple choice, several choices and Yes/No statements are marked", () => {
  assert.deepEqual(
    reviewParts(q({ answer_type: "multiple_choice", options: ["a", "b"] }), "B", "A")![0].options.map((o) => [o.yours, o.right]),
    [[false, true], [true, false]],
  );
  assert.deepEqual(
    reviewParts(q({ answer_type: "multi_select", options: ["a", "b", "c"] }), "A,B", "A,C")![0].options.map((o) => [o.yours, o.right]),
    [[true, true], [true, false], [false, true]],
  );
  const t = reviewParts(q({ answer_type: "table_analysis", statements: ["s1", "s2"] }), "Y|N", "Y|Y")!;
  assert.deepEqual(t[1].options.map((o) => [o.code, o.yours, o.right]), [["Y", false, true], ["N", true, false]]);
  assert.equal(reviewParts(q({ answer_type: "numeric_entry" }), "4", "5"), null);
});
