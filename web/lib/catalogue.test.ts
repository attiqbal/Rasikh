// The checked-in course outline must match content/sat (run scripts/build-catalogue.mjs).
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { test } from "node:test";
import { catalogue, examName, exams, liveExams, skillName } from "./catalogue.ts";

test("lib/catalogue.json is up to date with content/sat", () => {
  execFileSync(process.execPath, ["scripts/build-catalogue.mjs", "--check"], { stdio: "inherit" });
});

test("every skill has a lesson and a readable name", () => {
  const skills = catalogue.sections.flatMap((s) => s.domains.flatMap((d) => d.skills));
  assert.equal(skills.length, catalogue.totals.skills);
  for (const k of skills) {
    assert.ok(k.lesson, `${k.id} has no lesson`);
    assert.notEqual(skillName(k.id), k.id);
  }
  assert.equal(skillName("NOT-A-SKILL"), "NOT-A-SKILL");
});

test("the exam list leads with live courses and keeps unlisted plans out of the bundle", () => {
  assert.equal(liveExams[0]?.id, "sat");
  assert.equal(examName("sat"), "Digital SAT");
  assert.ok(exams.every((e) => e.status === "live" || e.status === "planned"));
  assert.ok(exams.every((e) => e.disclaimer.includes("not affiliated")));
});
