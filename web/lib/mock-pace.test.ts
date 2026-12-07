import assert from "node:assert/strict";
import { test } from "node:test";
import type { MockTrendRow } from "./api.ts";
import { leave, startDwell, total } from "./dwell.ts";
import { deltaKey, deltaText, noArrowNote, noArrowNoteKey, paceAdvice, paceAdviceKey, span, trendDeltas, type SectionPace } from "./mock-pace.ts";

const pace = (over: Partial<SectionPace>): SectionPace => ({
  target_seconds: 71, questions: 54, timed: 54, median_seconds: 60,
  rushed_misses: 0, slow_misses: 0, slow_correct: 0, ...over,
});

test("span reads seconds as minutes and seconds", () => {
  assert.equal(span(45), "45 s");
  assert.equal(span(75), "1 min 15 s");
  assert.equal(span(120), "2 min");
  assert.equal(span(-3), "0 s");
});

test("advice names the biggest pacing problem first", () => {
  assert.equal(paceAdvice(pace({ timed: 0, median_seconds: null })), null);
  assert.match(paceAdvice(pace({ rushed_misses: 3, slow_misses: 2 }))!, /^3 misses came from answers given in a hurry/);
  assert.match(paceAdvice(pace({ rushed_misses: 1, slow_misses: 4 }))!, /^4 misses took far longer/);
  assert.match(paceAdvice(pace({ slow_misses: 1 }))!, /^1 miss took/);
  assert.match(paceAdvice(pace({ slow_correct: 2 }))!, /^2 right answers cost/);
  assert.match(paceAdvice(pace({ median_seconds: 90 }))!, /above what the test allows/);
  assert.match(paceAdvice(pace({}))!, /matched the test/);
});

test("trend deltas compare each mock with the one before", () => {
  const row = (percent: number | null) => ({ percent }) as MockTrendRow;
  assert.deepEqual(trendDeltas([row(50), row(62), row(62), row(null), row(70)]), [null, 12, 0, null, null]);
  assert.equal(deltaText(null), "");
  assert.equal(deltaText(0), "same as the mock before");
  assert.equal(deltaText(1), "up 1 percentage point");
  assert.equal(deltaText(-8), "down 8 percentage points");
});

test("trend arrows only compare mocks run the same way", () => {
  const row = (percent: number, over: Partial<MockTrendRow> = {}) => ({ percent, route: "easier/easier", ...over }) as MockTrendRow;
  // A student who improves is routed to the harder module: the percent may fall but is not compared.
  assert.deepEqual(trendDeltas([row(70), row(62, { route: "harder/harder" })]), [null, null]);
  assert.deepEqual(trendDeltas([row(50), row(62)]), [null, 12]);
  // An incomplete mock (a section left empty) is never compared, either way round.
  assert.deepEqual(trendDeltas([row(50), row(22, { incomplete: true }), row(60)]), [null, null, null]);
  // GMAT: raw counts depend on the band reached.
  const g = (percent: number, band: number) => ({ percent, route: null, band }) as MockTrendRow;
  assert.deepEqual(trendDeltas([g(50, 5), g(55, 5.2), g(40, 7)]), [null, 5, null]);
  assert.equal(noArrowNote(row(62, { route: "harder/harder" }), row(70)), "A different route from the mock before, so not compared");
  assert.equal(noArrowNote(row(22, { incomplete: true }), row(70)), "Not counted: a whole section was left empty");
  assert.equal(noArrowNote(row(62), undefined), "Your starting point");
});

test("dwell adds up every visit to a question", () => {
  const d = startDwell(1_000);
  assert.equal(total(d, 1, 4_000), 3_000);
  leave(d, 1, 4_000); // on to question 2
  assert.equal(total(d, 2, 9_000), 5_000);
  leave(d, 2, 9_000); // back to question 1
  assert.equal(total(d, 1, 10_000), 4_000);
  leave(d, 1, 10_000);
  leave(d, 2, 500); // a device clock that jumps back never takes time away
  assert.equal(total(d, 1, 500), 4_000);
  assert.equal(total(d, 2, 500), 5_000);
});

test("the advice key picks the same case as the English advice", () => {
  assert.equal(paceAdviceKey(pace({ timed: 0, median_seconds: null })), null);
  assert.deepEqual(paceAdviceKey(pace({ rushed_misses: 3, slow_misses: 2 })), { key: "rushed", n: 3 });
  assert.deepEqual(paceAdviceKey(pace({ rushed_misses: 0, slow_misses: 1 })), { key: "slowOne", n: 1 });
});

test("deltaKey and noArrowNoteKey match the English text", () => {
  const row = (percent: number, over: Partial<MockTrendRow> = {}) => ({ percent, route: "easier/easier", ...over }) as MockTrendRow;
  assert.deepEqual(deltaKey(0), { key: "same", n: 0 });
  assert.deepEqual(deltaKey(1), { key: "upOne", n: 1 });
  assert.deepEqual(deltaKey(-8), { key: "down", n: 8 });
  assert.equal(noArrowNoteKey(row(62, { route: "harder/harder" }), row(70)), "differentRoute");
  assert.equal(noArrowNoteKey(row(22, { incomplete: true }), row(70)), "notCounted");
  assert.equal(noArrowNoteKey(row(62), undefined), "start");
  assert.equal(noArrowNoteKey(row(62), row(70)), null);
});
