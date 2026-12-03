import assert from "node:assert/strict";
import { test } from "node:test";
import { SPEEDS, parseSpeed } from "./video-speed.ts";

test("parseSpeed accepts only offered speeds", () => {
  for (const s of SPEEDS) assert.equal(parseSpeed(String(s)), s);
  assert.equal(parseSpeed(null), 1);
  assert.equal(parseSpeed("9"), 1);
  assert.equal(parseSpeed("abc"), 1);
  assert.equal(parseSpeed(undefined), 1);
});
