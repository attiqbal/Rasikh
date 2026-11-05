// Run with `npm test`.
import assert from "node:assert/strict";
import { test } from "node:test";
import { calculate, evaluateAll, formatNumber, intersections, keyPoints, toFraction, zerosOf } from "./calc.ts";

const near = (a: number, b: number, t = 1e-9) => assert.ok(Math.abs(a - b) < t, `${a} vs ${b}`);

test("arithmetic, precedence, powers and implicit multiplication", () => {
  assert.equal(calculate("2+3*4"), 14);
  assert.equal(calculate("2^3^2"), 512);
  assert.equal(calculate("-2^2"), -4);
  assert.equal(calculate("(1+2)(3+4)"), 21);
  assert.equal(calculate("5!"), 120);
  assert.equal(calculate("|3-8|"), 5);
  assert.equal(calculate("sqrt(16)+cbrt(27)"), 7);
  near(calculate("2pi"), 2 * Math.PI);
  near(calculate("(-8)^(1/3)"), -2);
});

test("angle modes", () => {
  near(calculate("sin(90)", "deg"), 1);
  assert.equal(calculate("cos(90)", "deg"), 0);
  near(calculate("sin(pi/6)", "rad"), 0.5);
  near(calculate("arctan(1)", "deg"), 45);
});

test("your own names and functions", () => {
  const r = evaluateAll(["a = 5", "f(x) = x^2 - 4", "f(3) + a", "g(x) = f(x) + 1", "g(0)"]);
  assert.deepEqual(r.map((x) => x.kind), ["value", "graph", "value", "graph", "value"]);
  assert.equal((r[2] as { value: number }).value, 10);
  assert.equal((r[4] as { value: number }).value, -3);
});

test("mistakes give plain messages, never a crash", () => {
  for (const bad of ["2+", "(1+2", "1+2)", "3 $ 4", "sin", "q + 1", "1 = 2 = 3", "a = a + 1"]) {
    const [r] = evaluateAll([bad]);
    assert.ok(r.kind === "error" || r.kind === "value" || r.kind === "truth", bad);
  }
  assert.equal(evaluateAll(["2+"])[0].kind, "error");
  assert.equal(evaluateAll(["(1+2"])[0].kind, "error");
  assert.equal(evaluateAll(["q + 1"])[0].kind, "error");
  const loop = evaluateAll(["a = b", "b = a", "a"]);
  assert.equal(loop[2].kind, "error");
});

test("lines classify as graphs, inequalities and implicit curves", () => {
  const r = evaluateAll(["y = 2x + 3", "y < x^2", "x^2 + y^2 = 25", "2x + 3", "3 < 5", "5 < 3"]);
  assert.deepEqual(r.map((x) => x.kind), ["graph", "graph", "implicit", "graph", "truth", "truth"]);
  const line = r[0] as { f: (x: number) => number };
  assert.equal(line.f(2), 7);
  assert.equal((r[4] as { value: boolean }).value, true);
  assert.equal((r[5] as { value: boolean }).value, false);
});

test("key points of a parabola and intersections", () => {
  const f = (x: number) => x * x - 4;
  assert.deepEqual(zerosOf(f, -10, 10).map((x) => Math.round(x * 1e6) / 1e6), [-2, 2]);
  const pts = keyPoints(f, -10, 10);
  assert.ok(pts.some((p) => p.kind === "min" && Math.abs(p.x) < 1e-6 && Math.abs(p.y + 4) < 1e-6));
  assert.ok(pts.filter((p) => p.x === 0).length === 1);
  const hits = intersections(f, (x) => x + 2, -10, 10).map((p) => Math.round(p.x));
  assert.deepEqual(hits, [-2, 3]);
  // tan jumps across an asymptote; that is not a zero
  assert.equal(zerosOf((x) => 1 / x, -5, 5).length, 0);
});

test("double root is found", () => {
  const z = zerosOf((x) => (x - 2) ** 2, -10, 10);
  assert.equal(z.length, 1);
  near(z[0], 2, 1e-4);
});

test("formatting", () => {
  assert.equal(formatNumber(0.1 + 0.2), "0.3");
  assert.equal(formatNumber(-5), "−5");
  assert.equal(formatNumber(1 / 3), "0.3333333333");
  assert.deepEqual(toFraction(0.375), { n: 3, d: 8 });
  assert.equal(toFraction(4), null);
});
