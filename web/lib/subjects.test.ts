import assert from "node:assert/strict";
import { test } from "node:test";
import { mostTaught } from "./subjects.ts";

test("a teacher's screens open on the subject they teach most", () => {
  assert.equal(mostTaught(["science", "maths", "maths", "assembly", "assembly", "assembly"]), "maths");
  assert.equal(mostTaught(["assembly"]), null);
  assert.equal(mostTaught([]), null);
});
