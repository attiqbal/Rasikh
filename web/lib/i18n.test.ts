// Translation catalogues must stay in step, and the helper must fail visibly, never crash.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { LOCALES, dirFor, flatKeys, getMessages, isLocale, makeT, translate } from "./i18n.ts";

test("every locale has exactly the same keys", () => {
  const en = flatKeys(getMessages("en")).sort();
  for (const l of LOCALES) assert.deepEqual(flatKeys(getMessages(l)).sort(), en, `${l} keys differ from en`);
});

test("keys are dotted camelCase paths under a namespace", () => {
  for (const k of flatKeys(getMessages("en"))) assert.match(k, /^[a-z][a-zA-Z0-9]*(\.[a-z][a-zA-Z0-9]*)+$/, k);
});

test("no catalogue value is empty", () => {
  for (const l of LOCALES) for (const k of flatKeys(getMessages(l))) assert.ok(makeT(l)(k).trim(), `${l}:${k} is empty`);
});

test("needs-review lists only real Arabic keys", () => {
  const review = JSON.parse(readFileSync(new URL("../messages/needs-review.json", import.meta.url), "utf8"));
  const ar = new Set(flatKeys(getMessages("ar")));
  for (const k of review.ar) assert.ok(ar.has(k), `needs-review names unknown key ${k}`);
});

test("lookup, interpolation and fallbacks", () => {
  assert.equal(makeT("ar")("common.productName"), "راسخ");
  assert.equal(translate({ a: { b: "Hi {name}" } }, "a.b", { name: "Mariam" }), "Hi Mariam");
  assert.equal(translate({ a: { b: "Hi {name}" } }, "a.b"), "Hi {name}");
  assert.equal(translate({}, "common.productName"), "Rasikh", "falls back to English");
  assert.equal(translate({}, "no.such.key"), "no.such.key", "falls back to the key");
});

test("a name in the other script is isolated, so the sentence keeps its order", () => {
  assert.equal(translate({ a: { b: "مرحبًا {name}" } }, "a.b", { name: "Mariam N." }), "مرحبًا \u2068Mariam N.\u2069");
  assert.equal(translate({ a: { b: "{title}: {n} to mark" } }, "a.b", { title: "كلمات", n: 5 }), "\u2068كلمات\u2069: 5 to mark");
  assert.equal(translate({ a: { b: "مرحبًا {name}" } }, "a.b", { name: "مريم" }), "مرحبًا مريم");
});

test("direction and locale guard", () => {
  assert.equal(dirFor("ar"), "rtl");
  assert.equal(dirFor("en"), "ltr");
  assert.ok(isLocale("ar") && !isLocale("fr") && !isLocale(undefined));
});
