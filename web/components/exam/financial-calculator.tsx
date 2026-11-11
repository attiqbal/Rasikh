"use client";

import { useMemo, useState } from "react";
import {
  amortization, bondFromYield, bondYield, CalcError, depreciation, display, effectiveRate, irr, nfv,
  nominalRate, npv, payback, regression, solveTvm, stats1, type TvmKey,
} from "@/lib/fincalc";

// Examutor's financial calculator for the CFA courses and a free public tool. All maths is in
// lib/fincalc.ts (tested against an independent reference). This file is only the screen.
// Sign convention: money you pay out is negative, money you receive is positive.

type Sheet = "tvm" | "cf" | "bond" | "amort" | "stats" | "rates";
const SHEETS: { id: Sheet; label: string }[] = [
  { id: "tvm", label: "Time value" }, { id: "cf", label: "Cash flows" }, { id: "bond", label: "Bonds" },
  { id: "amort", label: "Loan" }, { id: "stats", label: "Statistics" }, { id: "rates", label: "Rates & depreciation" },
];

const num = (s: string): number => (s.trim() === "" ? Number.NaN : Number(s.replace(/,/g, "")));
const nums = (s: string): number[] => s.split(/[\s,;]+/).filter(Boolean).map(num);

function Box({ label, value, onChange, hint }: { label: string; value: string; onChange: (v: string) => void; hint?: string }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium text-heading">{label}</span>
      <input inputMode="decimal" value={value} onChange={(e) => onChange(e.target.value)} aria-label={label}
             className="min-h-11 w-full rounded-sm border border-border bg-background px-3 text-base text-heading focus:border-primary" />
      {hint && <span className="mt-0.5 block text-xs text-muted-foreground">{hint}</span>}
    </label>
  );
}

function Out({ rows, error }: { rows: [string, string][]; error: string | null }) {
  return (
    <div aria-live="polite" className="mt-4 rounded-md border border-border p-3">
      {error && <p role="alert" className="text-sm text-danger">{error}</p>}
      {!error && rows.length === 0 && <p className="text-sm text-muted-foreground">Fill in the boxes, then press a Compute button.</p>}
      {rows.map(([k, v]) => (
        <p key={k} className="flex justify-between gap-4 py-0.5 text-base"><span className="text-muted-foreground">{k}</span><span className="font-mono text-heading">{v}</span></p>
      ))}
    </div>
  );
}

function Btn({ children, onClick }: { children: React.ReactNode; onClick: () => void }) {
  return <button type="button" onClick={onClick} className="min-h-11 rounded-full border border-primary px-4 text-sm font-medium text-primary hover:bg-primary hover:text-primary-foreground">{children}</button>;
}

function useRun() {
  const [rows, setRows] = useState<[string, string][]>([]);
  const [error, setError] = useState<string | null>(null);
  const run = (fn: () => [string, string][]) => {
    try { setError(null); setRows(fn()); }
    catch (e) { setRows([]); setError(e instanceof CalcError ? e.message : "Check the numbers you typed."); }
  };
  return { rows, error, run };
}

function Tvm() {
  const [v, setV] = useState({ n: "", iy: "", pv: "", pmt: "", fv: "", py: "1", cy: "1" });
  const [begin, setBegin] = useState(false);
  const { rows, error, run } = useRun();
  const set = (k: keyof typeof v) => (x: string) => setV((o) => ({ ...o, [k]: x }));
  const solve = (key: TvmKey) => run(() => {
    const val = (k: string) => { const x = num((v as Record<string, string>)[k]); return Number.isNaN(x) ? 0 : x; };
    if (key !== "iy" && Number.isNaN(num(v.iy)) ) throw new CalcError("Enter I/Y first");
    const out = solveTvm({ n: val("n"), iy: val("iy"), pv: val("pv"), pmt: val("pmt"), fv: val("fv"), begin,
                           py: val("py") || 1, cy: val("cy") || 1 }, key);
    set(key)(String(Number(out.toPrecision(12))));
    return [[key.toUpperCase().replace("IY", "I/Y"), display(out, 4)]];
  });
  return (
    <div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <Box label="N" value={v.n} onChange={set("n")} /><Box label="I/Y (%)" value={v.iy} onChange={set("iy")} />
        <Box label="PV" value={v.pv} onChange={set("pv")} /><Box label="PMT" value={v.pmt} onChange={set("pmt")} />
        <Box label="FV" value={v.fv} onChange={set("fv")} />
        <Box label="Payments per year" value={v.py} onChange={set("py")} /><Box label="Compounding per year" value={v.cy} onChange={set("cy")} />
      </div>
      <label className="mt-3 flex items-center gap-2 text-sm"><input type="checkbox" checked={begin} onChange={(e) => setBegin(e.target.checked)} /> Payments at the start of each period (BGN)</label>
      <div className="mt-3 flex flex-wrap gap-2">
        {(["n", "iy", "pv", "pmt", "fv"] as TvmKey[]).map((k) => <Btn key={k} onClick={() => solve(k)}>Compute {k === "iy" ? "I/Y" : k.toUpperCase()}</Btn>)}
      </div>
      <p className="mt-2 text-xs text-muted-foreground">Leave the box you want to find empty (empty boxes count as 0). Money you pay out is negative.</p>
      <Out rows={rows} error={error} />
    </div>
  );
}

function CashFlows() {
  const [cf0, setCf0] = useState(""); const [list, setList] = useState(""); const [rate, setRate] = useState("");
  const { rows, error, run } = useRun();
  const go = () => run(() => {
    const flows = nums(list).map((amount) => ({ amount })); const c0 = num(cf0);
    if (Number.isNaN(c0) || flows.some((f) => Number.isNaN(f.amount))) throw new CalcError("Enter CF0 and numbers separated by commas");
    const out: [string, string][] = [];
    const r = num(rate);
    if (!Number.isNaN(r)) { out.push(["NPV", display(npv(r, c0, flows))], ["NFV", display(nfv(r, c0, flows))]); }
    const i = irr(c0, flows); out.push(["IRR (%)", display(i.irr)]);
    if (i.multiple) out.push(["Note", "Several sign changes: more than one IRR may exist"]);
    const pb = payback(c0, flows); out.push(["Payback (periods)", pb === null ? "not reached" : display(pb)]);
    if (!Number.isNaN(r)) { const dp = payback(c0, flows, r); out.push(["Discounted payback", dp === null ? "not reached" : display(dp)]); }
    return out;
  });
  return (<div><div className="grid gap-3 sm:grid-cols-3"><Box label="CF0 (time 0)" value={cf0} onChange={setCf0} />
    <Box label="Discount rate (%)" value={rate} onChange={setRate} hint="optional, for NPV" />
    <Box label="Later flows" value={list} onChange={setList} hint="e.g. 300, 400, 500" /></div>
    <div className="mt-3"><Btn onClick={go}>Compute</Btn></div><Out rows={rows} error={error} /></div>);
}

function Bonds() {
  const [v, setV] = useState({ settle: "2026-06-15", mat: "2036-06-15", cpn: "5", y: "", price: "", freq: "2" });
  const { rows, error, run } = useRun();
  const set = (k: keyof typeof v) => (x: string) => setV((o) => ({ ...o, [k]: x }));
  const ymd = (s: string) => { const p = s.split("-").map(Number); if (p.length !== 3 || p.some(Number.isNaN)) throw new CalcError("Use dates like 2026-06-15"); return { y: p[0], m: p[1], d: p[2] }; };
  const go = (fromPrice: boolean) => run(() => {
    const b = { settle: ymd(v.settle), maturity: ymd(v.mat), couponPct: num(v.cpn), freq: Number(v.freq) as 1 | 2 | 4 };
    const y = fromPrice ? bondYield(b, num(v.price)) : num(v.y);
    if (Number.isNaN(y)) throw new CalcError("Enter a yield or a clean price");
    const p = bondFromYield(b, y);
    return [["Yield (%)", display(y)], ["Clean price", display(p.clean)], ["Accrued interest", display(p.accrued)], ["Dirty price", display(p.dirty)],
            ["Macaulay duration (years)", display(p.macaulay)], ["Modified duration", display(p.modified)]];
  });
  return (<div><div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
    <Box label="Settlement (YYYY-MM-DD)" value={v.settle} onChange={set("settle")} /><Box label="Maturity (YYYY-MM-DD)" value={v.mat} onChange={set("mat")} />
    <Box label="Coupon (% of 100)" value={v.cpn} onChange={set("cpn")} /><Box label="Coupons per year" value={v.freq} onChange={set("freq")} />
    <Box label="Yield (%)" value={v.y} onChange={set("y")} /><Box label="Clean price" value={v.price} onChange={set("price")} /></div>
    <div className="mt-3 flex flex-wrap gap-2"><Btn onClick={() => go(false)}>Price from yield</Btn><Btn onClick={() => go(true)}>Yield from price</Btn></div>
    <p className="mt-2 text-xs text-muted-foreground">30/360 day count, redemption at 100.</p><Out rows={rows} error={error} /></div>);
}

function Loan() {
  const [v, setV] = useState({ pv: "", iy: "", n: "", first: "1", last: "" });
  const { rows, error, run } = useRun();
  const set = (k: keyof typeof v) => (x: string) => setV((o) => ({ ...o, [k]: x }));
  const go = () => run(() => {
    const n = num(v.n); const last = Number.isNaN(num(v.last)) ? n : num(v.last);
    const a = amortization({ n, iy: num(v.iy), pv: num(v.pv), py: 12 }, num(v.first) || 1, last);
    return [["Monthly payment", display(a.payment)], ["Principal paid", display(a.principal)], ["Interest paid", display(a.interest)], ["Balance after", display(a.balance)]];
  });
  return (<div><div className="grid grid-cols-2 gap-3 sm:grid-cols-3"><Box label="Loan amount" value={v.pv} onChange={set("pv")} /><Box label="Annual rate (%)" value={v.iy} onChange={set("iy")} />
    <Box label="Number of monthly payments" value={v.n} onChange={set("n")} /><Box label="From payment" value={v.first} onChange={set("first")} /><Box label="To payment" value={v.last} onChange={set("last")} hint="blank = last" /></div>
    <div className="mt-3"><Btn onClick={go}>Compute</Btn></div><Out rows={rows} error={error} /></div>);
}

function Stats() {
  const [xs, setXs] = useState(""); const [ys, setYs] = useState("");
  const { rows, error, run } = useRun();
  const go = () => run(() => {
    const x = nums(xs); if (x.some(Number.isNaN)) throw new CalcError("Enter numbers separated by commas");
    const s = stats1(x); const out: [string, string][] = [["n", String(s.n)], ["Mean", display(s.mean)], ["Sample SD", display(s.sdSample)], ["Population SD", display(s.sdPop)], ["Sum", display(s.sum)]];
    if (ys.trim()) { const g = regression(x, nums(ys)); out.push(["Slope (b)", display(g.slope)], ["Intercept (a)", display(g.intercept)], ["Correlation (r)", display(g.r)]); }
    return out;
  });
  return (<div><div className="grid gap-3 sm:grid-cols-2"><Box label="X values" value={xs} onChange={setXs} /><Box label="Y values (optional, for regression)" value={ys} onChange={setYs} /></div>
    <div className="mt-3"><Btn onClick={go}>Compute</Btn></div><Out rows={rows} error={error} /></div>);
}

function Rates() {
  const [nom, setNom] = useState(""); const [m, setM] = useState("12");
  const [d, setD] = useState({ cost: "", salv: "", life: "", year: "1" });
  const { rows, error, run } = useRun();
  const go = () => run(() => {
    const out: [string, string][] = [];
    if (nom.trim()) { const e = effectiveRate(num(nom), num(m)); out.push(["Effective annual rate (%)", display(e)], ["Check: back to nominal (%)", display(nominalRate(e, num(m)))]); }
    if (d.cost.trim()) { const a = [num(d.cost), num(d.salv) || 0, num(d.life), num(d.year)] as const;
      out.push(["Straight-line", display(depreciation("sl", ...a))], ["Sum-of-years' digits", display(depreciation("syd", ...a))], ["Double-declining balance", display(depreciation("db", ...a))]); }
    if (!out.length) throw new CalcError("Fill in a nominal rate or an asset cost");
    return out;
  });
  return (<div><div className="grid grid-cols-2 gap-3 sm:grid-cols-4"><Box label="Nominal rate (%)" value={nom} onChange={setNom} /><Box label="Compounding per year" value={m} onChange={setM} /></div>
    <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4"><Box label="Asset cost" value={d.cost} onChange={(x) => setD({ ...d, cost: x })} /><Box label="Salvage" value={d.salv} onChange={(x) => setD({ ...d, salv: x })} />
      <Box label="Life (years)" value={d.life} onChange={(x) => setD({ ...d, life: x })} /><Box label="Year" value={d.year} onChange={(x) => setD({ ...d, year: x })} /></div>
    <div className="mt-3"><Btn onClick={go}>Compute</Btn></div><Out rows={rows} error={error} /></div>);
}

export function FinancialCalculator() {
  const [sheet, setSheet] = useState<Sheet>("tvm");
  const body = useMemo(() => ({ tvm: <Tvm />, cf: <CashFlows />, bond: <Bonds />, amort: <Loan />, stats: <Stats />, rates: <Rates /> })[sheet], [sheet]);
  return (
    <section aria-label="Financial calculator" className="rounded-lg bg-card p-4 text-card-foreground sm:p-6">
      <div role="tablist" aria-label="Worksheets" className="mb-4 flex flex-wrap gap-2">
        {SHEETS.map((s) => (
          <button key={s.id} role="tab" aria-selected={sheet === s.id} onClick={() => setSheet(s.id)}
                  className={`min-h-11 rounded-full px-4 text-sm font-medium ${sheet === s.id ? "bg-primary text-primary-foreground" : "border border-border text-heading"}`}>{s.label}</button>
        ))}
      </div>
      <div role="tabpanel">{body}</div>
    </section>
  );
}
