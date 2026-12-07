import assert from "node:assert/strict";
import { test } from "node:test";
import { LEVEL_OPTIONS, levelNote, levelTag, levelNoteKey } from "./practice-level.ts";

test("the builder offers any level plus the three the server knows", () => {
  assert.deepEqual(LEVEL_OPTIONS.map((o) => o.value), ["", "easy", "medium", "hard"]);
});

test("a set says so only when its level ran short", () => {
  assert.equal(levelNote(undefined, 10), null);
  assert.equal(levelNote({ count: 10 }, 10), null);
  assert.equal(levelNote({ level: "hard", in_level: 10 }, 10), null);
  assert.match(levelNote({ level: "hard", in_level: 4 }, 10)!, /^Only 4 harder questions were left/);
  assert.match(levelNote({ level: "easy", in_level: 1 }, 10)!, /^Only 1 easier question was left/);
  assert.match(levelNote({ level: "medium", in_level: 0 }, 5)!, /^There are no medium questions left/);
  assert.equal(levelNote({ level: "expert", in_level: 0 }, 5), null);
});

test("the level names a set", () => {
  assert.equal(levelTag({ level: "hard" }), "Harder");
  assert.equal(levelTag({ level: "easy" }), "Easier");
  assert.equal(levelTag({}), "");
});

test("the level note key picks the same case as the English note", () => {
  assert.deepEqual(levelNoteKey({ level: "hard", in_level: 0 }, 10), { key: "none", level: "hard", n: 0 });
  assert.deepEqual(levelNoteKey({ level: "easy", in_level: 1 }, 10), { key: "one", level: "easy", n: 1 });
  assert.deepEqual(levelNoteKey({ level: "medium", in_level: 4 }, 10), { key: "some", level: "medium", n: 4 });
  assert.equal(levelNoteKey({ level: "medium", in_level: 10 }, 10), null);
});
