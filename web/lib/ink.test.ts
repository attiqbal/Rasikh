// The ink format is shared by B3, B7, B8, B9 and B11, so its rules are pinned here.
import assert from "node:assert/strict";
import { test } from "node:test";
import {
  INK_FORMAT, addStroke, emptyHistory, eraseStrokes, mergeInk, moveStrokes, newInkDocument, parseInk,
  pointerIntent, record, redo, serialiseInk, simplify, smooth, strokePath, strokesHit, strokesInLasso,
  undo, visibleStrokes, widthAt, type InkStroke,
} from "./ink.ts";

const T0 = new Date("2026-12-15T08:00:00Z");
let n = 0;
const id = () => `s${++n}`;
const doc0 = () => newInkDocument({ id: "ink-1", width: 800, height: 600, dir: "rtl", lang: "ar", now: T0 });
const line = (sid: string, x0: number, y: number, x1: number, start = 0): InkStroke => ({
  id: sid, tool: "pen", colour: "ink", width: 2, input: "pen", start,
  points: Array.from({ length: 11 }, (_, i) => ({ x: x0 + ((x1 - x0) * i) / 10, y, p: 0.5, t: i * 4 })),
});

test("a new document is empty, versioned and carries direction and language", () => {
  const d = doc0();
  assert.equal(d.format, INK_FORMAT);
  assert.equal(d.dir, "rtl");
  assert.deepEqual(d.strokes, []);
  assert.equal(d.createdAt, T0.toISOString());
});

test("strokes are append-only; erasing leaves a tombstone", () => {
  let d = addStroke(doc0(), line("a", 0, 10, 100));
  d = addStroke(d, line("a", 0, 10, 100));
  assert.equal(d.strokes.length, 1, "same id is not added twice");
  d = eraseStrokes(d, ["a", "unknown"]);
  assert.deepEqual(d.erased, ["a"]);
  assert.equal(d.strokes.length, 1, "erased strokes stay for merging");
  assert.equal(visibleStrokes(d).length, 0);
});

test("undo and redo of an add and an erase", () => {
  let d = addStroke(doc0(), line("a", 0, 10, 100));
  let h = record(emptyHistory(), { kind: "add", strokeId: "a" });
  ({ doc: d, history: h } = undo(d, h, id));
  assert.equal(visibleStrokes(d).length, 0);
  ({ doc: d, history: h } = redo(d, h, id));
  assert.equal(visibleStrokes(d).length, 1);
  const visible = visibleStrokes(d)[0].id;
  d = eraseStrokes(d, [visible]);
  h = record(h, { kind: "erase", strokeIds: [visible] });
  ({ doc: d, history: h } = undo(d, h, id));
  assert.equal(visibleStrokes(d).length, 1, "undoing an erase restores the stroke");
  ({ doc: d, history: h } = redo(d, h, id));
  assert.equal(visibleStrokes(d).length, 0, "redo erases it again");
  assert.equal(h.undone.length, 0);
});

test("merging two offline copies keeps every stroke and every erase", () => {
  const base = addStroke(doc0(), line("a", 0, 10, 100, 0));
  const tablet = addStroke(base, line("b", 0, 30, 100, 50));
  const laptop = eraseStrokes(addStroke(base, line("c", 0, 50, 100, 40)), ["a"]);
  const { doc, bothChanged } = mergeInk(tablet, laptop);
  assert.deepEqual(doc.strokes.map((s) => s.id), ["a", "c", "b"], "ordered by start time");
  assert.deepEqual(doc.erased, ["a"]);
  assert.equal(bothChanged, true);
  assert.equal(mergeInk(base, tablet).bothChanged, false, "one side unchanged is a fast-forward");
  assert.deepEqual(mergeInk(tablet, laptop).doc.strokes, mergeInk(laptop, tablet).doc.strokes.sort((x, y) => x.start - y.start));
  assert.throws(() => mergeInk(base, { ...base, id: "other" }));
});

test("serialise and parse round trip, with rounding", () => {
  const s = line("a", 0.123, 10.456, 100);
  s.points[0] = { ...s.points[0], tiltX: 12.4, tiltY: -3.6 };
  const d = addStroke(doc0(), s);
  const back = parseInk(serialiseInk(d));
  assert.equal(back.strokes[0].points[0].x, 0.1);
  assert.equal(back.strokes[0].points[0].y, 10.5);
  assert.equal(back.strokes[0].points[0].tiltX, 12);
  assert.equal(back.strokes[0].points[1].tiltX, undefined);
  assert.equal(back.strokes[0].points.length, 11);
});

test("parse rejects bad files", () => {
  const good = JSON.parse(serialiseInk(addStroke(doc0(), line("a", 0, 0, 10))));
  const bad = (patch: (x: typeof good) => void) => {
    const c = structuredClone(good);
    patch(c);
    return JSON.stringify(c);
  };
  assert.throws(() => parseInk(bad((c) => (c.format = "rasikh.ink/v0"))), /format/);
  assert.throws(() => parseInk(bad((c) => (c.dir = "up"))), /dir/);
  assert.throws(() => parseInk(bad((c) => (c.strokes[0].colour = "#ff0000"))), /colour/);
  assert.throws(() => parseInk(bad((c) => (c.strokes[0].pts[0] = [1, 2, "x", 4]))), /point/);
  assert.throws(() => parseInk(bad((c) => (c.strokes[0].pts = []))), /points/);
  assert.throws(() => parseInk("[]"), /invalid ink/);
});

test("smoothing and simplifying keep both ends exact", () => {
  const pts = line("a", 0, 0, 100).points.map((p, i) => ({ ...p, y: i % 2 ? 4 : 0 }));
  const sm = smooth(pts);
  assert.deepEqual(sm[0], pts[0]);
  assert.deepEqual(sm.at(-1), pts.at(-1));
  assert.ok(Math.max(...sm.slice(1, -1).map((p) => p.y)) < 4);
  const dense = Array.from({ length: 100 }, (_, i) => ({ x: i * 0.1, y: 0, p: 0.5, t: i }));
  const simple = simplify(dense, 1);
  assert.ok(simple.length < 15);
  assert.deepEqual(simple.at(-1), dense.at(-1));
});

test("pressure changes width for pens only", () => {
  assert.equal(widthAt({ width: 2, input: "pen", tool: "pen" }, 1), 3);
  assert.equal(widthAt({ width: 2, input: "pen", tool: "pen" }, 0), 1);
  assert.equal(widthAt({ width: 2, input: "touch", tool: "pen" }, 1), 2);
  assert.equal(widthAt({ width: 8, input: "pen", tool: "highlighter" }, 1), 8);
});

test("svg path, eraser hits, lasso and move", () => {
  assert.match(strokePath(line("a", 0, 0, 10).points), /^M0 0Q/);
  assert.match(strokePath([{ x: 1, y: 1, p: 1, t: 0 }]), /^M1 1L1\.1 1$/);
  let d = addStroke(addStroke(doc0(), line("a", 0, 10, 100)), line("b", 0, 200, 100));
  assert.deepEqual(strokesHit(d, 50, 12, 3), ["a"]);
  const lasso = [{ x: -5, y: 190 }, { x: 105, y: 190 }, { x: 105, y: 210 }, { x: -5, y: 210 }];
  assert.deepEqual(strokesInLasso(d, lasso), ["b"]);
  const moved = moveStrokes(d, ["b"], 10, 0, id);
  d = moved.doc;
  assert.equal(visibleStrokes(d).length, 2);
  assert.ok(d.erased.includes("b"));
  assert.equal(visibleStrokes(d).find((s) => s.id === moved.movedIds[0])?.points[0].x, 10);
});

test("palm rejection: once a pen is seen, fingers navigate and palms do nothing", () => {
  const pen = { pointerType: "pen", buttons: 1 };
  const finger = { pointerType: "touch", buttons: 1, width: 10, height: 10 };
  const palm = { pointerType: "touch", buttons: 1, width: 60, height: 45 };
  assert.equal(pointerIntent(pen, true, "pen"), "draw");
  assert.equal(pointerIntent({ ...pen, buttons: 32 }, true, "pen"), "erase", "pen's back end erases");
  assert.equal(pointerIntent(finger, false, "pen"), "draw", "no pen yet: a finger writes");
  assert.equal(pointerIntent(finger, true, "pen"), "navigate");
  assert.equal(pointerIntent(palm, false, "pen"), "ignore");
  assert.equal(pointerIntent({ pointerType: "mouse", buttons: 1 }, false, "eraser"), "erase");
  assert.equal(pointerIntent({ pointerType: "mouse", buttons: 2 }, false, "pen"), "ignore");
});
