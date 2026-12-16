// Study space helpers: quote highlighting, on-device voice choice for "listen", and editing a
// study tool's words without touching its citations.
import assert from "node:assert/strict";
import { test } from "node:test";
import { highlight, pickVoices, removeAt, setAt, textFields } from "./study-helpers.ts";

test("highlight marks the quoted words in the passage", () => {
  assert.deepEqual(highlight("Plants make food in the leaves.", "in the leaves"), [
    { text: "Plants make food ", hit: false },
    { text: "in the leaves", hit: true },
    { text: ".", hit: false },
  ]);
  assert.deepEqual(highlight("تصنع النباتات غذاءها", "النباتات"), [
    { text: "تصنع ", hit: false }, { text: "النباتات", hit: true }, { text: " غذاءها", hit: false },
  ]);
  assert.deepEqual(highlight("no match here", "absent"), [{ text: "no match here", hit: false }]);
});

test("pickVoices prefers two different on-device voices in the script's language", () => {
  const voices = [
    { name: "Cloud Arabic", lang: "ar-SA", localService: false },
    { name: "Maged", lang: "ar-SA", localService: true },
    { name: "Laila", lang: "ar-QA", localService: true },
    { name: "Daniel", lang: "en-GB", localService: true },
  ];
  const ar = pickVoices(voices, "ar");
  assert.equal(ar?.guide.name, "Laila"); // Gulf voice first
  assert.equal(ar?.learner.name, "Maged");
  assert.equal(pickVoices(voices, "en")?.learner.name, "Daniel"); // one voice: used twice
  assert.equal(pickVoices([{ name: "x", lang: "fr-FR" }], "ar"), null);
});

test("textFields lists words to edit, never citations, ids or voices", () => {
  const content = { cards: [{ card_id: "c1", front: "Q", back: "A", cites: [{ source: "s", passage: "p1", quote: "q" }] }] };
  assert.deepEqual(textFields(content).map((f) => f.path.join(".")), ["cards.0.front", "cards.0.back"]);
  const lines = { lines: [{ voice: "guide", text: "Hello", cites: [] }] };
  assert.deepEqual(textFields(lines).map((f) => f.value), ["Hello"]);
});

test("setAt and removeAt return copies", () => {
  const content = { cards: [{ front: "a" }, { front: "b" }, { front: "c" }] };
  const edited = setAt(content, ["cards", 1, "front"], "B");
  assert.equal(edited.cards[1].front, "B");
  assert.equal(content.cards[1].front, "b");
  const fewer = removeAt(content, ["cards", 0]);
  assert.deepEqual(fewer.cards.map((c) => c.front), ["b", "c"]);
  assert.equal(content.cards.length, 3);
});
