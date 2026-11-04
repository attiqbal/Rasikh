// Lays out every question in the bank and checks the result: each table is a proper grid, no
// pipe-table line is left showing as raw text, and maths notation leaves no stray ^ or sqrt.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { mathPlain, mathTokens, parseBlocks } from "./rich-text.ts";

type Item = { question_id: string; section: string; stimulus?: string; stem: string; options?: string[] };

const dir = join(import.meta.dirname, "../../content/sat/items");
const items: Item[] = readdirSync(dir)
  .filter((f) => f.endsWith(".json"))
  .flatMap((f) => {
    const data = JSON.parse(readFileSync(join(dir, f), "utf8"));
    return (Array.isArray(data) ? data : data.items) as Item[];
  });

test("the bank loads", () => {
  assert.ok(items.length > 2000, `only ${items.length} items`);
});

test("every table in the bank is a full grid with a header", () => {
  let tables = 0;
  const bad: string[] = [];
  for (const it of items) {
    for (const text of [it.stimulus ?? "", it.stem]) {
      for (const b of parseBlocks(text)) {
        if (b.kind !== "table") continue;
        tables++;
        const width = b.header?.length ?? 0;
        if (!b.header || width < 2) bad.push(`${it.question_id}: no header row`);
        if (b.rows.some((r) => r.length !== width)) bad.push(`${it.question_id}: rows of different widths`);
        if (b.rows.some((r) => r.every((c) => c.text === ""))) bad.push(`${it.question_id}: empty row`);
      }
    }
  }
  assert.deepEqual(bad, []);
  assert.ok(tables >= 80, `found only ${tables} tables`);
});

test("no question shows a pipe-table line as plain text", () => {
  const bad: string[] = [];
  for (const it of items) {
    for (const text of [it.stimulus ?? "", it.stem]) {
      for (const b of parseBlocks(text)) {
        if (b.kind !== "paragraph") continue;
        for (const line of b.lines) {
          // A line that starts and ends with a bar and holds another bar inside is a table row.
          if (/^\s*\|.*\|.*\|\s*$/.test(line.text)) bad.push(`${it.question_id}: ${line.text}`);
        }
      }
    }
  }
  assert.deepEqual(bad, []);
});

test("maths notation leaves no raw ^ or sqrt( behind", () => {
  const bad: string[] = [];
  for (const it of items.filter((i) => i.section === "math")) {
    for (const text of [it.stimulus ?? "", it.stem, ...(it.options ?? [])]) {
      const shown = mathPlain(mathTokens(text)).replace(/\^\(/g, "").replace(/√\(/g, "");
      if (/\^|sqrt\(/.test(shown)) bad.push(`${it.question_id}: ${text}`);
    }
  }
  assert.deepEqual(bad, []);
});
