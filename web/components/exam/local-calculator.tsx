"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  evaluateAll, formatNumber, formatPoint, gridStep, intersections, keyPoints, toFraction,
  type AngleMode, type Point, type Result,
} from "@/lib/calc";
import { useT } from "@/components/i18n-provider";

// Examutor's own calculator. It is the backup for Desmos (see calculator.tsx) and needs no key,
// no script and no network. Two views over the same list of lines, like Desmos: "Calculator"
// shows each line's answer, "Graph" draws every line that has x or y in it.

const STORE = "examutor.calc.lines";
const COLORS = ["#2d70b3", "#c74440", "#388c46", "#6042a6", "#fa7e19", "#000000"];

type View = { cx: number; cy: number; w: number }; // centre and width in graph units

function load(): string[] {
  try {
    const v = JSON.parse(sessionStorage.getItem(STORE) ?? "null");
    if (Array.isArray(v) && v.length && v.every((s) => typeof s === "string")) return v.slice(0, 12);
  } catch { /* private mode: start fresh */ }
  return [""];
}

const KEYS: { label: string; text: string; aria?: string; wide?: boolean }[] = [
  { label: "x", text: "x" }, { label: "y", text: "y" }, { label: "(", text: "(" }, { label: ")", text: ")" },
  { label: "7", text: "7" }, { label: "8", text: "8" }, { label: "9", text: "9" }, { label: "÷", text: "/", aria: "divide" },
  { label: "4", text: "4" }, { label: "5", text: "5" }, { label: "6", text: "6" }, { label: "×", text: "*", aria: "times" },
  { label: "1", text: "1" }, { label: "2", text: "2" }, { label: "3", text: "3" }, { label: "−", text: "-", aria: "minus" },
  { label: "0", text: "0" }, { label: ".", text: "." }, { label: "^", text: "^", aria: "power" }, { label: "+", text: "+" },
];
const FUNCS: { label: string; text: string }[] = [
  { label: "√", text: "sqrt(" }, { label: "π", text: "pi" }, { label: "|x|", text: "abs(" }, { label: "x²", text: "^2" },
  { label: "sin", text: "sin(" }, { label: "cos", text: "cos(" }, { label: "tan", text: "tan(" }, { label: "ln", text: "ln(" },
  { label: "log", text: "log(" }, { label: "<", text: "<" }, { label: ">", text: ">" }, { label: "=", text: "=" },
  { label: "≤", text: "<=" }, { label: "≥", text: ">=" }, { label: ",", text: "," }, { label: "!", text: "!" },
];

export function LocalCalculator({ note }: { note?: string }) {
  const t = useT();
  const [lines, setLines] = useState<string[]>([""]);
  const [angle, setAngle] = useState<AngleMode>("deg");
  const [tab, setTab] = useState<"calc" | "graph">("calc");
  const [more, setMore] = useState(false);
  const [pad, setPad] = useState(true); // the keypad shares the panel with the graph, so it can fold away
  const [view, setView] = useState<View>({ cx: 0, cy: 0, w: 20 });
  const inputs = useRef<(HTMLInputElement | null)[]>([]);
  const [active, setActive] = useState(0);

  useEffect(() => setLines(load()), []);
  useEffect(() => {
    try { sessionStorage.setItem(STORE, JSON.stringify(lines)); } catch { /* ignore */ }
  }, [lines]);

  const results = useMemo(() => evaluateAll(lines, angle), [lines, angle]);

  const set = (i: number, v: string) => setLines((ls) => ls.map((l, j) => (j === i ? v : l)));
  const insert = (text: string) => {
    const el = inputs.current[active];
    const cur = lines[active] ?? "";
    const a = el?.selectionStart ?? cur.length;
    const b = el?.selectionEnd ?? cur.length;
    set(active, cur.slice(0, a) + text + cur.slice(b));
    requestAnimationFrame(() => {
      el?.focus({ preventScroll: true });
      el?.setSelectionRange(a + text.length, a + text.length);
    });
  };
  const back = () => {
    const el = inputs.current[active];
    const cur = lines[active] ?? "";
    const a = el?.selectionStart ?? cur.length;
    const b = el?.selectionEnd ?? cur.length;
    const from = a === b ? Math.max(0, a - 1) : a;
    set(active, cur.slice(0, from) + cur.slice(b));
    requestAnimationFrame(() => { el?.focus({ preventScroll: true }); el?.setSelectionRange(from, from); });
  };
  const addLine = () => {
    if (lines.length >= 12) return;
    setLines([...lines, ""]);
    setActive(lines.length);
    requestAnimationFrame(() => inputs.current[lines.length]?.focus());
  };
  const removeLine = (i: number) => {
    const next = lines.filter((_, j) => j !== i);
    setLines(next.length ? next : [""]);
    setActive(Math.max(0, Math.min(active, next.length - 1)));
  };

  const keyBtn = "min-h-10 rounded-md border border-border bg-muted text-base font-semibold active:bg-card";

  return (
    <div className="flex min-h-0 flex-1 flex-col" data-testid="local-calculator">
      {note && <p className="border-b border-border bg-muted px-3 py-1.5 text-xs" role="status">{note}</p>}
      <div className="flex items-center gap-2 border-b border-border px-2 py-1.5">
        <div role="tablist" aria-label={t("calc.view")} className="flex gap-1">
          {(["calc", "graph"] as const).map((v) => (
            <button
              key={v} role="tab" aria-selected={tab === v} onClick={() => { setTab(v); setPad(v === "calc"); }}
              className={`min-h-10 rounded-md px-3 text-sm font-semibold ${tab === v ? "bg-foreground text-background" : "border border-border"}`}
            >
              {v === "calc" ? t("calc.title") : t("calc.graph")}
            </button>
          ))}
        </div>
        <button
          onClick={() => setPad(!pad)} aria-pressed={pad}
          className="ms-auto min-h-10 rounded-md border border-border px-3 text-sm font-semibold"
        >
          {t("calc.keypad")}
        </button>
        <button
          onClick={() => setAngle(angle === "rad" ? "deg" : "rad")}
          className="min-h-10 rounded-md border border-border px-3 text-sm font-semibold"
        >
          {angle === "rad" ? "Rad" : "Deg"}
          {/* After the visible text, so the name starts with what is on screen (WCAG 2.5.3). */}
          <span className="sr-only"> {angle === "rad" ? t("calc.radians") : t("calc.degrees")}</span>
        </button>
      </div>

      {tab === "graph" && <GraphView results={results} view={view} setView={setView} />}

      <ul className="min-h-0 flex-1 overflow-y-auto" aria-label={t("calc.lines")}>
        {lines.map((l, i) => (
          <Row
            key={i} index={i} value={l} result={results[i]} color={COLORS[i % COLORS.length]} graph={tab === "graph"}
            active={active === i} onFocus={() => setActive(i)} onChange={(v) => set(i, v)}
            onEnter={addLine} onRemove={lines.length > 1 || l ? () => removeLine(i) : undefined}
            refFn={(el) => { inputs.current[i] = el; }}
          />
        ))}
        <li className="px-3 py-1">
          <button onClick={addLine} className="min-h-10 text-sm font-semibold text-muted-foreground">{t("calc.addLine")}</button>
        </li>
      </ul>

      {pad && <div className="border-t border-border p-2" aria-label={t("calc.keypad")} role="group">
        <div className="mb-1 flex justify-end">
          <button onClick={() => setMore(!more)} aria-pressed={more} className="min-h-9 px-2 text-sm font-semibold">
            {more ? t("calc.hideFunctions") : t("calc.functions")}
          </button>
        </div>
        {more && (
          <div className="mb-1 grid grid-cols-4 gap-1" dir="ltr">
            {FUNCS.map((k) => (
              <button key={k.label} className={keyBtn} onMouseDown={(e) => e.preventDefault()} onClick={() => insert(k.text)}>{k.label}</button>
            ))}
          </div>
        )}
        <div className="grid grid-cols-4 gap-1" dir="ltr">
          {KEYS.map((k) => (
            <button key={k.label + k.text} aria-label={k.aria} className={keyBtn} onMouseDown={(e) => e.preventDefault()} onClick={() => insert(k.text)}>{k.label}</button>
          ))}
          <button className={`${keyBtn} col-span-2`} onMouseDown={(e) => e.preventDefault()} onClick={back} aria-label={t("calc.delete")}>⌫</button>
          <button className={`${keyBtn} col-span-2`} onMouseDown={(e) => e.preventDefault()} onClick={() => set(active, "")}>{t("calc.clearLine")}</button>
        </div>
      </div>}
    </div>
  );
}

function Row(p: {
  index: number; value: string; result: Result; color: string; graph: boolean; active: boolean;
  onFocus: () => void; onChange: (v: string) => void; onEnter: () => void; onRemove?: () => void;
  refFn: (el: HTMLInputElement | null) => void;
}) {
  const t = useT();
  const r = p.result;
  const drawn = r.kind === "graph" || r.kind === "implicit";
  return (
    <li className={`flex items-start gap-2 border-b border-border px-3 py-1.5 ${p.active ? "bg-muted" : ""}`}>
      <span
        aria-hidden
        className="mt-3 size-3 shrink-0 rounded-full border border-border"
        style={{ background: p.graph && drawn ? p.color : "transparent" }}
      />
      <div className="min-w-0 flex-1">
        <input
          ref={p.refFn}
          value={p.value}
          onFocus={p.onFocus}
          onChange={(e) => p.onChange(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); p.onEnter(); } }}
          aria-label={t("calc.line", { n: p.index + 1 })}
          dir="ltr"
          inputMode="text"
          autoCapitalize="none" autoCorrect="off" spellCheck={false} autoComplete="off"
          placeholder={p.index === 0 ? t("calc.placeholder") : ""}
          className="min-h-11 w-full bg-transparent text-lg outline-none"
        />
        <Answer r={r} typed={p.value.trim() !== ""} />
      </div>
      {p.onRemove && (
        <button onClick={p.onRemove} aria-label={t("calc.removeLine", { n: p.index + 1 })} className="grid min-h-11 min-w-9 place-items-center text-muted-foreground">×</button>
      )}
    </li>
  );
}

function Answer({ r, typed }: { r: Result; typed: boolean }) {
  const t = useT();
  if (!typed || r.kind === "empty") return null;
  if (r.kind === "error") return <p className="pb-1 text-sm text-muted-foreground">{r.message}</p>;
  if (r.kind === "value") {
    const frac = toFraction(r.value);
    return (
      <p className="pb-1 text-base font-semibold tabular-nums" aria-live="polite" dir="ltr">
        {r.name ? `${r.name} = ` : "= "}{formatNumber(r.value)}
        {frac && <span className="ms-2 font-normal text-muted-foreground">({formatNumber(frac.n).replace("−", "−")}/{frac.d})</span>}
      </p>
    );
  }
  if (r.kind === "truth") return <p className="pb-1 text-base font-semibold">{r.value ? t("calc.true") : t("calc.false")}</p>;
  return <p className="pb-1 text-sm text-muted-foreground">{t("calc.drawn")}</p>;
}

// ---------- graph ----------

function GraphView({ results, view, setView }: { results: Result[]; view: View; setView: (v: View) => void }) {
  const t = useT();
  const canvas = useRef<HTMLCanvasElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ w: 300, h: 220 });

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setSize({ w: Math.max(120, el.clientWidth), h: Math.max(120, el.clientHeight) }));
    ro.observe(el);
    setSize({ w: Math.max(120, el.clientWidth), h: Math.max(120, el.clientHeight) });
    return () => ro.disconnect();
  }, []);

  const xr = [view.cx - view.w / 2, view.cx + view.w / 2] as const;
  const h = view.w * (size.h / size.w);
  const yr = [view.cy - h / 2, view.cy + h / 2] as const;

  const points = useMemo(() => {
    const graphs = results.map((r, i) => ({ r, i })).filter((x) => x.r.kind === "graph") as
      { r: Extract<Result, { kind: "graph" }>; i: number }[];
    const pts: { line: number; p: Point }[] = [];
    for (const g of graphs) {
      if (g.r.rel !== "=") continue;
      for (const p of keyPoints(g.r.f, xr[0], xr[1])) pts.push({ line: g.i, p });
    }
    const eq = graphs.filter((g) => g.r.rel === "=");
    for (let a = 0; a < eq.length; a++) {
      for (let b = a + 1; b < eq.length; b++) {
        for (const p of intersections(eq[a].r.f, eq[b].r.f, xr[0], xr[1])) pts.push({ line: eq[a].i, p });
      }
    }
    const seen = new Set<string>();
    return pts.filter(({ p }) => {
      const k = `${p.x.toFixed(5)},${p.y.toFixed(5)}`;
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    }).slice(0, 30);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [results, view.cx, view.w]);

  const draw = useCallback(() => {
    const c = canvas.current;
    if (!c) return;
    const dpr = window.devicePixelRatio || 1;
    c.width = size.w * dpr;
    c.height = size.h * dpr;
    const g = c.getContext("2d");
    if (!g) return;
    g.scale(dpr, dpr);
    const style = getComputedStyle(c);
    const ink = style.color;
    g.fillStyle = "#ffffff";
    g.fillRect(0, 0, size.w, size.h);
    const sx = (x: number) => ((x - xr[0]) / view.w) * size.w;
    const sy = (y: number) => size.h - ((y - yr[0]) / h) * size.h;
    const step = gridStep(view.w, Math.max(4, size.w / 45));
    const ystep = gridStep(h, Math.max(3, size.h / 45));

    g.lineWidth = 1;
    g.strokeStyle = "#e3e3e3";
    g.fillStyle = "#555";
    g.font = "11px system-ui, sans-serif";
    for (let x = Math.ceil(xr[0] / step) * step; x <= xr[1]; x += step) {
      g.beginPath(); g.moveTo(sx(x), 0); g.lineTo(sx(x), size.h); g.stroke();
    }
    for (let y = Math.ceil(yr[0] / ystep) * ystep; y <= yr[1]; y += ystep) {
      g.beginPath(); g.moveTo(0, sy(y)); g.lineTo(size.w, sy(y)); g.stroke();
    }
    g.strokeStyle = "#444";
    const ax = Math.min(Math.max(sx(0), 0), size.w);
    const ay = Math.min(Math.max(sy(0), 0), size.h);
    g.beginPath(); g.moveTo(0, ay); g.lineTo(size.w, ay); g.moveTo(ax, 0); g.lineTo(ax, size.h); g.stroke();
    for (let x = Math.ceil(xr[0] / step) * step; x <= xr[1]; x += step) {
      if (Math.abs(x) < step / 2) continue;
      g.fillText(formatNumber(Number(x.toFixed(6)), 6), sx(x) + 2, Math.min(ay + 12, size.h - 3));
    }
    for (let y = Math.ceil(yr[0] / ystep) * ystep; y <= yr[1]; y += ystep) {
      if (Math.abs(y) < ystep / 2) continue;
      g.fillText(formatNumber(Number(y.toFixed(6)), 6), Math.min(ax + 3, size.w - 28), sy(y) - 2);
    }

    results.forEach((r, i) => {
      const col = COLORS[i % COLORS.length];
      g.strokeStyle = col;
      g.fillStyle = col;
      g.lineWidth = 2;
      if (r.kind === "graph") {
        const n = Math.ceil(size.w * 1.5);
        if (r.rel !== "=") {
          g.globalAlpha = 0.18;
          const above = r.rel === ">" || r.rel === ">=";
          for (let px = 0; px < size.w; px += 2) {
            const y = r.f(xr[0] + ((px + 1) / size.w) * view.w);
            if (!Number.isFinite(y)) continue;
            const py = Math.min(Math.max(sy(y), -5), size.h + 5);
            if (above) g.fillRect(px, 0, 2, Math.max(0, py)); else g.fillRect(px, py, 2, size.h - py);
          }
          g.globalAlpha = 1;
          if (r.rel === "<" || r.rel === ">") g.setLineDash([6, 5]);
        }
        g.beginPath();
        let pen = false, prev = NaN;
        for (let k = 0; k <= n; k++) {
          const x = xr[0] + (k / n) * view.w;
          const y = r.f(x);
          const py = sy(y);
          // Lift the pen across gaps and big jumps (asymptotes) so no false vertical line is drawn.
          if (!Number.isFinite(y) || Math.abs(py) > 1e5 || (pen && Math.abs(py - prev) > size.h * 1.5)) { pen = false; prev = NaN; continue; }
          if (!pen) { g.moveTo(sx(x), py); pen = true; } else g.lineTo(sx(x), py);
          prev = py;
        }
        g.stroke();
        g.setLineDash([]);
      } else if (r.kind === "implicit") {
        const cell = 3;
        const cols = Math.ceil(size.w / cell) + 1, rows = Math.ceil(size.h / cell) + 1;
        const val = (ix: number, iy: number) => r.F(xr[0] + (ix * cell / size.w) * view.w, yr[1] - (iy * cell / size.h) * h);
        let top = Array.from({ length: cols }, (_, ix) => val(ix, 0));
        for (let iy = 0; iy < rows - 1; iy++) {
          const bot = Array.from({ length: cols }, (_, ix) => val(ix, iy + 1));
          for (let ix = 0; ix < cols - 1; ix++) {
            const v = [top[ix], top[ix + 1], bot[ix], bot[ix + 1]];
            if (v.some((q) => !Number.isFinite(q))) continue;
            const crosses = Math.min(...v) <= 0 && Math.max(...v) >= 0;
            if (r.rel === "=") {
              // Skip cells where the value only blows up (no real sign change near a pole).
              if (crosses && Math.max(...v.map(Math.abs)) < 4 * (view.w / size.w) * cell * 40) g.fillRect(ix * cell, iy * cell, cell, cell);
            } else {
              const inside = r.rel === "<" || r.rel === "<=" ? v[0] <= 0 : v[0] >= 0;
              if (inside) { g.globalAlpha = 0.18; g.fillRect(ix * cell, iy * cell, cell, cell); g.globalAlpha = 1; }
              else if (crosses) { g.globalAlpha = 0.5; g.fillRect(ix * cell, iy * cell, cell, cell); g.globalAlpha = 1; }
            }
          }
          top = bot;
        }
      }
    });

    g.fillStyle = ink;
    for (const { p } of points) {
      g.beginPath(); g.arc(sx(p.x), sy(p.y), 3.5, 0, Math.PI * 2); g.fillStyle = "#fff"; g.fill();
      g.strokeStyle = "#222"; g.lineWidth = 1.5; g.stroke();
    }
  }, [results, size, view, points, h, xr, yr]);

  useEffect(draw, [draw]);

  // Drag to move, wheel / buttons / two fingers to zoom.
  const drag = useRef<{ x: number; y: number; v: View } | null>(null);
  const pinch = useRef<{ d: number; w: number } | null>(null);
  const touches = useRef(new Map<number, { x: number; y: number }>());
  const zoom = (f: number) => setView({ ...view, w: Math.min(2000, Math.max(0.05, view.w * f)) });

  return (
    <div className="border-b border-border">
      <div ref={box} className="relative h-44 w-full touch-none select-none sm:h-64">
        <canvas
          ref={canvas}
          role="img"
          aria-label={t("calc.graphLabel")}
          className="size-full cursor-grab text-black"
          style={{ width: "100%", height: "100%" }}
          onPointerDown={(e) => {
            (e.target as Element).setPointerCapture(e.pointerId);
            touches.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
            if (touches.current.size === 2) {
              const [a, b] = [...touches.current.values()];
              pinch.current = { d: Math.hypot(a.x - b.x, a.y - b.y), w: view.w };
              drag.current = null;
            } else drag.current = { x: e.clientX, y: e.clientY, v: view };
          }}
          onPointerMove={(e) => {
            if (touches.current.has(e.pointerId)) touches.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
            if (pinch.current && touches.current.size === 2) {
              const [a, b] = [...touches.current.values()];
              const d = Math.hypot(a.x - b.x, a.y - b.y);
              if (d > 0) setView({ ...view, w: Math.min(2000, Math.max(0.05, pinch.current.w * (pinch.current.d / d))) });
            } else if (drag.current) {
              const d = drag.current;
              setView({ ...d.v, cx: d.v.cx - ((e.clientX - d.x) / size.w) * d.v.w, cy: d.v.cy + ((e.clientY - d.y) / size.h) * (d.v.w * size.h / size.w) });
            }
          }}
          onPointerUp={(e) => { touches.current.delete(e.pointerId); drag.current = null; pinch.current = null; }}
          onPointerCancel={(e) => { touches.current.delete(e.pointerId); drag.current = null; pinch.current = null; }}
          onWheel={(e) => zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15)}
        />
        <div className="absolute end-2 top-2 flex flex-col gap-1">
          <button aria-label={t("calc.zoomIn")} onClick={() => zoom(1 / 1.4)} className="grid size-10 place-items-center rounded-md border border-border bg-card text-lg font-semibold text-foreground">+</button>
          <button aria-label={t("calc.zoomOut")} onClick={() => zoom(1.4)} className="grid size-10 place-items-center rounded-md border border-border bg-card text-lg font-semibold text-foreground">−</button>
          <button aria-label={t("calc.resetView")} onClick={() => setView({ cx: 0, cy: 0, w: 20 })} className="grid h-10 min-w-10 place-items-center rounded-md border border-border bg-card px-2 text-xs font-semibold text-foreground">{t("calc.reset")}</button>
        </div>
      </div>
      {points.length > 0 && (
        <p className="max-h-14 overflow-y-auto px-3 py-1 text-xs text-muted-foreground" aria-label={t("calc.pointsLabel")}>
          {t("calc.points")} <span dir="ltr">{points.map(({ p }) => formatPoint(p)).join("  ")}</span>
        </p>
      )}
    </div>
  );
}
