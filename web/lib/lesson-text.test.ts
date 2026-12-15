// B2 reading helpers: the diacritics toggle never changes letters; links are http(s) only.
import assert from "node:assert/strict";
import { test } from "node:test";
import { pick, safeHref, withoutDiacritics } from "./lesson-text.ts";

test("removes tashkeel and tatweel but keeps every letter", () => {
  assert.equal(withoutDiacritics("كَتَبَ الطَّالِبُ الدَّرْسَ"), "كتب الطالب الدرس");
  assert.equal(withoutDiacritics("قـــال"), "قال");
  assert.equal(withoutDiacritics("hello"), "hello");
});

test("picks the reader's language and falls back to the other", () => {
  assert.deepEqual(pick({ ar: "مرحبا", en: "Hello" }, "en"), { text: "Hello", lang: "en" });
  assert.deepEqual(pick({ ar: "مرحبا" }, "en"), { text: "مرحبا", lang: "ar" });
  assert.equal(pick(null, "ar"), null);
});

test("only http(s) links open", () => {
  assert.equal(safeHref("https://phet.colorado.edu/x"), "https://phet.colorado.edu/x");
  assert.equal(safeHref("javascript:alert(1)"), null);
  assert.equal(safeHref("data:text/html,x"), null);
  assert.equal(safeHref("not a url"), null);
});
