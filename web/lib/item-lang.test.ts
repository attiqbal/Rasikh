import { test } from "node:test";
import assert from "node:assert/strict";
import { itemLang } from "./item-lang.ts";

test("an Arabic item reads right to left", () => {
  assert.deepEqual(itemLang({ lang: "ar" }), { lang: "ar", dir: "rtl" });
});

test("an item with no language, or an unknown one, is English", () => {
  assert.deepEqual(itemLang({}), { lang: "en", dir: "ltr" });
  assert.deepEqual(itemLang({ lang: "en" }), { lang: "en", dir: "ltr" });
  assert.deepEqual(itemLang({ lang: "fr" }), { lang: "en", dir: "ltr" });
});
