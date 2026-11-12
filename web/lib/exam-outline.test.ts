// GRE and GMAT outlines build from their own blueprints; both exams are listed (live) since 2026-11-12.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { buildExamOutline } from "../scripts/build-catalogue.mjs";
import { exams } from "./catalogue.ts";

const skillCount = (id: string) =>
  JSON.parse(readFileSync(`../content/${id}/blueprint/skills.json`, "utf8")).skills.length;

for (const id of ["gre", "gmat"]) {
  test(`${id} outline lists every skill once and is in the bundle as a listed exam`, () => {
    const outline = buildExamOutline(id);
    const listed = outline.sections.flatMap((s: any) => s.domains.flatMap((d: any) => d.skills));
    assert.equal(listed.length, skillCount(id));
    assert.equal(new Set(listed.map((k: any) => k.id)).size, listed.length);
    assert.ok(outline.totals.lessons >= 2);
    assert.ok(exams.some((e) => e.id === id), "listed exams reach the web bundle");
  });
}

test("GRE sections keep the real timing and GMAT has three 45-minute sections", () => {
  const gre = buildExamOutline("gre").sections as any[];
  assert.deepEqual(gre.map((s) => s.minutes), [30, 41, 47]);
  const gmat = buildExamOutline("gmat").sections as any[];
  assert.deepEqual(gmat.map((s) => s.minutes), [45, 45, 45]);
});

for (const id of ["cfa-l1", "cfa-l2", "cfa-l3"]) {
  test(`${id} outline has one entry per topic, every skill once, and stays out of the bundle`, () => {
    const outline = buildExamOutline(id);
    const listed = outline.sections.flatMap((s: any) => s.domains.flatMap((d: any) => d.skills));
    assert.equal(listed.length, skillCount(id));
    assert.equal(new Set(listed.map((k: any) => k.id)).size, listed.length);
    assert.equal(outline.totals.lessons, skillCount(id));
    assert.ok(outline.sections.every((s: any) => s.weight && s.name));
    assert.ok(!exams.some((e) => e.id === id), "unlisted exams must not reach the web bundle");
  });
}

test("CFA Level III marks its three pathways and Level I lists ten topics in study order", () => {
  const l3 = buildExamOutline("cfa-l3").sections as any[];
  assert.deepEqual(l3.filter((s) => s.pathway).map((s) => s.id).sort(), ["PMK", "PMP", "PWP"]);
  const l1 = buildExamOutline("cfa-l1").sections as any[];
  assert.equal(l1.length, 10);
  assert.equal(l1[0].id, "ETH");
});
