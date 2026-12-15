// Keyboard shortcuts (B12). Every pupil and teacher task works from a keyboard; shortcuts make
// the common ones fast on a laptop. Combos are written "mod+k", "shift+?", "z": "mod" is Cmd on
// Apple devices and Ctrl elsewhere. Single-letter shortcuts never fire while typing in a field
// (WCAG 2.1.4), and the person can switch them off (preferences).

export type Shortcut = {
  id: string;
  combo: string;
  /** Message key for the help list, for example "b12.keys.commandBar". */
  label: string;
  group: "global" | "ink" | "today";
};

export type KeyLike = {
  key: string;
  metaKey: boolean;
  ctrlKey: boolean;
  altKey: boolean;
  shiftKey: boolean;
};

export type ParsedCombo = { key: string; mod: boolean; shift: boolean; alt: boolean };

export function parseCombo(combo: string): ParsedCombo {
  const parts = combo.toLowerCase().split("+");
  const key = parts.pop() ?? "";
  return { key, mod: parts.includes("mod"), shift: parts.includes("shift"), alt: parts.includes("alt") };
}

/** True when the key event matches the combo. `apple` picks Cmd vs Ctrl for "mod". */
export function matches(e: KeyLike, combo: string, apple: boolean): boolean {
  const c = parseCombo(combo);
  const mod = apple ? e.metaKey : e.ctrlKey;
  const other = apple ? e.ctrlKey : e.metaKey;
  if (c.mod !== mod || other || c.alt !== e.altKey) return false;
  const key = e.key.toLowerCase();
  // "?" and other shifted symbols already include shift in e.key, so only check shift for letters.
  if (/^[a-z]$/.test(c.key) && c.shift !== e.shiftKey) return false;
  return key === c.key;
}

/** Is this a "character key" shortcut (no modifier) that must not fire while typing? */
export function isCharacterShortcut(combo: string): boolean {
  const c = parseCombo(combo);
  return !c.mod && !c.alt;
}

/** How to show the combo, for example "⌘ K" on a Mac or "Ctrl K" elsewhere. */
export function displayCombo(combo: string, apple: boolean): string[] {
  const c = parseCombo(combo);
  const out: string[] = [];
  if (c.mod) out.push(apple ? "⌘" : "Ctrl");
  if (c.alt) out.push(apple ? "⌥" : "Alt");
  if (c.shift && /^[a-z]$/.test(c.key)) out.push(apple ? "⇧" : "Shift");
  out.push(c.key.length === 1 ? c.key.toUpperCase() : c.key[0].toUpperCase() + c.key.slice(1));
  return out;
}

export const SHORTCUTS: Shortcut[] = [
  { id: "commandBar", combo: "mod+k", label: "b12.keys.commandBar", group: "global" },
  { id: "voice", combo: "mod+shift+.", label: "b12.keys.voice", group: "global" },
  { id: "help", combo: "?", label: "b12.keys.help", group: "global" },
  { id: "today", combo: "g", label: "b12.keys.today", group: "global" },
  { id: "inkPen", combo: "p", label: "b12.keys.inkPen", group: "ink" },
  { id: "inkHighlighter", combo: "h", label: "b12.keys.inkHighlighter", group: "ink" },
  { id: "inkEraser", combo: "e", label: "b12.keys.inkEraser", group: "ink" },
  { id: "inkLasso", combo: "l", label: "b12.keys.inkLasso", group: "ink" },
  { id: "inkUndo", combo: "mod+z", label: "b12.keys.inkUndo", group: "ink" },
  { id: "inkRedo", combo: "mod+shift+z", label: "b12.keys.inkRedo", group: "ink" },
];

export function shortcut(id: string): Shortcut {
  const s = SHORTCUTS.find((x) => x.id === id);
  if (!s) throw new Error(`unknown shortcut ${id}`);
  return s;
}

/** Fields where typed letters are text, not commands. */
export function isTypingTarget(el: { tagName?: string; isContentEditable?: boolean; type?: string } | null): boolean {
  if (!el?.tagName) return false;
  if (el.isContentEditable) return true;
  const tag = el.tagName.toLowerCase();
  if (tag === "textarea" || tag === "select") return true;
  if (tag !== "input") return false;
  return !["button", "checkbox", "radio", "range", "submit", "reset", "color", "file"].includes((el.type ?? "text").toLowerCase());
}
