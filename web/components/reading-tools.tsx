"use client";

import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";

// Study tools for reading a question: highlights and a line reader. They live only in this
// browser (localStorage) and never reach the server, so they cannot touch answers, timing or
// scores. Storage can be blocked, so every access is wrapped.

export type Range = { start: number; end: number };

function load(key: string): Range[] {
  try {
    const raw = window.localStorage.getItem(key);
    const parsed = raw ? (JSON.parse(raw) as Range[]) : [];
    return parsed.filter((r) => Number.isInteger(r.start) && Number.isInteger(r.end) && r.end > r.start);
  } catch {
    return [];
  }
}
function save(key: string, ranges: Range[]) {
  try {
    window.localStorage.setItem(key, JSON.stringify(ranges));
  } catch {
    /* highlights just will not survive a reload */
  }
}

/** Adds a range, merging anything it touches. */
export function addRange(ranges: Range[], add: Range): Range[] {
  const rest: Range[] = [];
  let merged = { ...add };
  for (const r of ranges) {
    if (r.end < merged.start || r.start > merged.end) rest.push(r);
    else merged = { start: Math.min(r.start, merged.start), end: Math.max(r.end, merged.end) };
  }
  return [...rest, merged].sort((a, b) => a.start - b.start);
}

/** Splits text into plain and highlighted pieces. */
export function pieces(text: string, ranges: Range[]): { text: string; start: number; mark: boolean }[] {
  const out: { text: string; start: number; mark: boolean }[] = [];
  let at = 0;
  for (const r of ranges) {
    const s = Math.min(Math.max(r.start, at), text.length);
    const e = Math.min(r.end, text.length);
    if (e <= s) continue;
    if (s > at) out.push({ text: text.slice(at, s), start: at, mark: false });
    out.push({ text: text.slice(s, e), start: s, mark: true });
    at = e;
  }
  if (at < text.length) out.push({ text: text.slice(at), start: at, mark: false });
  return out.length ? out : [{ text, start: 0, mark: false }];
}

/** The selection as offsets within one text block, or null when it is empty or elsewhere. */
function selectionIn(root: HTMLElement | null): Range | null {
  const sel = window.getSelection();
  if (!root || !sel || sel.rangeCount === 0 || sel.isCollapsed) return null;
  const range = sel.getRangeAt(0);
  const spanOf = (n: Node) => (n.nodeType === 1 ? (n as Element) : n.parentElement)?.closest<HTMLElement>("[data-start]");
  const a = spanOf(range.startContainer);
  const b = spanOf(range.endContainer);
  if (!a || !b || !root.contains(a) || !root.contains(b)) return null;
  const start = Number(a.dataset.start) + range.startOffset;
  const end = Number(b.dataset.start) + range.endOffset;
  return end > start ? { start, end } : null;
}

export type Marks = Record<string, Range[]>;

/** Highlight state for one question, kept per browser. */
export function useHighlights(storeKey: string) {
  const [marks, setMarks] = useState<Marks>({});
  useEffect(() => {
    setMarks({ stimulus: load(`${storeKey}:stimulus`), stem: load(`${storeKey}:stem`) });
  }, [storeKey]);
  const update = useCallback(
    (field: string, fn: (r: Range[]) => Range[]) =>
      setMarks((m) => {
        const next = fn(m[field] ?? []);
        save(`${storeKey}:${field}`, next);
        return { ...m, [field]: next };
      }),
    [storeKey],
  );
  const clear = useCallback(() => {
    save(`${storeKey}:stimulus`, []);
    save(`${storeKey}:stem`, []);
    setMarks({ stimulus: [], stem: [] });
  }, [storeKey]);
  const any = (marks.stimulus?.length ?? 0) + (marks.stem?.length ?? 0) > 0;
  return { marks, update, clear, any };
}

/** Text that shows highlights; tapping a highlight removes it. */
export function Marked({
  field, text, ranges, onRemove, className, id,
}: {
  field: string; text: string; ranges: Range[]; onRemove: (field: string, at: number) => void; className?: string; id: string;
}) {
  const parts = useMemo(() => pieces(text, ranges), [text, ranges]);
  return (
    <div id={id} data-field={field} className={className}>
      {parts.map((p) =>
        p.mark ? (
          <mark
            key={p.start}
            data-start={p.start}
            title="Tap to remove this highlight"
            onClick={() => onRemove(field, p.start)}
            className="cursor-pointer rounded-sm bg-accent px-0.5 text-accent-foreground"
          >
            {p.text}
          </mark>
        ) : (
          <span key={p.start} data-start={p.start}>{p.text}</span>
        ),
      )}
    </div>
  );
}

/** Finds which field the current selection is in and highlights it. */
export function highlightSelection(rootIds: Record<string, string>, update: (f: string, fn: (r: Range[]) => Range[]) => void) {
  for (const [field, id] of Object.entries(rootIds)) {
    const r = selectionIn(document.getElementById(id));
    if (r) {
      update(field, (cur) => addRange(cur, r));
      window.getSelection()?.removeAllRanges();
      return true;
    }
  }
  return false;
}

/** True while some text inside the given blocks is selected. */
export function useHasSelection(rootIds: string[]) {
  const [has, setHas] = useState(false);
  useEffect(() => {
    function check() {
      setHas(rootIds.some((id) => selectionIn(document.getElementById(id)) !== null));
    }
    document.addEventListener("selectionchange", check);
    return () => document.removeEventListener("selectionchange", check);
  }, [rootIds]);
  return has;
}

const LINE = 28; // about one line of question text, in pixels

/** Dims everything except one line, which follows the finger or pointer, or the buttons. */
export function LineReader({ on, children }: { on: boolean; children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  const [y, setY] = useState(0);
  const [h, setH] = useState(0);
  useEffect(() => {
    if (box.current) setH(box.current.offsetHeight);
  }, [on, children]);
  const move = (clientY: number) => {
    const top = box.current?.getBoundingClientRect().top ?? 0;
    setY(Math.max(0, Math.min(h - LINE, Math.round(clientY - top - LINE / 2))));
  };
  return (
    <div
      ref={box}
      className="relative"
      style={on ? { touchAction: "pan-y" } : undefined}
      onPointerDown={on ? (e) => move(e.clientY) : undefined}
      onPointerMove={on ? (e) => move(e.clientY) : undefined}
      onKeyDown={
        on
          ? (e) => {
              if (e.key === "ArrowDown") { e.preventDefault(); setY((v) => Math.min(h - LINE, v + LINE)); }
              if (e.key === "ArrowUp") { e.preventDefault(); setY((v) => Math.max(0, v - LINE)); }
            }
          : undefined
      }
      tabIndex={on ? 0 : undefined}
      aria-label={on ? "Line reader on. Move the line with the up and down arrow keys, or point at the text." : undefined}
    >
      {children}
      {on && (
        <>
          <div aria-hidden className="pointer-events-none absolute inset-x-0 top-0 bg-background/80" style={{ height: y }} />
          <div aria-hidden className="pointer-events-none absolute inset-x-0 bottom-0 bg-background/80" style={{ top: y + LINE }} />
        </>
      )}
    </div>
  );
}
