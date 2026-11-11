import assert from "node:assert/strict";
import { test } from "node:test";
import { byKind, qs, stageShares, type DeckSummary } from "./decks.ts";

const deck = (id: string, kind: DeckSummary["kind"]): DeckSummary => ({
  id, kind, exam: "sat", kind_label: kind, title: id, blurb: "", count: 10, draft: true, new: 10, learning: 0, mastered: 0, due: 0,
});

test("decks are grouped by kind in a fixed order, empty kinds dropped", () => {
  const groups = byKind([deck("t", "trap"), deck("w", "vocab"), deck("f", "formula")]);
  assert.deepEqual(groups.map((g) => g.kind), ["vocab", "formula", "trap"]);
});

test("stage shares add up to 100", () => {
  const s = stageShares({ count: 3, new: 1, learning: 1, mastered: 1, due: 0 });
  assert.equal(s.mastered + s.learning + s.new, 100);
  assert.equal(stageShares({ count: 0, new: 0, learning: 0, mastered: 0, due: 0 }).new, 100);
});

test("query strings skip empty values", () => {
  assert.equal(qs({ exam: "gre", deck: null, level: "" }), "?exam=gre");
  assert.equal(qs({}), "");
});
