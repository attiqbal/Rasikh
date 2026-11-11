// Examutor's financial calculator engine for the CFA courses. Pure code, no DOM, no network.
// Worksheets: time value of money, cash flows (NPV, IRR, NFV, payback), amortisation, bonds,
// depreciation, statistics, interest conversion and dates. The layout and look are our own; the
// worksheet names follow the standard finance ones. Correctness is checked in fincalc.test.ts
// against vectors from an independent high-precision Python implementation
// (scripts/bank/cfa/finmath.py), plus published values and round-trip properties.
//
// Sign convention for the TVM worksheet: money you pay out is negative, money you receive is
// positive. PV + PMT stream + FV always sum to zero at the solved value.

export type Tvm = {
  n: number;
  iy: number; // nominal annual percent, e.g. 6 for 6%
  pv: number;
  pmt: number;
  fv: number;
  begin?: boolean; // payments at the start of each period
  py?: number; // payments per year (default 1)
  cy?: number; // compounding periods per year (default = py)
};
export type TvmKey = "n" | "iy" | "pv" | "pmt" | "fv";

export class CalcError extends Error {}

const EPS = 1e-14;

/** Rate per payment period, as a decimal, from the nominal annual percent. */
export function periodicRate(iy: number, py = 1, cy = py): number {
  return Math.pow(1 + iy / 100 / cy, cy / py) - 1;
}

// Future-value factor of a unit payment stream, ((1+i)^n - 1)/i, times (1+i) when paid at the start.
function annuityFactor(i: number, n: number, begin: boolean): number {
  if (Math.abs(i) < EPS) return n;
  return (Math.pow(1 + i, n) - 1) / i * (begin ? 1 + i : 1);
}

function balance(n: number, i: number, pv: number, pmt: number, fv: number, begin: boolean): number {
  return pv * Math.pow(1 + i, n) + pmt * annuityFactor(i, n, begin) + fv;
}

/** Find a root of f on [lo, hi] by scanning for the first sign change, then bisecting. */
export function firstRoot(f: (x: number) => number, lo: number, hi: number, steps = 400): number | null {
  let px = lo;
  let py = f(lo);
  for (let k = 1; k <= steps; k++) {
    const x = lo + ((hi - lo) * k) / steps;
    const y = f(x);
    if (py === 0) return px;
    if (py * y < 0) return bisect(f, px, x);
    px = x;
    py = y;
  }
  return py === 0 ? px : null;
}

function bisect(f: (x: number) => number, a: number, b: number): number {
  let fa = f(a);
  for (let k = 0; k < 200; k++) {
    const m = (a + b) / 2;
    const fm = f(m);
    if (fm === 0 || (b - a) / 2 < 1e-15 * Math.max(1, Math.abs(m))) return m;
    if (fa * fm < 0) b = m;
    else {
      a = m;
      fa = fm;
    }
  }
  return (a + b) / 2;
}

/** Solve one TVM variable from the other four. Throws CalcError with a plain reason if impossible. */
export function solveTvm(t: Tvm, key: TvmKey): number {
  const py = t.py ?? 1;
  const cy = t.cy ?? py;
  const begin = !!t.begin;
  if (key === "iy") {
    if (!(t.n > 0)) throw new CalcError("N must be greater than 0");
    const i = firstRoot((x) => balance(t.n, x, t.pv, t.pmt, t.fv, begin), -0.99, 5);
    if (i === null) throw new CalcError("No interest rate solves these values");
    return (Math.pow(1 + i, py / cy) - 1) * cy * 100;
  }
  const i = periodicRate(t.iy, py, cy);
  switch (key) {
    case "fv":
      return -(annuityFactor(i, t.n, begin) * t.pmt + t.pv * Math.pow(1 + i, t.n));
    case "pv":
      return -(t.fv + annuityFactor(i, t.n, begin) * t.pmt) / Math.pow(1 + i, t.n);
    case "pmt": {
      const a = annuityFactor(i, t.n, begin);
      if (a === 0) throw new CalcError("N must not be 0");
      return -(t.fv + t.pv * Math.pow(1 + i, t.n)) / a;
    }
    case "n": {
      if (Math.abs(i) < EPS) {
        if (t.pmt === 0) throw new CalcError("PMT must not be 0 when the rate is 0");
        return -(t.pv + t.fv) / t.pmt;
      }
      const k = (t.pmt * (begin ? 1 + i : 1)) / i;
      const ratio = (k - t.fv) / (k + t.pv);
      if (!(ratio > 0)) throw new CalcError("These values never reach the target");
      return Math.log(ratio) / Math.log(1 + i);
    }
  }
}

// ---------- cash flows ----------

export type Flow = { amount: number; count?: number };

function expand(cf0: number, flows: Flow[]): number[] {
  const out = [cf0];
  for (const f of flows) for (let k = 0; k < (f.count ?? 1); k++) out.push(f.amount);
  return out;
}

export function npv(ratePct: number, cf0: number, flows: Flow[]): number {
  const r = ratePct / 100;
  return expand(cf0, flows).reduce((s, c, t) => s + c / Math.pow(1 + r, t), 0);
}

export function nfv(ratePct: number, cf0: number, flows: Flow[]): number {
  const all = expand(cf0, flows);
  return npv(ratePct, cf0, flows) * Math.pow(1 + ratePct / 100, all.length - 1);
}

export function signChanges(cfs: number[]): number {
  let count = 0;
  let prev = 0;
  for (const c of cfs) {
    const s = Math.sign(c);
    if (s !== 0) {
      if (prev !== 0 && s !== prev) count++;
      prev = s;
    }
  }
  return count;
}

/** IRR in percent. `multiple` is true when several sign changes mean more than one IRR may exist. */
export function irr(cf0: number, flows: Flow[]): { irr: number; multiple: boolean } {
  const cfs = expand(cf0, flows);
  if (signChanges(cfs) === 0) throw new CalcError("Cash flows need at least one sign change");
  const f = (r: number) => cfs.reduce((s, c, t) => s + c / Math.pow(1 + r, t), 0);
  const r = firstRoot(f, -0.99, 10);
  if (r === null) throw new CalcError("No IRR found");
  return { irr: r * 100, multiple: signChanges(cfs) > 1 };
}

/** Number of periods until cumulative (optionally discounted) cash flow turns non-negative. */
export function payback(cf0: number, flows: Flow[], discountPct = 0): number | null {
  const cfs = expand(cf0, flows);
  const r = discountPct / 100;
  let cum = 0;
  for (let t = 0; t < cfs.length; t++) {
    const pv = cfs[t] / Math.pow(1 + r, t);
    if (t > 0 && cum < 0 && cum + pv >= 0) return t - 1 + -cum / pv;
    cum += pv;
    if (t === 0 && cum >= 0) return 0;
  }
  return null;
}

// ---------- amortisation ----------

export function amortization(t: Omit<Tvm, "pmt" | "fv">, first: number, last: number) {
  const py = t.py ?? 12;
  const i = periodicRate(t.iy, py, t.cy ?? py);
  const pay = -solveTvm({ ...t, pmt: 0, fv: 0, py, begin: false }, "pmt");
  let bal = t.pv;
  let principal = 0;
  let interest = 0;
  for (let k = 1; k <= last; k++) {
    const intr = bal * i;
    const prin = pay - intr;
    bal -= prin;
    if (k >= first) {
      principal += prin;
      interest += intr;
    }
  }
  return { payment: pay, principal, interest, balance: bal };
}

// ---------- bonds (30/360 US basis, coupons counted back from maturity) ----------

export type YMD = { y: number; m: number; d: number };

export function days360(a: YMD, b: YMD): number {
  const d1 = Math.min(a.d, 30);
  const d2 = b.d === 31 && d1 >= 30 ? 30 : b.d;
  return (b.y - a.y) * 360 + (b.m - a.m) * 30 + (d2 - d1);
}

function daysInMonth(y: number, m: number): number {
  return new Date(Date.UTC(y, m, 0)).getUTCDate();
}

export function addMonths(d: YMD, k: number): YMD {
  const t = d.y * 12 + (d.m - 1) + k;
  const y = Math.floor(t / 12);
  const m = (t - y * 12) + 1;
  return { y, m, d: Math.min(d.d, daysInMonth(y, m)) };
}

const cmp = (a: YMD, b: YMD) => a.y - b.y || a.m - b.m || a.d - b.d;

export function actualDays(a: YMD, b: YMD): number {
  return Math.round((Date.UTC(b.y, b.m - 1, b.d) - Date.UTC(a.y, a.m - 1, a.d)) / 86400000);
}

export type BondInput = {
  settle: YMD;
  maturity: YMD;
  couponPct: number;
  redemption?: number;
  freq?: 1 | 2 | 4;
};

function schedule(b: BondInput) {
  const freq = b.freq ?? 2;
  const step = 12 / freq;
  let k = 0;
  let next = b.maturity;
  while (cmp(addMonths(b.maturity, -(k + 1) * step), b.settle) > 0) {
    k++;
    next = addMonths(b.maturity, -k * step);
  }
  return { prev: addMonths(b.maturity, -(k + 1) * step), next, n: k + 1, freq };
}

export function bondFromYield(b: BondInput, yieldPct: number) {
  if (cmp(b.settle, b.maturity) >= 0) throw new CalcError("Settlement must be before maturity");
  const { prev, n, freq } = schedule(b);
  const red = b.redemption ?? 100;
  const e = 360 / freq;
  const a = days360(prev, b.settle);
  const w = (e - a) / e;
  const c = (red * b.couponPct) / 100 / freq;
  const y = yieldPct / 100 / freq;
  let dirty = 0;
  let weighted = 0;
  for (let k = 1; k <= n; k++) {
    const t = k - 1 + w;
    const cf = c + (k === n ? red : 0);
    const pv = cf / Math.pow(1 + y, t);
    dirty += pv;
    weighted += (t / freq) * pv;
  }
  const accrued = (c * a) / e;
  const macaulay = weighted / dirty;
  return { clean: dirty - accrued, dirty, accrued, macaulay, modified: macaulay / (1 + y) };
}

export function bondYield(b: BondInput, cleanPrice: number): number {
  const y = firstRoot((x) => bondFromYield(b, x).clean - cleanPrice, 0, 100, 2000);
  if (y === null) throw new CalcError("No yield found for that price");
  return y;
}

// ---------- depreciation ----------

export function depreciation(method: "sl" | "syd" | "db", cost: number, salvage: number, life: number,
                             year: number, factor = 2): number {
  if (method === "sl") return (cost - salvage) / life;
  if (method === "syd") return ((cost - salvage) * (life - year + 1) * 2) / (life * (life + 1));
  let book = cost;
  let dep = 0;
  for (let k = 1; k <= year; k++) {
    dep = Math.min((book * factor) / life, Math.max(book - salvage, 0));
    book -= dep;
  }
  return dep;
}

// ---------- statistics ----------

export function stats1(xs: number[]) {
  const n = xs.length;
  if (n < 2) throw new CalcError("Need at least two values");
  const mean = xs.reduce((s, x) => s + x, 0) / n;
  const ss = xs.reduce((s, x) => s + (x - mean) ** 2, 0);
  return { n, mean, sdSample: Math.sqrt(ss / (n - 1)), sdPop: Math.sqrt(ss / n),
           sum: xs.reduce((s, x) => s + x, 0), sumSq: xs.reduce((s, x) => s + x * x, 0) };
}

export function regression(xs: number[], ys: number[]) {
  if (xs.length !== ys.length || xs.length < 2) throw new CalcError("Need matching X and Y lists");
  const n = xs.length;
  const mx = xs.reduce((s, x) => s + x, 0) / n;
  const my = ys.reduce((s, y) => s + y, 0) / n;
  let sxx = 0, syy = 0, sxy = 0;
  for (let k = 0; k < n; k++) {
    sxx += (xs[k] - mx) ** 2;
    syy += (ys[k] - my) ** 2;
    sxy += (xs[k] - mx) * (ys[k] - my);
  }
  if (sxx === 0) throw new CalcError("X values must not all be the same");
  const slope = sxy / sxx;
  return { slope, intercept: my - slope * mx, r: sxy / Math.sqrt(sxx * syy) };
}

// ---------- conversions ----------

export const effectiveRate = (nominalPct: number, m: number): number =>
  (Math.pow(1 + nominalPct / 100 / m, m) - 1) * 100;

export const nominalRate = (effectivePct: number, m: number): number =>
  (Math.pow(1 + effectivePct / 100, 1 / m) - 1) * m * 100;

export const percentChange = (oldV: number, newV: number): number => ((newV - oldV) / oldV) * 100;

/** Show a result the way a 10-digit display would: round to 10 significant digits. */
export function display(x: number, decimals = 4): string {
  if (!Number.isFinite(x)) return "Error";
  const r = Number(x.toPrecision(10));
  return r.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}
