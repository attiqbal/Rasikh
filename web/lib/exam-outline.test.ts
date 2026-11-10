// GRE and GMAT outlines build from their own blueprints even though they are not in the bundle.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { buildExamOutline } from "../scripts/build-catalogue.mjs";
import { exams } from "./catalogue.ts";

const skillCount = (id: string) =>
  JSON.parse(readFileSync(`../content/${id}/blueprint/skills.json`, "utf8")).skills.length;

for (const id of ["gre", "gmat"]) {
  test(`${id} outline lists every skill once and stays out of the bundle`, () => {
    const outline = buildExamOutline(id);
    const listed = outline.sections.flatMap((s: any) => s.domains.flatMap((d: any) => d.skills));
    assert.equal(listed.length, skillCount(id));
    assert.equal(new Set(listed.map((k: any) => k.id)).size, listed.length);
    assert.ok(outline.totals.lessons >= 2);
    assert.ok(!exams.some((e) => e.id === id), "unlisted exams must not reach the web bundle");
  });
}

test("GRE sections keep the real timing and GMAT has three 45-minute sections", () => {
  const gre = buildExamOutline("gre").sections as any[];
  assert.deepEqual(gre.map((s) => s.minutes), [30, 41, 47]);
  const gmat = buildExamOutline("gmat").sections as any[];
  assert.deepEqual(gmat.map((s) => s.minutes), [45, 45, 45]);
});
