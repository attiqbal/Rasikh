// Rasikh B11 AI lab logic. Run with `npm test`.
import assert from "node:assert/strict";
import { test } from "node:test";
import { GRID, commonestMistake, evaluate, predict, rasterize, split, type Example, type Stroke } from "./ai-lab/sketch.ts";
import { generate, nextWords, seeded, tokenize, train } from "./ai-lab/ngram.ts";
import { accuracy, fire, learn } from "./ai-lab/perceptron.ts";

const line = (x0: number, y0: number, x1: number, y1: number, n = 10): Stroke =>
  Array.from({ length: n + 1 }, (_, i) => ({ x: x0 + ((x1 - x0) * i) / n, y: y0 + ((y1 - y0) * i) / n }));
const circle = (cx: number, cy: number, r: number): Stroke =>
  Array.from({ length: 33 }, (_, i) => ({ x: cx + r * Math.cos((i / 32) * 2 * Math.PI), y: cy + r * Math.sin((i / 32) * 2 * Math.PI) }));
const vertical = (s: number, off: number) => [line(off, off, off, off + s)];
const horizontal = (s: number, off: number) => [line(off, off, off + s, off)];

test("rasterize fills a fixed grid, ignores position and size, and handles empty ink", () => {
  assert.equal(rasterize([]).length, GRID * GRID);
  assert.ok(rasterize([]).every((v) => v === 0));
  const small = rasterize([circle(10, 10, 5)]);
  const big = rasterize([circle(300, 200, 80)]);
  const diff = small.reduce((d, v, i) => d + Math.abs(v - big[i]), 0);
  assert.ok(diff < 8, `same shape at different sizes should look alike (diff ${diff})`);
  assert.ok(small.every((v) => v >= 0 && v <= 1));
});

test("predict explains itself with the pupil's own nearest examples", () => {
  const examples: Example[] = [];
  for (let i = 0; i < 4; i++) {
    examples.push({ label: "circle", vector: rasterize([circle(50 + i * 7, 50, 20 + i * 5)]) });
    examples.push({ label: "line", vector: rasterize(vertical(40 + i * 10, i * 3)) });
  }
  const p = predict(examples, rasterize([circle(0, 0, 33)]));
  assert.equal(p.label, "circle");
  assert.equal(p.neighbours.length, 3);
  assert.ok(p.neighbours.every((n) => n.distance >= 0));
  assert.ok(p.confidence > 0.5 && p.confidence <= 1);
  assert.deepEqual(predict([], [0]), { label: null, confidence: 0, neighbours: [] });
});

test("split keeps every label in the test set, and evaluation counts mistakes", () => {
  const ex: Example[] = [];
  for (let i = 0; i < 8; i++) {
    ex.push({ label: "vertical", vector: rasterize(vertical(30 + i * 4, i)) });
    ex.push({ label: "horizontal", vector: rasterize(horizontal(30 + i * 4, i)) });
  }
  const { train: tr, test: te } = split(ex);
  assert.equal(te.length, 4);
  assert.deepEqual([...new Set(te.map((e) => e.label))].sort(), ["horizontal", "vertical"]);
  const ev = evaluate(tr, te, 3);
  assert.equal(ev.total, 4);
  assert.equal(ev.correct, 4);
  assert.equal(ev.outOfTen, 10);
  assert.equal(commonestMistake(ev), null);
  // Mislabel the training data: the model now mixes them up, and says which way.
  const wrong = tr.map((e) => ({ ...e, label: e.label === "vertical" ? "horizontal" : "vertical" }));
  const bad = evaluate(wrong, te, 3);
  assert.equal(bad.correct, 0);
  assert.ok(commonestMistake(bad));
});

test("tokenize handles Arabic: diacritics and Arabic punctuation", () => {
  assert.deepEqual(tokenize("ذَهَبَ الوَلَدُ إلى المدرسةِ، ثمّ عاد؟"), ["ذهب", "الولد", "إلى", "المدرسة", "ثم", "عاد"]);
  assert.deepEqual(tokenize("The cat sat."), ["the", "cat", "sat"]);
});

test("the next-word machine gives probabilities that add up to one, and replays with a seed", () => {
  const m = train("I like dates\nI like tea\nI drink tea\nأحب التمر\nأحب الشاي");
  assert.equal(m.sentences, 5);
  const start = nextWords(m, null);
  assert.deepEqual(start.map((n) => n.word), ["i", "أحب"]);
  const afterI = nextWords(m, "I");
  assert.deepEqual(afterI.map((n) => [n.word, n.probability]), [["like", 2 / 3], ["drink", 1 / 3]]);
  const sum = afterI.reduce((a, n) => a + n.probability, 0);
  assert.ok(Math.abs(sum - 1) < 1e-12);
  assert.deepEqual(nextWords(m, "nothing-follows"), []);
  const a = generate(m, 6, seeded(7));
  const b = generate(m, 6, seeded(7));
  assert.deepEqual(a, b);
  assert.ok(a.length >= 2 && a.length <= 6);
});

test("a neuron learns a line that separates points, and cannot separate XOR", () => {
  const pts = [
    { x: 1, y: 1, label: 1 as const }, { x: 2, y: 3, label: 1 as const }, { x: 3, y: 2, label: 1 as const },
    { x: -1, y: -1, label: 0 as const }, { x: -2, y: -1, label: 0 as const }, { x: -1, y: -3, label: 0 as const },
  ];
  const r = learn({ w1: 0, w2: 0, bias: 0 }, pts);
  assert.equal(r.separated, true);
  assert.equal(accuracy(r.neuron, pts), 1);
  assert.equal(fire(r.neuron, 4, 4), 1);
  const xor = [
    { x: 0, y: 0, label: 0 as const }, { x: 1, y: 1, label: 0 as const },
    { x: 0, y: 1, label: 1 as const }, { x: 1, y: 0, label: 1 as const },
  ];
  assert.equal(learn({ w1: 0, w2: 0, bias: 0 }, xor, 0.1, 50).separated, false);
});

test("strokes come from B12 ink documents, without erased strokes", async () => {
  const { strokesFromInk } = await import("./ai-lab/sketch.ts");
  const pt = (x: number, y: number) => ({ x, y, p: 0.5, t: 0 });
  const doc = { strokes: [{ id: "a", points: [pt(1, 2), pt(3, 4)] }, { id: "b", points: [pt(5, 6)] }], erased: ["b"] };
  assert.deepEqual(strokesFromInk(doc), [[{ x: 1, y: 2 }, { x: 3, y: 4 }]]);
});
