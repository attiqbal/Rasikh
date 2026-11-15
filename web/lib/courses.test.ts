import assert from "node:assert/strict";
import { test } from "node:test";
import { liveExams, outlineOf } from "./catalogue.ts";
import { examOfId, examOfPath, examQuery, hasUnitChecks, pathFor, practiceSections, resolveCourse } from "./courses.ts";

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

test("only the SAT has unit checks, and essay sections are not practice sections", () => {
  assert.equal(hasUnitChecks("sat"), true);
  assert.equal(hasUnitChecks("gre"), false);
  assert.deepEqual(practiceSections("sat").map((s) => s.value), ["reading_writing", "math"]);
  assert.deepEqual(practiceSections("gre").map((s) => s.value), ["verbal_reasoning", "quantitative_reasoning"]);
  assert.deepEqual(practiceSections("gmat").map((s) => s.value), ["quantitative_reasoning", "verbal_reasoning", "data_insights"]);
});
