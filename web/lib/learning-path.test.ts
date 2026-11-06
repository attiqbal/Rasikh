import assert from "node:assert/strict";
import { test } from "node:test";
import type { LessonList, Video } from "./api.ts";
import { catalogue, learningPath } from "./catalogue.ts";
import { buildPath, findStep, stepAfter, unitCheckSize } from "./learning-path.ts";

const video = (label: string, extra: Partial<Video> = {}): Video => ({
  label, skill_id: null, kind: "basics", group: "basics", draft: true, title: label, seconds: 60,
  status: "coming", src: null, captions: null, exercise: null, ...extra,
});

test("the path teaches every skill once, with Math first and foundations before lessons", () => {
  const all = catalogue.sections.flatMap((s) => s.domains.flatMap((d) => d.skills.map((k) => k.id)));
  const taught = learningPath.subjects.flatMap((s) => s.units.flatMap((u) => u.skills));
  assert.deepEqual([...taught].sort(), [...all].sort());
  assert.deepEqual(learningPath.subjects.map((s) => s.id), ["math", "reading_writing", "test_day"]);
  const view = buildPath("s1", null, null);
  const m1 = view.subjects[0].units[0];
  assert.equal(m1.steps[0].kind, "video"); // basics video before the first lesson
  assert.equal(m1.steps.at(-1)?.kind, "lesson");
  assert.equal(view.next?.key, learningPath.start.videos[0].label); // nothing done: start at the top
});

test("progress comes from watched videos and lesson state", () => {
  const first = learningPath.subjects[0].units[0];
  const lessons: LessonList = {
    orientation: learningPath.start.videos.map((v) => video(v.label, { watched: true, seconds_watched: 60 })),
    library: { basics: [video(first.basics[0].label, { seconds_watched: 20 })], test_day: [], trap: [], app: [], promo: [] },
    lessons: [
      { lesson_id: "L1", skill_id: first.skills[0], title: "t", summary: "", minutes: 5, unreviewed: false, version: 1,
        furthest_block: 0, completed: true, questions: 10, section: "math", domain: null, videos: 4, videos_ready: 0, videos_watched: 4 },
      { lesson_id: "L2", skill_id: first.skills[1], title: "t", summary: "", minutes: 5, unreviewed: false, version: 1,
        furthest_block: 2, completed: false, questions: 10, section: "math", domain: null, videos: 4, videos_ready: 0, videos_watched: 0 },
    ],
  };
  const view = buildPath("s1", lessons, null);
  assert.equal(view.start.done, view.start.total);
  const unit = view.subjects[0].units[0];
  const byKey = Object.fromEntries(unit.steps.map((s) => [s.key, s.status]));
  assert.equal(byKey[first.basics[0].label], "doing");
  assert.equal(byKey[first.skills[0]], "done");
  assert.equal(byKey[first.skills[1]], "doing");
  assert.equal(unit.done, 1);
  // something already started comes before anything new
  assert.equal(view.next?.key, first.basics[0].label);
  assert.equal(findStep(view, first.skills[1])?.index, unit.steps.length - 1);
  // the step after a unit's last one is the first step of the next unit
  assert.equal(stepAfter(view, first.skills[1])?.key, view.subjects[0].units[1].steps[0].key);
});

test("unit check size matches the server rule", () => {
  assert.equal(unitCheckSize(0), 0);
  assert.equal(unitCheckSize(2), 10);
  assert.equal(unitCheckSize(3), 12);
  assert.equal(unitCheckSize(5), 10);
});
