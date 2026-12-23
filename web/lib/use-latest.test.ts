import { test } from "node:test";
import assert from "node:assert/strict";
import { latestOnly } from "./use-latest.ts";

test("an older answer that arrives late is dropped", async () => {
  const latest = latestOnly();
  const seen: string[] = [];
  let slow: (v: string) => void = () => {};
  void latest(new Promise<string>((r) => { slow = r; })).then((v) => seen.push(v));
  await latest(Promise.resolve("maths")).then((v) => seen.push(v));
  slow("arabic");
  await new Promise((r) => setTimeout(r, 0));
  assert.deepEqual(seen, ["maths"]);
});
