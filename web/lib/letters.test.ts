// Letter formation guidance (KG-3): kind, on the device, never a mark.
import { test } from "node:test";
import assert from "node:assert/strict";
import { dilate, feedback, LETTERS, letterByCode, resample, type Mask } from "./letters.ts";

// A vertical bar in a 20x20 grid, like the letter alif.
const bar: Mask = { w: 20, h: 20, on: Array.from({ length: 400 }, (_, i) => i % 20 === 10 && i >= 40 && i < 360) };

test("the alphabet: 28 Arabic letters and 26 English, with codes the server accepts", () => {
  assert.equal(LETTERS.filter((l) => l.lang === "ar").length, 28);
  assert.equal(LETTERS.filter((l) => l.lang === "en").length, 26);
  for (const l of LETTERS) assert.match(l.code, /^(ar-(0[1-9]|1\d|2[0-8])|en-[a-z])$/);
  assert.deepEqual(letterByCode("ar-02")?.dots, { n: 1, where: "below" });
  assert.equal(letterByCode("ar-28")?.glyph, "ي");
});

test("tracing the letter well is praised; wandering off or stopping early gets a nudge", () => {
  const along = resample([{ x: 10, y: 2 }, { x: 10, y: 17 }], 0.5);
  assert.equal(feedback(bar, along).say, "lovely");
  const half = resample([{ x: 10, y: 2 }, { x: 10, y: 5 }], 0.5);
  assert.equal(feedback(bar, half).say, "keepGoing");
  const off = resample([{ x: 1, y: 1 }, { x: 4, y: 18 }], 0.5);
  assert.equal(feedback(bar, off).say, "stayOn");
  assert.equal(feedback(bar, []).say, "start");
  const wobbly = resample([{ x: 9, y: 2 }, { x: 11, y: 10 }, { x: 9, y: 17 }], 0.5);
  assert.equal(feedback(bar, wobbly).say, "lovely"); // a young child's line is not straight
});

test("dilate grows the shape by the tolerance", () => {
  const d = dilate(bar, 1);
  assert.ok(d.on[5 * 20 + 9] && d.on[5 * 20 + 11] && !d.on[5 * 20 + 8]);
});
