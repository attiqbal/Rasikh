// B9 early warning on screen (item 25): reasons read as plain sentences with every value the
// rule recorded, flags never read as a ranking, and every message key exists in both languages.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { inRosterOrder, reasonText, type Reason } from "./early-warning-text.ts";

const en = JSON.parse(readFileSync(new URL("../messages/en.json", import.meta.url), "utf8"));
const ar = JSON.parse(readFileSync(new URL("../messages/ar.json", import.meta.url), "utf8"));
const at = (o: Record<string, unknown>, key: string) => key.split(".").reduce<unknown>((x, k) => (x as Record<string, unknown>)?.[k], o);

test("each reason has a sentence in both languages that uses every recorded value", () => {
  const reasons: Reason[] = [
    { code: "missed_work", missed: 3, due: 4, days: 14 },
    { code: "falling_checkins", bands: [2, 3, 4] },
    { code: "no_practice", days: 28 },
  ];
  for (const r of reasons) {
    const { key, values } = reasonText(r);
    for (const m of [en, ar]) {
      const text = at(m, key);
      assert.equal(typeof text, "string", key);
      for (const v of Object.keys(values)) assert.ok((text as string).includes(`{${v}}`), `${key} uses {${v}}`);
    }
  }
  assert.equal(reasonText({ code: "falling_checkins", bands: [2, 3, 4] }).values.bands, "2 → 3 → 4");
});

test("flags follow the roster, not how many reasons a pupil has", () => {
  const f = (pupil_id: string, n: number, week_start = "2026-12-20") =>
    ({ pupil_id, week_start, reasons: Array.from({ length: n }) });
  const out = inRosterOrder([f("c", 3), f("a", 1), f("x", 2), f("b", 2), f("a", 1, "2026-12-13")], ["a", "b", "c"]);
  assert.deepEqual(out.map((x) => `${x.pupil_id}${x.week_start.slice(8)}`), ["a20", "a13", "b20", "c20", "x20"]);
});

test("the copilot and support tabs are open on every class", () => {
  const tabs = readFileSync(new URL("./class-tabs.ts", import.meta.url), "utf8");
  for (const key of ["copilot", "support"]) {
    assert.match(tabs, new RegExp(`key: "${key}", path: "/${key}", ready: true`));
    assert.equal(typeof at(en, `b1.tabs.${key}`), "string");
    assert.equal(typeof at(ar, `b1.tabs.${key}`), "string");
  }
});
