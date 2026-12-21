// B11 AI lab: the data studio's numbers and the truth detective's cases.
import { test } from "node:test";
import assert from "node:assert/strict";
import { column, counts, numericColumns, parseTable, PRACTICE, summarise, toNumber, withoutOutliers } from "./ai-lab/data.ts";
import { CASES, checkCase, VERDICTS } from "./ai-lab/truth.ts";

test("numbers are read in Arabic-Indic and Western digits", () => {
  assert.equal(toNumber("٨٫٥"), 8.5);
  assert.equal(toNumber(" 12 "), 12);
  assert.equal(toNumber("-.5"), -0.5);
  assert.equal(toNumber("Mango"), null);
  assert.equal(toNumber(""), null);
});

test("a pasted table splits on commas, Arabic commas or tabs", () => {
  const ar = parseTable(PRACTICE.ar[0].text);
  assert.equal(ar.headers.length, 3);
  assert.deepEqual(numericColumns(ar), [1]);
  const tab = parseTable("a\tb\n1\t2\n3");
  assert.deepEqual(tab.rows, [["1", "2"], ["3", ""]]);
});

test("mean, median and outliers by Tukey's fences", () => {
  const s = summarise([9, 8.5, 10, 9, 3, 9.5, 8, 9]);
  assert.ok(s);
  assert.equal(s.median, 9);
  assert.equal(s.mean, 8.25);
  assert.deepEqual(s.outliers, [3]);
  const kept = withoutOutliers([9, 8.5, 10, 9, 3, 9.5, 8, 9]);
  assert.equal(kept.length, 7);
  assert.equal(summarise(kept)?.median, 9); // the median barely moves; the mean jumps
  assert.equal(summarise([]), null);
});

test("every practice table has its far-off value, in both languages", () => {
  for (const lang of ["en", "ar"] as const) {
    for (const p of PRACTICE[lang]) {
      const t = parseTable(p.text);
      const outs = numericColumns(t).flatMap((i) => summarise(column(t, i))?.outliers ?? []);
      assert.ok(outs.length >= 1, `${lang} ${p.key}`);
    }
  }
  assert.deepEqual(PRACTICE.en.map((p) => p.key), PRACTICE.ar.map((p) => p.key));
  assert.equal(counts(parseTable(PRACTICE.en[0].text), 2)[0].value, "Dates");
});

test("truth detective cases are complete and checkable", () => {
  const ids = new Set<string>();
  for (const c of CASES) {
    assert.ok(!ids.has(c.id)); ids.add(c.id);
    const cards = new Set(c.cards.map((k) => k.id));
    assert.ok(c.question.en && c.question.ar);
    assert.ok(c.claims.some((cl) => cl.verdict === "false"), `${c.id} needs a wrong claim`);
    for (const cl of c.claims) {
      assert.ok(VERDICTS.includes(cl.verdict));
      assert.ok(cl.text.en && cl.text.ar);
      if (cl.verdict === "unsure") assert.equal(cl.card, null);
      else assert.ok(cl.card && cards.has(cl.card), `${c.id}/${cl.id}`);
    }
    for (const k of c.cards) assert.ok(k.text.en && k.text.ar && k.source.ar);
  }
  const water = CASES[0];
  const all = Object.fromEntries(water.claims.map((cl) => [cl.id, { verdict: cl.verdict, card: cl.card }]));
  assert.equal(checkCase(water, all).right, water.claims.length);
  const wrongCard = { ...all, w1: { verdict: "true" as const, card: "s3" } };
  assert.equal(checkCase(water, wrongCard).right, water.claims.length - 1);
  assert.equal(checkCase(water, {}).right, 0);
});
