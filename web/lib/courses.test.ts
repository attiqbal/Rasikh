import assert from "node:assert/strict";
import { test } from "node:test";
import { liveExams, outlineOf } from "./catalogue.ts";
import { buildPath } from "./learning-path.ts";
import { skillName } from "./catalogue.ts";
import { examOfId, examOfPath, examQuery, hasUnitChecks, pathFor, practiceSections, resolveCourse, unitCheckSubjects } from "./courses.ts";

test("lesson, skill and video ids name their course", () => {
  assert.equal(examOfId("LESSON-GRE-VR-01"), "gre");
  assert.equal(examOfId("GM-DI-01_concept-01"), "gmat");
  assert.equal(examOfId("GMAT-INTRO_intro-01"), "gmat");
  assert.equal(examOfId("LESSON-MATH-ALG-01"), "sat");
  assert.equal(examOfPath("/app/s/abc/lessons/LESSON-GRE-QR-02"), "gre");
  assert.equal(examOfPath("/app/s/abc/watch/GM-QR-01_concept-01"), "gmat");
  assert.equal(examOfPath("/app/s/abc/lessons"), null);
  assert.equal(examOfPath("/app/s/abc/practice"), null);
});

test("the shown course is always one the student has", () => {
  assert.equal(resolveCourse(["sat", "gre"], {}), "sat");
  assert.equal(resolveCourse(["sat", "gre"], { stored: "gre" }), "gre");
  assert.equal(resolveCourse(["sat", "gre"], { stored: "gre", param: "sat" }), "sat");
  assert.equal(resolveCourse(["sat", "gre"], { stored: "sat", path: "gre" }), "gre");
  assert.equal(resolveCourse(["sat"], { stored: "gmat", param: "gre", path: "gre" }), "sat");
  assert.equal(resolveCourse(["gmat"], {}), "gmat");
  assert.equal(resolveCourse([], { stored: "gre" }), "sat");
});

test("API calls name the course unless it is the SAT", () => {
  assert.equal(examQuery("sat"), "");
  assert.equal(examQuery("gre"), "?exam=gre");
  assert.equal(examQuery("gmat", "&"), "&exam=gmat");
});

test("every live course has a path that lists each of its skills once", () => {
  for (const e of liveExams) {
    const path = pathFor(e.id);
    const skills = path.subjects.flatMap((s) => s.units.flatMap((u) => u.skills));
    assert.ok(skills.length > 0, e.id);
    assert.equal(new Set(skills).size, skills.length, e.id);
    const outline = outlineOf(e.id);
    if (outline) assert.equal(skills.length, outline.totals.skills, e.id);
    assert.equal(new Set(path.subjects.flatMap((s) => s.units.map((u) => u.id))).size, path.subjects.flatMap((s) => s.units).length);
  }
  assert.equal(pathFor("gre"), pathFor("gre"), "paths are built once");
});

test("every live course has unit checks, except for its essay unit; essay sections are not practice sections", () => {
  for (const e of liveExams) assert.equal(hasUnitChecks(e.id), true, e.id);
  const gre = buildPath("s1", null, null, pathFor("gre"));
  const units = gre.subjects.flatMap((s) => s.units);
  assert.equal(units.find((u) => u.id === "GRE-W1")?.check, 0, "the essay unit has no check");
  assert.ok(units.filter((u) => u.id !== "GRE-W1").every((u) => u.check >= 10 && u.check <= 20));
  const gmat = buildPath("s1", null, null, pathFor("gmat"));
  assert.ok(gmat.subjects.flatMap((s) => s.units).every((u) => u.check >= 10 && u.check <= 20));
  // The Practice page lists a check for every unit but the essay unit, and names skills in words.
  const listed = unitCheckSubjects("gre").flatMap((s) => s.units);
  assert.equal(listed.some((u) => u.id === "GRE-W1"), false);
  assert.equal(listed.length, units.length - 1);
  assert.ok(unitCheckSubjects("gre").every((s) => s.units.length > 0));
  for (const e of liveExams) {
    for (const u of unitCheckSubjects(e.id).flatMap((s) => s.units)) for (const k of u.skills) assert.notEqual(skillName(k), k, k);
  }
  assert.deepEqual(practiceSections("sat").map((s) => s.value), ["reading_writing", "math"]);
  assert.deepEqual(practiceSections("gre").map((s) => s.value), ["verbal_reasoning", "quantitative_reasoning"]);
  assert.deepEqual(practiceSections("gmat").map((s) => s.value), ["quantitative_reasoning", "verbal_reasoning", "data_insights"]);
});
