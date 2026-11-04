// Turns a question's plain text into blocks the page can lay out: paragraphs, tables, note lists
// and "Text 1" / "Text 2" labels. Question text is stored as plain text with a few conventions
// (Markdown-style pipe tables, "- " note lines, blank lines between paragraphs), and showing it
// raw ran tables and notes together into one wrapped lump.
//
// Every piece of text keeps its offset in the original string, so reading-tool highlights (which
// are stored as offsets into the raw text) still land on the right words.
//
// Pure functions, no React: tested with `node --test` (see rich-text.test.ts).

/** A run of characters from the source text, starting at `start`. */
export type Run = { text: string; start: number };

export type Block =
  | { kind: "paragraph"; lines: Run[] }
  | { kind: "heading"; run: Run }
  | { kind: "list"; items: Run[] }
  | { kind: "table"; header: Run[] | null; rows: Run[][] };

type Line = { text: string; start: number };

const SEPARATOR_CELL = /^:?-{3,}:?$/;
const BULLET = /^(?:[-•*])\s+/;
const TEXT_LABEL = /^Text \d$/;

function splitLines(text: string): Line[] {
  const out: Line[] = [];
  let at = 0;
  for (const part of text.split("\n")) {
    out.push({ text: part, start: at });
    at += part.length + 1;
  }
  return out;
}

/** "| a | b |" -> the cells, each with its own offset (trimmed). */
function cellsOf(line: Line): Run[] {
  const t = line.text;
  const first = t.indexOf("|");
  const last = t.lastIndexOf("|");
  const cells: Run[] = [];
  let from = first + 1;
  for (let i = from; i <= last; i++) {
    if (t[i] !== "|") continue;
    const raw = t.slice(from, i);
    const lead = raw.length - raw.trimStart().length;
    cells.push({ text: raw.trim(), start: line.start + from + lead });
    from = i + 1;
  }
  return cells;
}

function isTableLine(text: string): boolean {
  const t = text.trim();
  return t.length > 2 && t.startsWith("|") && t.endsWith("|");
}

function isSeparator(cells: Run[]): boolean {
  return cells.length > 0 && cells.every((c) => SEPARATOR_CELL.test(c.text));
}

/**
 * A group of pipe lines is a table when it has at least two lines, or one line with two or more
 * cells. That keeps an absolute value such as "|x - 4|" on a line of its own as text.
 */
function tableFrom(lines: Line[]): Block | null {
  const rows = lines.map(cellsOf);
  if (rows.length < 2 && (rows[0]?.length ?? 0) < 2) return null;
  if (rows.length >= 2 && rows.every((r) => r.length === 1)) return null;
  const body = rows.filter((r) => !isSeparator(r));
  if (body.length === 0) return null;
  // The first row is the header whether or not a "| --- |" line follows it: every table in the
  // bank labels its columns in the first row, and some were written without the separator.
  const [header, ...rest] = body;
  return { kind: "table", header: rest.length ? header : null, rows: rest.length ? rest : [header] };
}

/** Splits question text into blocks. Empty text gives no blocks. */
export function parseBlocks(text: string): Block[] {
  const blocks: Block[] = [];
  const lines = splitLines(text);
  let para: Run[] = [];
  const flush = () => {
    if (para.length) blocks.push({ kind: "paragraph", lines: para });
    para = [];
  };
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.text.trim();
    if (trimmed === "") {
      flush();
      i++;
      continue;
    }
    if (isTableLine(line.text)) {
      let j = i;
      while (j < lines.length && isTableLine(lines[j].text)) j++;
      const table = tableFrom(lines.slice(i, j));
      if (table) {
        flush();
        blocks.push(table);
        i = j;
        continue;
      }
    }
    if (BULLET.test(trimmed)) {
      flush();
      const items: Run[] = [];
      while (i < lines.length && BULLET.test(lines[i].text.trim())) {
        const t = lines[i].text;
        const lead = t.length - t.trimStart().length;
        const marker = BULLET.exec(t.trimStart())![0].length;
        items.push({ text: t.trim().slice(marker), start: lines[i].start + lead + marker });
        i++;
      }
      blocks.push({ kind: "list", items });
      continue;
    }
    if (TEXT_LABEL.test(trimmed)) {
      flush();
      blocks.push({ kind: "heading", run: { text: trimmed, start: line.start + line.text.indexOf(trimmed) } });
      i++;
      continue;
    }
    para.push({ text: line.text, start: line.start });
    i++;
  }
  flush();
  return blocks;
}

// ---- maths notation -------------------------------------------------------------------------
// Maths items are typed in plain ASCII: x^2, 2^(t/3), sqrt(x + 4), 22pi, <=, 500 * 2. Shown raw,
// exponents and roots read as part of the next word. These tokens become proper notation.

export type MathToken =
  | { kind: "text"; text: string; start: number }
  | { kind: "sup"; start: number; end: number; inner: MathToken[] }
  | { kind: "root"; start: number; end: number; inner: MathToken[] }
  | { kind: "symbol"; start: number; end: number; text: string };

const SYMBOLS: [RegExp, string][] = [
  [/^<=/, "≤"],
  [/^>=/, "≥"],
  [/^!=/, "≠"],
  [/^ \* /, " × "],
  [/^\*/, "·"],
];

/** Index of the ")" that closes the "(" at `open`, or -1. */
function closing(text: string, open: number): number {
  let depth = 0;
  for (let i = open; i < text.length; i++) {
    if (text[i] === "(") depth++;
    else if (text[i] === ")" && --depth === 0) return i;
  }
  return -1;
}

/** Splits text (whose first character sits at `base` in the source) into maths tokens. */
export function mathTokens(text: string, base = 0): MathToken[] {
  const out: MathToken[] = [];
  let plain = "";
  let plainStart = base;
  const push = (t: MathToken) => {
    if (plain) out.push({ kind: "text", text: plain, start: plainStart });
    plain = "";
    out.push(t);
  };
  let i = 0;
  while (i < text.length) {
    const rest = text.slice(i);
    const at = base + i;
    if (!plain) plainStart = at;
    // sqrt(...)
    if (rest.startsWith("sqrt(") && !/[A-Za-z]/.test(text[i - 1] ?? "")) {
      const close = closing(text, i + 4);
      if (close > 0) {
        push({ kind: "root", start: at, end: base + close + 1, inner: mathTokens(text.slice(i + 5, close), at + 5) });
        i = close + 1;
        continue;
      }
    }
    // ^(...) or ^2, ^-3, ^x, ^0.5
    if (text[i] === "^") {
      if (text[i + 1] === "(") {
        const close = closing(text, i + 1);
        if (close > 0) {
          push({ kind: "sup", start: at, end: base + close + 1, inner: mathTokens(text.slice(i + 2, close), at + 2) });
          i = close + 1;
          continue;
        }
      }
      const m = /^\^(-?(?:\d+(?:\.\d+)?|[A-Za-z]))/.exec(rest);
      if (m) {
        push({ kind: "sup", start: at, end: at + m[0].length, inner: [{ kind: "text", text: m[1], start: at + 1 }] });
        i += m[0].length;
        continue;
      }
    }
    // pi on its own or after a number (22pi), never inside a word
    if (rest.startsWith("pi") && !/[A-Za-z]/.test(text[i - 1] ?? "") && !/[A-Za-z]/.test(text[i + 2] ?? "")) {
      push({ kind: "symbol", start: at, end: at + 2, text: "π" });
      i += 2;
      continue;
    }
    const sym = SYMBOLS.find(([re]) => re.test(rest));
    if (sym) {
      const len = sym[0].exec(rest)![0].length;
      push({ kind: "symbol", start: at, end: at + len, text: sym[1] });
      i += len;
      continue;
    }
    plain += text[i];
    i++;
  }
  if (plain) out.push({ kind: "text", text: plain, start: plainStart });
  return out;
}

/** The text a reader sees for maths tokens (used for checks and plain-text fallbacks). */
export function mathPlain(tokens: MathToken[]): string {
  return tokens
    .map((t) => {
      if (t.kind === "text" || t.kind === "symbol") return t.text;
      if (t.kind === "sup") return `^(${mathPlain(t.inner)})`;
      return `√(${mathPlain(t.inner)})`;
    })
    .join("");
}
