#!/usr/bin/env node
// Rasikh i18n lint (WS0). Two rules for interface code under app/ and components/:
//  1. No physical left/right Tailwind classes (ml-, pr-, left-, text-right, rounded-l...): use the
//     logical start/end forms (ms-, pe-, start-, text-end, rounded-s...) so Arabic mirrors correctly.
//  2. No raw interface text in JSX: put strings in web/messages/*.json and call t().
// Files that existed before Rasikh are listed in scripts/i18n-baseline.json and are skipped until
// they are converted; remove a file from the baseline when you convert it. New files are always checked.
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const WEB = fileURLToPath(new URL("..", import.meta.url));
const ROOTS = ["app", "components"];

// Physical-direction utilities, with optional variant prefixes (md:, hover:, focus:...).
export const PHYSICAL = /(?<![\w-])(?:[a-z0-9-]+:)*(?:-?(?:ml|mr|pl|pr|left|right|border-l|border-r|rounded-l|rounded-r|rounded-tl|rounded-tr|rounded-bl|rounded-br|scroll-ml|scroll-mr|scroll-pl|scroll-pr)-[\w.[\]/%-]+|text-left|text-right|float-left|float-right|clear-left|clear-right|border-l|border-r|rounded-l|rounded-r)(?![\w-])/g;
// JSX text: a run of letters between a closing > and the next <, outside {expressions}.
// The > is not an arrow (=>) or a spaced comparison (a > b), which are code, not markup.
export const RAW_TEXT = /(?<!=)(?<! )>(?! )\s*([^<>{}\n]*[A-Za-z؀-ۿ]{2,}[^<>{}\n]*)\s*</g;

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p, out);
    else if (/\.tsx$/.test(name) && !/\.test\.tsx$/.test(name)) out.push(p);
  }
  return out;
}

export function lintSource(src, { physical = true, text = true } = {}) {
  const problems = [];
  const lines = src.split("\n");
  lines.forEach((line, i) => {
    if (/i18n-lint-ignore/.test(line)) return;
    if (physical) for (const m of line.matchAll(PHYSICAL)) {
      // Only flag inside class strings, not in arbitrary prose such as comments.
      if (/class(Name)?=|cn\(|clsx\(|["'`]/.test(line) && !/^\s*\/\//.test(line)) problems.push(`${i + 1}: physical direction class "${m[0]}"; use start/end`);
    }
  });
  if (text) {
    const code = src.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
    for (const m of code.matchAll(RAW_TEXT)) {
      const s = m[1].trim();
      if (!s || /^[\s\d.,:;!?()%&|/+*=-]*$/.test(s) || /=>|&&|\|\||[;=]/.test(s)) continue;
      // The joint of a JSX ternary, ") : ok ? (", is code too.
      if (/^\)|\($/.test(s)) continue;
      // An email address or a URL reads the same in every language.
      if (/^([\w.+-]+@[\w-]+(\.[\w-]+)+|https?:\/\/\S+)$/.test(s)) continue;
      const line = code.slice(0, m.index).split("\n").length;
      if (!/i18n-lint-ignore/.test(lines[line - 1] ?? "")) problems.push(`${line}: raw interface text "${s.slice(0, 40)}"; move it to web/messages and use t()`);
    }
  }
  return problems;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const baseline = JSON.parse(readFileSync(join(WEB, "scripts/i18n-baseline.json"), "utf8"));
  const physSkip = new Set(baseline.physicalDirection);
  const textSkip = new Set(baseline.rawText);
  const skip = new Set([...physSkip, ...textSkip]);
  let failed = 0;
  const files = ROOTS.flatMap((r) => walk(join(WEB, r)));
  const known = new Set(files.map((f) => relative(WEB, f)));
  for (const b of skip) if (!known.has(b)) { console.error(`i18n-baseline.json lists ${b}, which no longer exists; remove it`); failed++; }
  for (const f of files) {
    const rel = relative(WEB, f);
    const problems = lintSource(readFileSync(f, "utf8"), { physical: !physSkip.has(rel), text: !textSkip.has(rel) });
    for (const p of problems) { console.error(`${rel}:${p}`); failed++; }
  }
  if (failed) { console.error(`\n${failed} i18n problem(s). See web/scripts/lint-i18n.mjs.`); process.exit(1); }
  console.log(`i18n lint: ${files.length} files checked, ${skip.size} baseline files not yet converted.`);
}
