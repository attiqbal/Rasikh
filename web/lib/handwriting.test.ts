// Handwriting recognition suggests text; it never marks, and pupils' ink never leaves the device.
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  browserHandwritingAdapter, chooseAdapter, confirmTranscript, recogniseInk, type HandwritingAdapter, type Recognition,
} from "./handwriting.ts";
import { addStroke, eraseStrokes, newInkDocument } from "./ink.ts";

const fake = (id: string, onDevice: boolean, langs: string[], out: unknown[] = [{ text: "٣" }]): HandwritingAdapter => ({
  id, version: "1", onDevice,
  supports: async (lang) => langs.includes(lang),
  recognise: async (_s, req) => ({ adapterId: id, adapterVersion: "1", lang: req.lang, hint: req.hint, candidates: out as { text: string }[], status: "unconfirmed" }),
});

const doc = () => addStroke(
  newInkDocument({ id: "ink-1", width: 100, height: 100, dir: "rtl", lang: "ar" }),
  { id: "a", tool: "pen", colour: "ink", width: 2, input: "pen", start: 0, points: [{ x: 1, y: 1, p: 0.5, t: 0 }, { x: 5, y: 9, p: 0.5, t: 8 }] },
);

test("pupils only ever get on-device adapters", async () => {
  const cloud = fake("cloud", false, ["ar"]);
  const local = fake("local", true, ["ar"]);
  assert.equal(await chooseAdapter([cloud, local], "ar", "text", "pupil", true), local);
  assert.equal(await chooseAdapter([cloud], "ar", "text", "pupil", true), null);
  assert.equal(await chooseAdapter([cloud], "ar", "text", "staff"), null, "staff cloud needs an explicit setting");
  assert.equal(await chooseAdapter([cloud], "ar", "text", "staff", true), cloud);
  assert.equal(await chooseAdapter([local], "en", "text", "pupil"), null, "unsupported language: type instead");
});

test("a recognition carries candidates only, never a mark", async () => {
  const sneaky = fake("local", true, ["ar"], [{ text: "٣", correct: true, score: 1 }, { text: "  " }]);
  const r = await recogniseInk(sneaky, doc(), { lang: "ar", hint: "digits" });
  assert.deepEqual(r.candidates, [{ text: "٣" }]);
  assert.equal(r.status, "unconfirmed");
  assert.deepEqual(Object.keys(r).sort(), ["adapterId", "adapterVersion", "candidates", "hint", "lang", "status"]);
});

test("erased ink is not sent to recognition", async () => {
  let called = false;
  const a = { ...fake("local", true, ["ar"]), recognise: async () => { called = true; return {} as Recognition; } };
  const r = await recogniseInk(a, eraseStrokes(doc(), ["a"]), { lang: "ar", hint: "text" });
  assert.equal(called, false);
  assert.deepEqual(r.candidates, []);
});

test("confirmed transcripts record how the text was reached", async () => {
  const r = await recogniseInk(fake("local", true, ["ar"]), doc(), { lang: "ar", hint: "digits" });
  const at = new Date("2026-12-15T09:00:00Z");
  assert.equal(confirmTranscript({ inkId: "ink-1", recognition: r, finalText: " ٣ ", lang: "ar", confirmedBy: "pupil", now: at }).source, "recognised");
  const c = confirmTranscript({ inkId: "ink-1", recognition: r, finalText: "٨", lang: "ar", confirmedBy: "pupil", now: at });
  assert.equal(c.source, "corrected");
  assert.equal(c.adapterId, "local");
  const typed = confirmTranscript({ inkId: "ink-1", recognition: null, finalText: "8", lang: "en", confirmedBy: "teacher", now: at });
  assert.deepEqual([typed.source, typed.adapterId, typed.confirmedAt], ["typed", null, at.toISOString()]);
  assert.throws(() => confirmTranscript({ inkId: "x", recognition: r, finalText: "  ", lang: "ar", confirmedBy: "pupil" }));
});

test("browser adapter exists only where the on-device API does", async () => {
  assert.equal(browserHandwritingAdapter(undefined, undefined), null);
  assert.equal(browserHandwritingAdapter({}, class { addPoint() {} }), null);
  const added: unknown[] = [];
  let finished = false;
  const nav = {
    queryHandwritingRecognizer: async () => ({}),
    createHandwritingRecognizer: async () => ({
      startDrawing: () => ({ addStroke: (s: unknown) => added.push(s), getPrediction: async () => [{ text: "سلام" }], clear() {} }),
      finish: () => { finished = true; },
    }),
  };
  const a = browserHandwritingAdapter(nav, class { pts: unknown[] = []; addPoint(p: unknown) { this.pts.push(p); } });
  assert.ok(a?.onDevice);
  const r = await recogniseInk(a!, doc(), { lang: "ar", hint: "text" });
  assert.deepEqual(r.candidates, [{ text: "سلام" }]);
  assert.equal(added.length, 1);
  assert.ok(finished, "recognizer is released");
});
