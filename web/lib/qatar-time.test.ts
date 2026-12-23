import assert from "node:assert/strict";
import { test } from "node:test";
import { qatarParts, qatarTime } from "./qatar-time.ts";

test("school times are Qatar times wherever the teacher's device is", () => {
  assert.equal(qatarTime("2027-01-12", "09:30").toISOString(), "2027-01-12T06:30:00.000Z");
  assert.deepEqual(qatarParts("2027-01-12T21:15:00Z"), { date: "2027-01-13", time: "00:15" });
});
