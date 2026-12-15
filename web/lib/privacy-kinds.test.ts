// Run with `npm test`.
import assert from "node:assert/strict";
import { test } from "node:test";
import { camelKey, heldByKind } from "./privacy-kinds.ts";

test("heldByKind groups tables into kinds a parent recognises", () => {
  assert.deepEqual(
    heldByKind({ schools_pupils: 1, learning_loop_answers: 30, learner_intelligence_mastery: 2, files_objects: 1, x_y: 2 }),
    { school: 1, learning: 32, files: 1, other: 2 },
  );
});

test("camelKey turns API values into catalogue keys", () => {
  assert.equal(camelKey("school_leader"), "schoolLeader");
  assert.equal(camelKey("ok"), "ok");
});
