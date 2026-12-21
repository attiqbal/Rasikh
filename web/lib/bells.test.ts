// Item 29: a bell schedule per school day, and where a dragged lesson lands.
import assert from "node:assert/strict";
import { test } from "node:test";
import { bellsByDay, dropTarget, sameEveryDay, weekPeriods } from "./bells.ts";

const p = (weekday: number, seq: number, starts_at: string, ends_at: string, kind: "lesson" | "break" = "lesson") =>
  ({ id: `${weekday}-${seq}`, weekday, seq, label: String(seq), starts_at, ends_at, kind });

test("a shorter Thursday keeps its own bells", () => {
  const days = [7, 1, 2, 3, 4];
  const periods = [
    ...[7, 1, 2, 3].flatMap((d) => [p(d, 1, "07:30", "08:15"), p(d, 2, "08:15", "09:00")]),
    p(4, 1, "07:30", "08:05"), p(4, 2, "08:05", "08:40"),
  ];
  const by = bellsByDay(periods, days);
  assert.equal(sameEveryDay(by, days), false);
  assert.equal(by[4][1].ends_at, "08:40");
  const out = weekPeriods(by, days, false);
  assert.equal(out.length, 10);
  assert.deepEqual(out.filter((x) => x.weekday === 4).map((x) => x.ends_at), ["08:05", "08:40"]);
  // Choosing "same every day" saves the first day's bells on every day.
  assert.ok(weekPeriods(by, days, true).every((x) => x.ends_at !== "08:40"));
});

test("a day without periods starts from the first day, and an empty school gets one row", () => {
  const by = bellsByDay([p(7, 1, "07:30", "08:15")], [7, 1]);
  assert.deepEqual(by[1], by[7]);
  assert.ok(sameEveryDay(by, [7, 1]));
  assert.equal(bellsByDay([], [7])[7].length, 1);
});

test("a lesson only lands in another lesson period", () => {
  const periods = [p(7, 1, "07:30", "08:15"), p(7, 2, "08:15", "08:30", "break"), p(7, 3, "08:30", "09:15")];
  assert.equal(dropTarget(periods, "7-1", 7, 3), "7-3");
  assert.equal(dropTarget(periods, "7-1", 7, 2), null);
  assert.equal(dropTarget(periods, "7-1", 7, 1), null);
  assert.equal(dropTarget(periods, "7-1", 1, 1), null);
});
