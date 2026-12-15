import { test } from "node:test";
import assert from "node:assert/strict";
import { dohaTime, dohaWeekday, lessonsToday } from "./b1-today.ts";
import type { Lesson } from "./timetable.ts";

const subject = { id: "s", code: "ar", name: "Arabic", name_ar: "اللغة العربية", standards_subject: null, archived: false };
const lesson = (id: string, weekday: number, seq: number, week: Lesson["week"] = "all"): Lesson => ({
  id, period_id: "p", weekday, seq, label: `P${seq}`, starts_at: `0${7 + seq}:00:00`, ends_at: `0${7 + seq}:45:00`,
  week, room: null, class_id: "c", class_name: "2A", allocation_id: "a", subject,
});

test("Doha weekday and time: late UTC Saturday is already Sunday in Doha", () => {
  const now = new Date("2026-12-12T22:30:00Z"); // Sunday 01:30 in Doha
  assert.equal(dohaWeekday(now), 7);
  assert.equal(dohaTime(now, "08:00"), "2026-12-13T05:00:00.000Z");
});

test("only today's lessons, in period order, with the week shown on A/B lessons", () => {
  const now = new Date("2026-12-14T06:00:00Z"); // Monday in Doha
  const items = lessonsToday([lesson("x", 1, 2, "B"), lesson("y", 1, 1), lesson("z", 2, 1)], now, "ar", "/app/timetable");
  assert.deepEqual(items.map((i) => i.id), ["b1.y", "b1.x"]);
  assert.equal(items[0].titleKey, "b1.today.lesson");
  assert.equal(items[0].titleVars?.subject, "اللغة العربية");
  assert.equal(items[1].titleKey, "b1.today.lessonWeek");
  assert.equal(items[0].startsAt, "2026-12-14T05:00:00.000Z");
  assert.equal(items[0].kind, "lesson");
});
