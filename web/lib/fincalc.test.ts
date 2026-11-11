// Run with `npm test`. Checks the financial calculator against an independent Python reference
// (fincalc.vectors.json), published values, edge cases and round-trip properties.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import {
  amortization, bondFromYield, bondYield, CalcError, depreciation, display, effectiveRate, irr,
  nfv, nominalRate, npv, payback, regression, signChanges, solveTvm, stats1,
  type Tvm, type TvmKey,
} from "./fincalc.ts";

const V = JSON.parse(readFileSync(new URL("./fincalc.vectors.json", import.meta.url), "utf8"));
const rel = (a: number, b: number, tol = 1e-9) =>
  assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} vs ${b}`);
const ymd = (a: number[]) => ({ y: a[0], m: a[1], d: a[2] });

test("TVM matches the reference on every generated case", () => {
  for (const c of V.tvm) {
    const t = { ...c.input } as Tvm & Record<string, number>;
    const key = c.solve as TvmKey;
    const got = solveTvm({ ...{ n: 0, iy: 0, pv: 0, pmt: 0, fv: 0 }, ...t }, key);
    rel(got, c.expected, key === "iy" ? 1e-7 : 1e-9);
  }
});

test("TVM round trip: solving a value then re-solving the others returns the inputs", () => {
  const base: Tvm = { n: 30, iy: 7.25, pv: -12345.67, pmt: 321.5, fv: 0, py: 12, begin: true };
  base.fv = solveTvm(base, "fv");
  rel(solveTvm(base, "n"), 30, 1e-9);
  rel(solveTvm(base, "iy"), 7.25, 1e-8);
  rel(solveTvm(base, "pv"), -12345.67, 1e-9);
  rel(solveTvm(base, "pmt"), 321.5, 1e-9);
});

test("TVM published values", () => {
  rel(solveTvm({ n: 10, iy: 5, pv: -1000, pmt: 0, fv: 0 }, "fv"), 1628.894626777442);
  rel(solveTvm({ n: 360, iy: 6, pv: 200000, pmt: 0, fv: 0, py: 12 }, "pmt"), -1199.1010503055, 1e-9);
  rel(solveTvm({ n: 0, iy: 5, pv: -1000, pmt: 0, fv: 2000 }, "n"), 14.2066990828905, 1e-9);
});

test("TVM edge cases: zero rate, errors with plain reasons", () => {
  rel(solveTvm({ n: 10, iy: 0, pv: -1000, pmt: 100, fv: 0 }, "fv"), 0);
  rel(solveTvm({ n: 10, iy: 0, pv: -1000, pmt: 0, fv: 0 }, "pmt"), 100);
  assert.throws(() => solveTvm({ n: 0, iy: 0, pv: 1, pmt: 0, fv: 0 }, "iy"), CalcError);
  assert.throws(() => solveTvm({ n: 5, iy: 5, pv: 1000, pmt: 0, fv: 500 }, "n"), CalcError);
});

test("NPV, NFV and IRR match the reference", () => {
  for (const c of V.cashflows) {
    rel(npv(c.rate, c.cf0, c.flows), c.npv);
    rel(nfv(c.rate, c.cf0, c.flows), c.nfv);
    const r = irr(c.cf0, c.flows);
    rel(r.irr, c.irr, 1e-8);
    assert.equal(r.multiple, false);
    rel(npv(r.irr, c.cf0, c.flows), 0, 1e-6); // the IRR makes NPV zero
  }
});

test("IRR flags several sign changes and rejects no sign change", () => {
  const r = irr(-100, [{ amount: 230 }, { amount: -132 }]);
  assert.equal(r.multiple, true);
  assert.equal(signChanges([-1, 2, -3, 4]), 3);
  assert.throws(() => irr(100, [{ amount: 50 }]), CalcError);
});

test("repeat counts expand like separate flows", () => {
  rel(npv(8, -500, [{ amount: 200, count: 3 }]),
      npv(8, -500, [{ amount: 200 }, { amount: 200 }, { amount: 200 }]));
});

test("payback and discounted payback", () => {
  rel(payback(-1000, [{ amount: 400 }, { amount: 400 }, { amount: 400 }])!, 2.5);
  const d = payback(-1000, [{ amount: 400, count: 4 }], 10)!;
  assert.ok(d > 2.5 && d < 4);
  assert.equal(payback(-1000, [{ amount: 100 }]), null);
});

test("amortisation matches the reference", () => {
  for (const c of V.amortization) {
    const a = amortization({ n: c.n, iy: c.iy, pv: c.pv, py: 12 }, c.first, c.last);
    rel(a.payment, c.payment);
    rel(a.principal, c.principal, 1e-8);
    rel(a.interest, c.interest, 1e-8);
    rel(a.balance, c.balance, 1e-8);
  }
});

test("bonds match the reference, and yield inverts price", () => {
  for (const c of V.bonds) {
    const b = { settle: ymd(c.settle), maturity: ymd(c.maturity), couponPct: c.coupon, freq: c.freq };
    const p = bondFromYield(b, c.yield);
    rel(p.clean, c.clean); rel(p.dirty, c.dirty); rel(p.accrued, c.accrued);
    rel(p.macaulay, c.macaulay); rel(p.modified, c.modified);
    rel(bondYield(b, c.clean), c.yield, 1e-7);
  }
});

test("bond published value: Microsoft's PRICE example", () => {
  for (const c of V.published) {
    const p = bondFromYield({ settle: ymd(c.settle), maturity: ymd(c.maturity), couponPct: c.coupon,
                              freq: c.freq }, c.yield);
    rel(p.clean, c.clean, 1e-9);
  }
});

test("a bond priced at its coupon rate on a coupon date sits at par", () => {
  const b = { settle: { y: 2026, m: 6, d: 15 }, maturity: { y: 2036, m: 6, d: 15 }, couponPct: 5 };
  const p = bondFromYield(b, 5);
  rel(p.clean, 100, 1e-12);
  rel(p.accrued, 0, 1e-12);
  assert.throws(() => bondFromYield({ ...b, settle: b.maturity }, 5), CalcError);
});

test("depreciation matches the reference", () => {
  for (const c of V.depreciation) {
    rel(depreciation("sl", c.cost, c.salvage, c.life, c.year), c.sl);
    rel(depreciation("syd", c.cost, c.salvage, c.life, c.year), c.syd);
    rel(depreciation("db", c.cost, c.salvage, c.life, c.year), c.db);
  }
});

test("statistics and regression match the reference", () => {
  for (const c of V.statistics) {
    const s = stats1(c.xs);
    rel(s.mean, c.mean); rel(s.sdSample, c.sd_sample); rel(s.sdPop, c.sd_pop);
    const g = regression(c.xs, c.ys);
    rel(g.slope, c.slope); rel(g.intercept, c.intercept); rel(g.r, c.r);
  }
  assert.throws(() => regression([1, 1, 1], [1, 2, 3]), CalcError);
  assert.throws(() => stats1([5]), CalcError);
});

test("interest conversion round trips", () => {
  for (const c of V.effective) {
    rel(effectiveRate(c.nominal, c.m), c.effective);
    rel(nominalRate(c.effective, c.m), c.nominal, 1e-9);
  }
});

test("display rounds like a 10-digit calculator", () => {
  assert.equal(display(1628.894626777), "1,628.8946");
  assert.equal(display(-0.5, 2), "-0.50");
  assert.equal(display(Number.NaN), "Error");
});
