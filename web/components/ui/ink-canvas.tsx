"use client";
// The ink canvas (B12): where pupils write with a pencil, a finger or a mouse. Format and rules
// are in lib/ink.ts. Behaviour:
// - low latency: the live stroke is drawn on its own layer from coalesced and predicted pointer
//   events; finished strokes are drawn once on the base layer;
// - pressure and tilt from the pen; palm rejection once a pen is seen (fingers then pan and pinch);
// - tools: pen, highlighter, eraser (also the pen's back end), lasso to select and move;
// - undo and redo; keyboard shortcuts while the canvas has focus (P, H, E, L, Ctrl/Cmd+Z);
// - zoom with two fingers, Ctrl/Cmd + wheel, or the zoom buttons;
// - accessible: the canvas has a name and a live stroke count, and every task that offers ink
//   also offers typing and voice (see InkAnswer), so nobody depends on the pencil.
import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent as ReactKeyboardEvent, type ReactNode } from "react";
import { Eraser, Highlighter, Lasso, Minus, PenLine, Plus, Redo2, Trash2, Undo2 } from "lucide-react";
import {
  addStroke, emptyHistory, eraseStrokes, moveStrokes, pointerIntent, record, redo, simplify, smooth,
  strokeBounds, strokesHit, strokesInLasso, undo, visibleStrokes, widthAt,
  type InkColour, type InkDocument, type InkHistory, type InkInput, type InkPoint, type InkStroke,
} from "@/lib/ink";
import { matches } from "@/lib/shortcuts";
import { useT } from "@/components/i18n-provider";
import { IconBtn, LiveStatus } from "@/components/ui/primitives";
import { usePreferences } from "@/components/ui/preferences";

type Tool = "pen" | "highlighter" | "eraser" | "lasso";
const COLOURS: InkColour[] = ["ink", "blue", "red", "green"];
const ERASER_RADIUS = 10;
const MIN_ZOOM = 0.5;
const MAX_ZOOM = 4;

const newId = () => (typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `s${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`);

function cssColour(el: Element, colour: InkColour): string {
  return getComputedStyle(el).getPropertyValue(`--ink-${colour}`).trim() || "#888";
}

function drawStroke(ctx: CanvasRenderingContext2D, s: InkStroke, colour: string) {
  const pts = s.points;
  if (pts.length === 0) return;
  ctx.strokeStyle = colour;
  ctx.fillStyle = colour;
  ctx.lineCap = s.tool === "highlighter" ? "square" : "round";
  ctx.lineJoin = "round";
  ctx.globalCompositeOperation = s.tool === "highlighter" ? "multiply" : "source-over";
  if (pts.length === 1) {
    ctx.beginPath();
    ctx.arc(pts[0].x, pts[0].y, widthAt(s, pts[0].p) / 2, 0, Math.PI * 2);
    ctx.fill();
    return;
  }
  // Variable width: short segments, each with the width at its start point.
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i];
    ctx.lineWidth = widthAt(s, (a.p + b.p) / 2);
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
  }
  ctx.globalCompositeOperation = "source-over";
}

export type InkCanvasProps = {
  value: InkDocument;
  onChange: (doc: InkDocument) => void;
  /** Accessible name, for example "Your working for question 3". */
  label: string;
  readOnly?: boolean;
  /** Visible height in CSS px; the document can be taller and scrolls/zooms. */
  height?: number;
  /** Drawn under the ink and ignored by the pen, for example a letter to trace over. */
  underlay?: ReactNode;
};

export function InkCanvas({ value, onChange, label, readOnly, height = 420, underlay }: InkCanvasProps) {
  const t = useT();
  const { apple } = usePreferences();
  const wrap = useRef<HTMLDivElement>(null);
  const base = useRef<HTMLCanvasElement>(null);
  const live = useRef<HTMLCanvasElement>(null);
  const [tool, setTool] = useState<Tool>("pen");
  const [colour, setColour] = useState<InkColour>("ink");
  const [history, setHistory] = useState<InkHistory>(emptyHistory);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [selection, setSelection] = useState<string[]>([]);
  const [status, setStatus] = useState("");
  const penSeen = useRef(false);
  const docRef = useRef(value);
  docRef.current = value;

  // Live gesture state, kept out of React for speed.
  const g = useRef<{
    mode: "draw" | "erase" | "lasso" | "move" | "navigate" | null;
    stroke: InkStroke | null;
    t0: number;
    lasso: { x: number; y: number }[];
    moveFrom: { x: number; y: number } | null;
    erased: string[];
    touches: Map<number, { x: number; y: number }>;
    pinch: { dist: number; zoom: number; mid: { x: number; y: number }; pan: { x: number; y: number } } | null;
  }>({ mode: null, stroke: null, t0: 0, lasso: [], moveFrom: null, erased: [], touches: new Map(), pinch: null });

  const docStart = useMemo(() => Date.parse(value.createdAt), [value.createdAt]);

  // Size the canvases for the device pixel ratio.
  const size = useCallback(() => {
    const w = wrap.current;
    if (!w) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 3);
    for (const c of [base.current, live.current]) {
      if (!c) continue;
      c.width = Math.round(w.clientWidth * dpr);
      c.height = Math.round(height * dpr);
      c.style.width = `${w.clientWidth}px`;
      c.style.height = `${height}px`;
    }
  }, [height]);

  const transform = useCallback((ctx: CanvasRenderingContext2D) => {
    const dpr = Math.min(window.devicePixelRatio || 1, 3);
    ctx.setTransform(dpr * zoom, 0, 0, dpr * zoom, dpr * pan.x, dpr * pan.y);
  }, [zoom, pan]);

  const redraw = useCallback(() => {
    const c = base.current;
    const ctx = c?.getContext("2d");
    if (!c || !ctx) return;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, c.width, c.height);
    transform(ctx);
    const sel = new Set(selection);
    for (const s of visibleStrokes(value)) {
      drawStroke(ctx, s, cssColour(c, s.colour));
      if (sel.has(s.id)) {
        const b = strokeBounds(s);
        ctx.save();
        ctx.setLineDash([4 / zoom, 4 / zoom]);
        ctx.lineWidth = 1 / zoom;
        ctx.strokeStyle = getComputedStyle(c).getPropertyValue("--ring").trim();
        ctx.strokeRect(b.x, b.y, b.w, b.h);
        ctx.restore();
      }
    }
  }, [value, transform, selection, zoom]);

  useEffect(() => {
    size();
    redraw();
    const ro = new ResizeObserver(() => { size(); redraw(); });
    if (wrap.current) ro.observe(wrap.current);
    return () => ro.disconnect();
  }, [size, redraw]);

  // Redraw when the theme changes (ink colours are tokens).
  useEffect(() => {
    const mo = new MutationObserver(redraw);
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme", "data-contrast"] });
    return () => mo.disconnect();
  }, [redraw]);

  const toPage = (e: { clientX: number; clientY: number }) => {
    const r = live.current!.getBoundingClientRect();
    return { x: (e.clientX - r.left - pan.x) / zoom, y: (e.clientY - r.top - pan.y) / zoom };
  };

  const clearLive = () => {
    const c = live.current;
    const ctx = c?.getContext("2d");
    if (c && ctx) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, c.width, c.height); }
  };

  const drawLive = (predicted: InkPoint[] = []) => {
    const c = live.current;
    const ctx = c?.getContext("2d");
    const s = g.current.stroke;
    if (!c || !ctx) return;
    clearLive();
    transform(ctx);
    if (s) drawStroke(ctx, { ...s, points: [...s.points, ...predicted] }, cssColour(c, s.colour));
    if (g.current.mode === "lasso" && g.current.lasso.length > 1) {
      ctx.setLineDash([6 / zoom, 6 / zoom]);
      ctx.lineWidth = 1.5 / zoom;
      ctx.strokeStyle = getComputedStyle(c).getPropertyValue("--ring").trim();
      ctx.beginPath();
      g.current.lasso.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
      ctx.stroke();
      ctx.setLineDash([]);
    }
  };

  const commit = (doc: InkDocument, action: Parameters<typeof record>[1] | null) => {
    onChange(doc);
    if (action) setHistory((h) => record(h, action));
  };

  const pointFrom = (e: PointerEvent): InkPoint => {
    const p = toPage(e);
    const pt: InkPoint = { x: p.x, y: p.y, p: e.pointerType === "pen" ? e.pressure || 0.5 : 0.5, t: performance.now() - g.current.t0 };
    if (e.pointerType === "pen" && (e.tiltX || e.tiltY)) Object.assign(pt, { tiltX: e.tiltX, tiltY: e.tiltY });
    return pt;
  };

  const onPointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (readOnly) return;
    const native = e.nativeEvent;
    if (e.pointerType === "pen") penSeen.current = true;
    if (e.pointerType === "touch") g.current.touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    // Two fingers: pinch to zoom, whatever the tool.
    if (g.current.touches.size === 2) {
      const [a, b] = [...g.current.touches.values()];
      g.current.mode = "navigate";
      g.current.stroke = null;
      clearLive();
      g.current.pinch = { dist: Math.hypot(a.x - b.x, a.y - b.y), zoom, mid: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, pan };
      return;
    }
    const intent = pointerIntent(native, penSeen.current, tool);
    if (intent === "ignore") return;
    e.currentTarget.setPointerCapture(e.pointerId);
    const p = toPage(native);
    if (intent === "navigate") {
      g.current.mode = "navigate";
      g.current.moveFrom = { x: e.clientX, y: e.clientY };
      return;
    }
    if (intent === "erase") {
      g.current.mode = "erase";
      g.current.erased = [];
      eraseAt(p.x, p.y);
      return;
    }
    if (tool === "lasso") {
      const sel = visibleStrokes(docRef.current).filter((s) => selection.includes(s.id));
      const inside = sel.some((s) => { const b = strokeBounds(s); return p.x >= b.x && p.x <= b.x + b.w && p.y >= b.y && p.y <= b.y + b.h; });
      if (inside) {
        g.current.mode = "move";
        g.current.moveFrom = p;
      } else {
        g.current.mode = "lasso";
        g.current.lasso = [p];
        setSelection([]);
      }
      return;
    }
    g.current.mode = "draw";
    g.current.t0 = performance.now();
    g.current.stroke = {
      id: newId(), tool: tool === "highlighter" ? "highlighter" : "pen",
      colour: tool === "highlighter" ? "highlight" : colour,
      width: tool === "highlighter" ? 16 : 2.4,
      input: (e.pointerType as InkInput) ?? "mouse",
      start: Math.max(0, Date.now() - docStart),
      points: [pointFrom(native)],
    };
    drawLive();
  };

  const eraseAt = (x: number, y: number) => {
    const hit = strokesHit(docRef.current, x, y, ERASER_RADIUS / zoom).filter((id) => !g.current.erased.includes(id));
    if (hit.length === 0) return;
    g.current.erased.push(...hit);
    const next = eraseStrokes(docRef.current, hit);
    docRef.current = next;
    onChange(next);
  };

  const onPointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const native = e.nativeEvent;
    if (e.pointerType === "touch" && g.current.touches.has(e.pointerId)) g.current.touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const mode = g.current.mode;
    if (!mode) return;
    if (mode === "navigate") {
      if (g.current.pinch && g.current.touches.size === 2) {
        const [a, b] = [...g.current.touches.values()];
        const pz = g.current.pinch;
        const nz = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, (pz.zoom * Math.hypot(a.x - b.x, a.y - b.y)) / pz.dist));
        const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
        setZoom(nz);
        setPan({ x: pz.pan.x + (mid.x - pz.mid.x), y: pz.pan.y + (mid.y - pz.mid.y) });
      } else if (g.current.moveFrom) {
        const from = g.current.moveFrom;
        setPan((cur) => ({ x: cur.x + e.clientX - from.x, y: cur.y + e.clientY - from.y }));
        g.current.moveFrom = { x: e.clientX, y: e.clientY };
      }
      return;
    }
    const p = toPage(native);
    if (mode === "erase") { eraseAt(p.x, p.y); return; }
    if (mode === "lasso") { g.current.lasso.push(p); drawLive(); return; }
    if (mode === "move") return;
    const s = g.current.stroke;
    if (!s) return;
    const events = typeof native.getCoalescedEvents === "function" ? native.getCoalescedEvents() : [native];
    for (const ce of events.length ? events : [native]) s.points.push(pointFrom(ce));
    const predicted = typeof native.getPredictedEvents === "function" ? native.getPredictedEvents().map(pointFrom) : [];
    drawLive(predicted);
  };

  const onPointerUp = (e: React.PointerEvent<HTMLCanvasElement>) => {
    g.current.touches.delete(e.pointerId);
    if (g.current.touches.size < 2) g.current.pinch = null;
    const mode = g.current.mode;
    g.current.mode = null;
    if (mode === "erase" && g.current.erased.length) {
      setHistory((h) => record(h, { kind: "erase", strokeIds: g.current.erased }));
      setStatus(t("b12.ink.erased", { n: g.current.erased.length }));
    }
    if (mode === "lasso") {
      const ids = strokesInLasso(docRef.current, g.current.lasso);
      g.current.lasso = [];
      setSelection(ids);
      clearLive();
      if (ids.length) setStatus(t("b12.ink.selected", { n: ids.length }));
    }
    if (mode === "move" && g.current.moveFrom) {
      const p = toPage(e.nativeEvent);
      const dx = p.x - g.current.moveFrom.x, dy = p.y - g.current.moveFrom.y;
      g.current.moveFrom = null;
      if (Math.hypot(dx, dy) > 1) {
        const { doc, movedIds } = moveStrokes(docRef.current, selection, dx, dy, newId);
        commit(doc, null);
        setHistory((h) => record(record(h, { kind: "erase", strokeIds: selection }), { kind: "add", strokeId: movedIds[0] }));
        setSelection(movedIds);
      }
    }
    if (mode === "draw" && g.current.stroke) {
      const s = g.current.stroke;
      g.current.stroke = null;
      const done = { ...s, points: smooth(simplify(s.points)) };
      clearLive();
      commit(addStroke(docRef.current, done), { kind: "add", strokeId: done.id });
    }
  };

  const doUndo = () => { const r = undo(docRef.current, history, newId); setHistory(r.history); onChange(r.doc); setSelection([]); };
  const doRedo = () => { const r = redo(docRef.current, history, newId); setHistory(r.history); onChange(r.doc); };
  const deleteSelection = () => {
    if (!selection.length) return;
    commit(eraseStrokes(docRef.current, selection), { kind: "erase", strokeIds: selection });
    setSelection([]);
  };
  const clearAll = () => {
    const ids = visibleStrokes(docRef.current).map((s) => s.id);
    if (!ids.length) return;
    commit(eraseStrokes(docRef.current, ids), { kind: "erase", strokeIds: ids });
    setStatus(t("b12.ink.cleared"));
  };
  const zoomBy = (f: number) => setZoom((z) => Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, z * f)));

  // Shortcuts apply while focus is inside this canvas, so two canvases on a page never clash.
  const onKeyDown = (e: ReactKeyboardEvent<HTMLDivElement>) => {
    const k = e.nativeEvent;
    if (matches(k, "mod+shift+z", apple)) { e.preventDefault(); doRedo(); return; }
    if (matches(k, "mod+z", apple)) { e.preventDefault(); doUndo(); return; }
    if ((e.target as HTMLElement).tagName === "INPUT") return;
    const map: Record<string, Tool> = { p: "pen", h: "highlighter", e: "eraser", l: "lasso" };
    if (!e.metaKey && !e.ctrlKey && !e.altKey && map[e.key.toLowerCase()]) { e.preventDefault(); setTool(map[e.key.toLowerCase()]); }
    if ((e.key === "Delete" || e.key === "Backspace") && selection.length) { e.preventDefault(); deleteSelection(); }
    if (e.key === "Escape") setSelection([]);
  };

  const count = visibleStrokes(value).length;
  const tools: { v: Tool; icon: typeof PenLine; key: string }[] = [
    { v: "pen", icon: PenLine, key: "b12.ink.pen" },
    { v: "highlighter", icon: Highlighter, key: "b12.ink.highlighter" },
    { v: "eraser", icon: Eraser, key: "b12.ink.eraser" },
    { v: "lasso", icon: Lasso, key: "b12.ink.lasso" },
  ];

  return (
    <div role="group" aria-label={label} onKeyDown={onKeyDown} className="flex flex-col gap-2">
      {!readOnly && (
        <div role="toolbar" aria-label={t("b12.ink.tools")} className="glass sticky top-20 z-10 flex flex-wrap items-center gap-1 self-start rounded-full p-1">
          {tools.map(({ v, icon: Icon, key }) => (
            <IconBtn key={v} label={t(key)} pressed={tool === v} onClick={() => setTool(v)}><Icon aria-hidden className="size-5" /></IconBtn>
          ))}
          <span aria-hidden className="mx-1 h-6 w-px bg-hairline" />
          {COLOURS.map((c) => (
            <IconBtn key={c} label={t(`b12.ink.colour.${c}`)} pressed={colour === c && tool === "pen"} onClick={() => { setColour(c); setTool("pen"); }}>
              <span aria-hidden className="size-5 rounded-full border border-border" style={{ background: `var(--ink-${c})` }} />
            </IconBtn>
          ))}
          <span aria-hidden className="mx-1 h-6 w-px bg-hairline" />
          <IconBtn label={t("b12.ink.undo")} onClick={doUndo} disabled={!history.done.length}><Undo2 aria-hidden className="size-5" /></IconBtn>
          <IconBtn label={t("b12.ink.redo")} onClick={doRedo} disabled={!history.undone.length}><Redo2 aria-hidden className="size-5" /></IconBtn>
          <IconBtn label={t("b12.ink.zoomOut")} onClick={() => zoomBy(1 / 1.25)}><Minus aria-hidden className="size-5" /></IconBtn>
          <button type="button" className="target rounded-full px-2 text-sm tabular-nums text-muted-foreground" onClick={() => { setZoom(1); setPan({ x: 0, y: 0 }); }} aria-label={t("b12.ink.zoomReset")}>
            <span dir="ltr">{Math.round(zoom * 100)}%</span>
          </button>
          <IconBtn label={t("b12.ink.zoomIn")} onClick={() => zoomBy(1.25)}><Plus aria-hidden className="size-5" /></IconBtn>
          {selection.length > 0 ? (
            <IconBtn label={t("b12.ink.deleteSelection")} tone="danger" onClick={deleteSelection}><Trash2 aria-hidden className="size-5" /></IconBtn>
          ) : (
            <IconBtn label={t("b12.ink.clear")} onClick={clearAll} disabled={!count}><Trash2 aria-hidden className="size-5" /></IconBtn>
          )}
        </div>
      )}
      <div
        ref={wrap}
        tabIndex={0}
        data-background={value.background}
        className="ink-paper ink-surface relative overflow-hidden rounded-[var(--radius-md)] border border-border"
        style={{ height }}
        onWheel={(e) => { if (e.ctrlKey || e.metaKey) { e.preventDefault(); zoomBy(e.deltaY < 0 ? 1.1 : 1 / 1.1); } }}
      >
        {underlay && <div aria-hidden className="pointer-events-none absolute inset-0">{underlay}</div>}
        <canvas ref={base} aria-hidden className="absolute inset-0" />
        <canvas
          ref={live}
          role="img"
          aria-label={t("b12.ink.canvasLabel", { label, n: count })}
          className={`absolute inset-0 ${tool === "eraser" ? "cursor-cell" : tool === "lasso" ? "cursor-crosshair" : "cursor-crosshair"}`}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerCancel={onPointerUp}
          onContextMenu={(e) => e.preventDefault()}
        />
      </div>
      <LiveStatus>{status}</LiveStatus>
    </div>
  );
}

/** Keep an ink document on this device while offline, keyed by task; returns [doc, setDoc, savedAt]. */
export function useInkDraft(key: string, make: () => InkDocument) {
  const storageKey = `rasikh.ink.${key}`;
  const [doc, setDoc] = useState<InkDocument>(make);
  const [savedAt, setSavedAt] = useState<string | null>(null);
  useEffect(() => {
    const raw = localStorage.getItem(storageKey);
    if (!raw) return;
    import("@/lib/ink").then(({ parseInk }) => {
      try { setDoc(parseInk(raw)); } catch { /* a broken draft is ignored, never shown half-parsed */ }
    });
  }, [storageKey]);
  const update = useCallback((next: InkDocument) => {
    setDoc(next);
    import("@/lib/ink").then(({ serialiseInk }) => {
      try {
        localStorage.setItem(storageKey, serialiseInk(next));
        setSavedAt(next.updatedAt);
      } catch { /* storage full: the parent still has the document in memory */ }
    });
  }, [storageKey]);
  return [doc, update, savedAt] as const;
}
