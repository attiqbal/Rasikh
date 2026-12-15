// Rasikh ink: the stroke format every stream uses for handwriting (B12, BUILD_2031.md
// "Tablet and pencil first"). Ink is the record of a pupil's working, so this format is stable,
// versioned and plain JSON: B3 stores submissions in it, B7 keeps supervised answers in it, B8
// syncs it offline, B9 and B11 read it. Files are stored through `contracts.files` with the
// content type INK_CONTENT_TYPE. Handwriting is personal data: it is covered by the privacy
// export and erase hook like any other pupil work.
//
// Design rules
// - Vector, not pixels: points in page units (CSS pixels at zoom 1), so ink can be replayed,
//   zoomed, re-rendered in another theme and read by recognition without loss.
// - Append-only strokes with tombstones for erasing, so two devices that worked offline merge
//   without losing a stroke and without silent overwrites.
// - Small: coordinates are kept to 0.1 px, pressure to 0.01, time to whole milliseconds.
// - No marks, scores or recognition results inside an ink document. Recognised text lives beside
//   it as a confirmed transcript (lib/handwriting.ts), never as a judgement.

export const INK_FORMAT = "rasikh.ink/v1";
export const INK_CONTENT_TYPE = "application/vnd.rasikh.ink+json";

export type InkInput = "pen" | "touch" | "mouse";
export type InkTool = "pen" | "highlighter";
/** Colours are design-token names, not hex, so ink stays legible in light, dark and high contrast. */
export type InkColour = "ink" | "blue" | "red" | "green" | "highlight";
export type InkBackground = "blank" | "lines" | "arabicLines" | "grid" | "dots";

/** One sampled point: x, y in page units; p pressure 0..1; t ms since the stroke began. Tilt is optional. */
export type InkPoint = { x: number; y: number; p: number; t: number; tiltX?: number; tiltY?: number };

export type InkStroke = {
  id: string;
  tool: InkTool;
  colour: InkColour;
  /** Base width in page units; pressure scales it between 0.5x and 1.5x. */
  width: number;
  input: InkInput;
  /** ms since the document was created, so a teacher can replay the working in order. */
  start: number;
  points: InkPoint[];
};

export type InkDocument = {
  format: typeof INK_FORMAT;
  id: string;
  width: number;
  height: number;
  /** Writing direction and language of the task, so recognition and replay know the line order. */
  dir: "rtl" | "ltr";
  lang: string;
  background: InkBackground;
  /** A file from contracts.files drawn under the ink (a worksheet page), if any. */
  backgroundFileId?: string;
  strokes: InkStroke[];
  /** Ids of erased strokes. Kept so an offline device cannot bring an erased stroke back. */
  erased: string[];
  createdAt: string;
  updatedAt: string;
};

/** Wire form of a stroke: points packed as [x, y, p, t] or [x, y, p, t, tiltX, tiltY]. */
export type PackedStroke = Omit<InkStroke, "points"> & { pts: number[][] };
export type PackedInk = Omit<InkDocument, "strokes"> & { strokes: PackedStroke[] };

const round = (n: number, places: number) => {
  const f = 10 ** places;
  return Math.round(n * f) / f;
};
const clamp = (n: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, n));

export function newInkDocument(opts: {
  id: string;
  width: number;
  height: number;
  dir: "rtl" | "ltr";
  lang: string;
  background?: InkBackground;
  backgroundFileId?: string;
  now?: Date;
}): InkDocument {
  const at = (opts.now ?? new Date()).toISOString();
  return {
    format: INK_FORMAT,
    id: opts.id,
    width: opts.width,
    height: opts.height,
    dir: opts.dir,
    lang: opts.lang,
    background: opts.background ?? "blank",
    ...(opts.backgroundFileId ? { backgroundFileId: opts.backgroundFileId } : {}),
    strokes: [],
    erased: [],
    createdAt: at,
    updatedAt: at,
  };
}

/** Strokes that are currently visible (not erased), in drawing order. */
export function visibleStrokes(doc: InkDocument): InkStroke[] {
  const gone = new Set(doc.erased);
  return doc.strokes.filter((s) => !gone.has(s.id));
}

export function addStroke(doc: InkDocument, stroke: InkStroke, now = new Date()): InkDocument {
  if (stroke.points.length === 0 || doc.strokes.some((s) => s.id === stroke.id)) return doc;
  return { ...doc, strokes: [...doc.strokes, stroke], updatedAt: now.toISOString() };
}

export function eraseStrokes(doc: InkDocument, ids: string[], now = new Date()): InkDocument {
  const known = new Set(doc.strokes.map((s) => s.id));
  const add = ids.filter((id) => known.has(id) && !doc.erased.includes(id));
  if (add.length === 0) return doc;
  return { ...doc, erased: [...doc.erased, ...add], updatedAt: now.toISOString() };
}

// ---------------------------------------------------------------------------------------------
// Undo and redo work on actions, so "undo" after an erase brings the strokes back.

export type InkAction = { kind: "add"; strokeId: string } | { kind: "erase"; strokeIds: string[] };
export type InkHistory = { done: InkAction[]; undone: InkAction[] };

export const emptyHistory = (): InkHistory => ({ done: [], undone: [] });

export function record(history: InkHistory, action: InkAction): InkHistory {
  return { done: [...history.done, action], undone: [] };
}

/**
 * Undo the last action. Undoing an add erases that stroke; undoing an erase restores the strokes
 * (removes their tombstones locally; a restored stroke gets a new id on redraw-free restore, so
 * we keep tombstones honest by re-adding copies with fresh ids).
 */
export function undo(doc: InkDocument, history: InkHistory, newId: () => string, now = new Date()) {
  const action = history.done.at(-1);
  if (!action) return { doc, history };
  const rest = { done: history.done.slice(0, -1), undone: [...history.undone, action] };
  if (action.kind === "add") return { doc: eraseStrokes(doc, [action.strokeId], now), history: rest };
  // Tombstones are permanent (they protect merges), so restore by copying the strokes back.
  const byId = new Map(doc.strokes.map((s) => [s.id, s]));
  let next = doc;
  const restored: string[] = [];
  for (const id of action.strokeIds) {
    const s = byId.get(id);
    if (!s) continue;
    const copy = { ...s, id: newId() };
    restored.push(copy.id);
    next = addStroke(next, copy, now);
  }
  // Redo of this undo must erase the copies, not the originals.
  rest.undone[rest.undone.length - 1] = { kind: "erase", strokeIds: restored };
  return { doc: next, history: rest };
}

export function redo(doc: InkDocument, history: InkHistory, newId: () => string, now = new Date()) {
  const action = history.undone.at(-1);
  if (!action) return { doc, history };
  const rest = { done: [...history.done], undone: history.undone.slice(0, -1) };
  if (action.kind === "erase") {
    // Redo of an undone erase: erase the restored copies again.
    rest.done.push(action);
    return { doc: eraseStrokes(doc, action.strokeIds, now), history: rest };
  }
  // Redo of an undone add: bring the stroke back as a copy.
  const s = doc.strokes.find((x) => x.id === action.strokeId);
  if (!s) return { doc, history: rest };
  const copy = { ...s, id: newId() };
  rest.done.push({ kind: "add", strokeId: copy.id });
  return { doc: addStroke(doc, copy, now), history: rest };
}

// ---------------------------------------------------------------------------------------------
// Merging two copies of the same document (offline device and server). Strokes are a union,
// tombstones are a union; nothing is overwritten silently. `bothChanged` tells the screen to show
// the pupil or teacher that work from two devices was combined.

export function mergeInk(a: InkDocument, b: InkDocument): { doc: InkDocument; bothChanged: boolean } {
  if (a.id !== b.id) throw new Error("mergeInk: different documents");
  const ids = new Set(a.strokes.map((s) => s.id));
  const fromB = b.strokes.filter((s) => !ids.has(s.id));
  const aIds = new Set(b.strokes.map((s) => s.id));
  const onlyA = a.strokes.some((s) => !aIds.has(s.id)) || a.erased.some((e) => !b.erased.includes(e));
  const onlyB = fromB.length > 0 || b.erased.some((e) => !a.erased.includes(e));
  const strokes = [...a.strokes, ...fromB].sort((x, y) => x.start - y.start || (x.id < y.id ? -1 : 1));
  const erased = [...new Set([...a.erased, ...b.erased])];
  const updatedAt = a.updatedAt > b.updatedAt ? a.updatedAt : b.updatedAt;
  return { doc: { ...a, strokes, erased, updatedAt }, bothChanged: onlyA && onlyB };
}

// ---------------------------------------------------------------------------------------------
// Packing for storage and the wire.

function packPoint(pt: InkPoint): number[] {
  const base = [round(pt.x, 1), round(pt.y, 1), round(clamp(pt.p, 0, 1), 2), Math.round(pt.t)];
  return pt.tiltX !== undefined || pt.tiltY !== undefined
    ? [...base, Math.round(pt.tiltX ?? 0), Math.round(pt.tiltY ?? 0)]
    : base;
}

function unpackPoint(a: number[]): InkPoint {
  const [x, y, p, t, tiltX, tiltY] = a;
  const pt: InkPoint = { x, y, p, t };
  if (a.length >= 6) Object.assign(pt, { tiltX, tiltY });
  return pt;
}

export function packInk(doc: InkDocument): PackedInk {
  return { ...doc, strokes: doc.strokes.map(({ points, ...s }) => ({ ...s, pts: points.map(packPoint) })) };
}

export function unpackInk(packed: PackedInk): InkDocument {
  return { ...packed, strokes: packed.strokes.map(({ pts, ...s }) => ({ ...s, points: pts.map(unpackPoint) })) };
}

export function serialiseInk(doc: InkDocument): string {
  return JSON.stringify(packInk(doc));
}

const TOOLS: readonly string[] = ["pen", "highlighter"];
const COLOURS: readonly string[] = ["ink", "blue", "red", "green", "highlight"];
const INPUTS: readonly string[] = ["pen", "touch", "mouse"];
const BACKGROUNDS: readonly string[] = ["blank", "lines", "arabicLines", "grid", "dots"];
export const MAX_STROKES = 20000;
export const MAX_POINTS_PER_STROKE = 5000;

/** Parse and check an ink file. Throws a plain Error naming the first problem. */
export function parseInk(text: string): InkDocument {
  const raw: unknown = JSON.parse(text);
  const fail = (why: string): never => {
    throw new Error(`invalid ink: ${why}`);
  };
  if (typeof raw !== "object" || raw === null) fail("not an object");
  const d = raw as Record<string, unknown>;
  if (d.format !== INK_FORMAT) fail(`unknown format ${String(d.format)}`);
  if (typeof d.id !== "string" || !d.id) fail("id");
  if (!(Number(d.width) > 0 && Number(d.height) > 0)) fail("size");
  if (d.dir !== "rtl" && d.dir !== "ltr") fail("dir");
  if (typeof d.lang !== "string") fail("lang");
  if (!BACKGROUNDS.includes(String(d.background))) fail("background");
  if (!Array.isArray(d.strokes) || d.strokes.length > MAX_STROKES) fail("strokes");
  if (!Array.isArray(d.erased) || !d.erased.every((e) => typeof e === "string")) fail("erased");
  for (const s of d.strokes as Record<string, unknown>[]) {
    if (typeof s.id !== "string" || !s.id) fail("stroke id");
    if (!TOOLS.includes(String(s.tool))) fail(`stroke ${String(s.id)} tool`);
    if (!COLOURS.includes(String(s.colour))) fail(`stroke ${String(s.id)} colour`);
    if (!INPUTS.includes(String(s.input))) fail(`stroke ${String(s.id)} input`);
    if (!(Number(s.width) > 0)) fail(`stroke ${String(s.id)} width`);
    if (!Array.isArray(s.pts) || s.pts.length === 0 || s.pts.length > MAX_POINTS_PER_STROKE) fail(`stroke ${String(s.id)} points`);
    for (const p of s.pts as unknown[]) {
      if (!Array.isArray(p) || (p.length !== 4 && p.length !== 6) || !p.every((n) => typeof n === "number" && Number.isFinite(n))) {
        fail(`stroke ${String(s.id)} point`);
      }
    }
  }
  return unpackInk(raw as PackedInk);
}

// ---------------------------------------------------------------------------------------------
// Geometry used by the canvas and by anything that renders ink (teacher view, print, replay).

/** Light smoothing for live ink: an exponential moving average that keeps the pen tip exact. */
export function smooth(points: InkPoint[], factor = 0.5): InkPoint[] {
  if (points.length < 3) return points;
  const out: InkPoint[] = [points[0]];
  for (let i = 1; i < points.length - 1; i++) {
    const prev = out[i - 1];
    const cur = points[i];
    out.push({ ...cur, x: prev.x + (cur.x - prev.x) * factor, y: prev.y + (cur.y - prev.y) * factor });
  }
  out.push(points[points.length - 1]);
  return out;
}

/** Drop points closer than `minDistance` to the last kept one (pens sample at 240 Hz). */
export function simplify(points: InkPoint[], minDistance = 0.75): InkPoint[] {
  if (points.length < 3) return points;
  const out = [points[0]];
  for (let i = 1; i < points.length - 1; i++) {
    const last = out[out.length - 1];
    if (Math.hypot(points[i].x - last.x, points[i].y - last.y) >= minDistance) out.push(points[i]);
  }
  out.push(points[points.length - 1]);
  return out;
}

/** Width at a point: pressure 0..1 maps to 0.5x..1.5x the base width; mouse and touch use 1x. */
export function widthAt(stroke: Pick<InkStroke, "width" | "input" | "tool">, p: number): number {
  if (stroke.tool === "highlighter" || stroke.input !== "pen") return stroke.width;
  return stroke.width * (0.5 + clamp(p, 0, 1));
}

/** SVG path data through the points' midpoints (quadratic curves). Used for print and replay. */
export function strokePath(points: InkPoint[]): string {
  if (points.length === 0) return "";
  const f = (n: number) => String(round(n, 1));
  if (points.length === 1) {
    const { x, y } = points[0];
    return `M${f(x)} ${f(y)}L${f(x + 0.1)} ${f(y)}`;
  }
  let d = `M${f(points[0].x)} ${f(points[0].y)}`;
  for (let i = 1; i < points.length - 1; i++) {
    const mx = (points[i].x + points[i + 1].x) / 2;
    const my = (points[i].y + points[i + 1].y) / 2;
    d += `Q${f(points[i].x)} ${f(points[i].y)} ${f(mx)} ${f(my)}`;
  }
  const last = points[points.length - 1];
  return `${d}L${f(last.x)} ${f(last.y)}`;
}

export type Box = { x: number; y: number; w: number; h: number };

export function strokeBounds(s: InkStroke): Box {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const p of s.points) {
    x0 = Math.min(x0, p.x); y0 = Math.min(y0, p.y); x1 = Math.max(x1, p.x); y1 = Math.max(y1, p.y);
  }
  const pad = s.width;
  return { x: x0 - pad, y: y0 - pad, w: x1 - x0 + 2 * pad, h: y1 - y0 + 2 * pad };
}

/** Ids of visible strokes that the eraser circle at (x, y) touches. Stroke-level erasing. */
export function strokesHit(doc: InkDocument, x: number, y: number, radius: number): string[] {
  return visibleStrokes(doc)
    .filter((s) => s.points.some((p) => Math.hypot(p.x - x, p.y - y) <= radius + s.width / 2))
    .map((s) => s.id);
}

/** Point-in-polygon (even-odd) for the lasso. */
export function inPolygon(x: number, y: number, poly: { x: number; y: number }[]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i], b = poly[j];
    if (a.y > y !== b.y > y && x < ((b.x - a.x) * (y - a.y)) / (b.y - a.y) + a.x) inside = !inside;
  }
  return inside;
}

/** Strokes whose points are mostly (over half) inside the lasso. */
export function strokesInLasso(doc: InkDocument, lasso: { x: number; y: number }[]): string[] {
  if (lasso.length < 3) return [];
  return visibleStrokes(doc)
    .filter((s) => s.points.filter((p) => inPolygon(p.x, p.y, lasso)).length * 2 > s.points.length)
    .map((s) => s.id);
}

/** Move strokes by (dx, dy). Moving is erase-and-redraw so the merge rules stay simple. */
export function moveStrokes(doc: InkDocument, ids: string[], dx: number, dy: number, newId: () => string, now = new Date()) {
  const chosen = visibleStrokes(doc).filter((s) => ids.includes(s.id));
  let next = eraseStrokes(doc, chosen.map((s) => s.id), now);
  const added: string[] = [];
  for (const s of chosen) {
    const copy: InkStroke = { ...s, id: newId(), points: s.points.map((p) => ({ ...p, x: p.x + dx, y: p.y + dy })) };
    added.push(copy.id);
    next = addStroke(next, copy, now);
  }
  return { doc: next, movedIds: added };
}

// ---------------------------------------------------------------------------------------------
// Palm rejection. Once a pen has been seen on this canvas, touch never draws: fingers pan and
// zoom instead, and a resting palm does nothing. Without a pen, one finger draws (KG pupils and
// phones). The pen's back end (button 5, the eraser on Apple Pencil Pro, Surface and Wacom pens)
// switches to the eraser for that stroke only.

export type PointerLike = { pointerType: string; buttons: number; width?: number; height?: number };
export type PointerIntent = "draw" | "erase" | "navigate" | "ignore";

/** A contact patch this large (CSS px) is a palm, not a fingertip. */
export const PALM_SIZE = 40;

export function pointerIntent(e: PointerLike, penSeen: boolean, tool: "pen" | "highlighter" | "eraser" | "lasso"): PointerIntent {
  if (e.pointerType === "pen") {
    if (e.buttons & 32) return "erase";
    return tool === "eraser" ? "erase" : "draw";
  }
  if (e.pointerType === "touch") {
    if ((e.width ?? 0) >= PALM_SIZE || (e.height ?? 0) >= PALM_SIZE) return "ignore";
    if (penSeen) return "navigate";
    return tool === "eraser" ? "erase" : "draw";
  }
  if (e.pointerType === "mouse") {
    if (e.buttons & 2) return "ignore";
    return tool === "eraser" ? "erase" : "draw";
  }
  return "ignore";
}
