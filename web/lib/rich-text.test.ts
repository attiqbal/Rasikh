// Run with `npm test` (node's own test runner; Node 22 strips the types).
import assert from "node:assert/strict";
import { test } from "node:test";
import { mathPlain, mathTokens, parseBlocks, type Block, type Run } from "./rich-text.ts";

/** Every run's offset must point at its own text in the source, or highlights land wrong. */
function runsOf(blocks: Block[]): Run[] {
  return blocks.flatMap((b) => {
    if (b.kind === "paragraph") return b.lines;
    if (b.kind === "heading") return [b.run];
    if (b.kind === "list") return b.items;
    return [...(b.header ?? []), ...b.rows.flat()];
  });
}
function offsetsHold(src: string) {
  for (const r of runsOf(parseBlocks(src))) assert.equal(src.slice(r.start, r.start + r.text.length), r.text);
}

test("a pipe table with a separator becomes a table with a header", () => {
  const src = "Average daily visitors, by season\n\n| Season | Visitors |\n| --- | --- |\n| Spring | 420 |\n| Summer | 910 |";
  const blocks = parseBlocks(src);
  assert.deepEqual(blocks.map((b) => b.kind), ["paragraph", "table"]);
  const t = blocks[1] as Extract<Block, { kind: "table" }>;
  assert.deepEqual(t.header?.map((c) => c.text), ["Season", "Visitors"]);
  assert.deepEqual(t.rows.map((r) => r.map((c) => c.text)), [["Spring", "420"], ["Summer", "910"]]);
  offsetsHold(src);
});

test("a table written without the separator row still gets its header", () => {
  const src = "A student recorded books checked out.\n\n| Grade | Books |\n| 6th | 120 |\n| 7th | 95 |\n\nThe data show that _______";
  const blocks = parseBlocks(src);
  assert.deepEqual(blocks.map((b) => b.kind), ["paragraph", "table", "paragraph"]);
  const t = blocks[1] as Extract<Block, { kind: "table" }>;
  assert.deepEqual(t.header?.map((c) => c.text), ["Grade", "Books"]);
  assert.equal(t.rows.length, 2);
  offsetsHold(src);
});

test("an empty corner cell is kept so the columns line up", () => {
  const t = parseBlocks("| | Bus | Walk |\n| --- | --- | --- |\n| Seniors | 25 | 56 |")[0] as Extract<Block, { kind: "table" }>;
  assert.deepEqual(t.header?.map((c) => c.text), ["", "Bus", "Walk"]);
  assert.deepEqual(t.rows[0].map((c) => c.text), ["Seniors", "25", "56"]);
});

test("an absolute value on its own line is not a table", () => {
  const blocks = parseBlocks("|x - 4| = 9\n\nWhat is the positive difference between the solutions?");
  assert.deepEqual(blocks.map((b) => b.kind), ["paragraph", "paragraph"]);
  assert.deepEqual(parseBlocks("|x - 4|").map((b) => b.kind), ["paragraph"]);
});

test("note lines become a list after their intro", () => {
  const src = "While researching a topic, a student has taken the following notes:\n- The Nile is long.\n- It flows north.";
  const blocks = parseBlocks(src);
  assert.deepEqual(blocks.map((b) => b.kind), ["paragraph", "list"]);
  assert.deepEqual((blocks[1] as Extract<Block, { kind: "list" }>).items.map((i) => i.text), ["The Nile is long.", "It flows north."]);
  offsetsHold(src);
});

test("Text 1 and Text 2 labels stand apart from their passages", () => {
  const src = "Text 1\nThe ending is open.\n\nText 2\nThe clues settle it.";
  assert.deepEqual(parseBlocks(src).map((b) => b.kind), ["heading", "paragraph", "heading", "paragraph"]);
  offsetsHold(src);
});

test("paragraphs split on blank lines and keep single line breaks", () => {
  const src = "Consider the system.\n\n7x + 7y = 15\nkx + 21y = 48\n\nFind k.";
  const blocks = parseBlocks(src);
  assert.deepEqual(blocks.map((b) => b.kind), ["paragraph", "paragraph", "paragraph"]);
  assert.equal((blocks[1] as Extract<Block, { kind: "paragraph" }>).lines.length, 2);
  offsetsHold(src);
});

test("empty text has no blocks", () => {
  assert.deepEqual(parseBlocks(""), []);
});

test("maths notation: exponents, roots, pi and symbols", () => {
  assert.equal(mathPlain(mathTokens("x^2 - 5x - 14 = 0")), "x^(2) - 5x - 14 = 0");
  assert.equal(mathPlain(mathTokens("P(t) = 500 * 2^(t/3)")), "P(t) = 500 × 2^(t/3)");
  assert.equal(mathPlain(mathTokens("4sqrt(2)")), "4√(2)");
  assert.equal(mathPlain(mathTokens("sqrt(x + 29) = x - 1")), "√(x + 29) = x - 1");
  assert.equal(mathPlain(mathTokens("22pi")), "22π");
  assert.equal(mathPlain(mathTokens("4x + 6y <= 41")), "4x + 6y ≤ 41");
  assert.equal(mathPlain(mathTokens("(x^5*x^4)")), "(x^(5)·x^(4))");
  assert.equal(mathPlain(mathTokens("2^(3(x+2))")), "2^(3(x+2))");
  // Words that contain "pi" or "sqrt" are left alone.
  assert.equal(mathPlain(mathTokens("a spinning pipe")), "a spinning pipe");
});

test("maths tokens keep their source offsets", () => {
  const src = "y = 3(x + 2)^2 + 1";
  const toks = mathTokens(src, 10);
  const sup = toks.find((t) => t.kind === "sup")!;
  assert.equal(sup.kind === "sup" && src.slice(sup.start - 10, sup.end - 10), "^2");
  for (const t of toks) if (t.kind === "text") assert.equal(src.slice(t.start - 10, t.start - 10 + t.text.length), t.text);
});
