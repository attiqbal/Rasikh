import assert from "node:assert/strict";
import test from "node:test";
import { accessLengthKey, accessLine, accessLineT, cardBullets, type SitePackage } from "./packages.ts";
import { courseHasVideos } from "./catalogue.ts";

const sprint = {
  id: "sprint", kind: "plan", name: "Sprint", label: "", summary: "", price_cents: 3900, access_days: 45,
  features: ["study_plan:sprint"], bullets: ["4 full mocks at the right moments", "45 days of access"], highlight: false, active: true, sort: 1,
} as SitePackage;

test("a plan card says the plan length once and the longer access once", () => {
  assert.match(accessLine(sprint), /plan runs 30 days.*access for 45 days/);
  assert.deepEqual(cardBullets(sprint), ["4 mocks scheduled for you"]);
});

test("the free card has no plan length", () => {
  assert.equal(accessLine({ ...sprint, kind: "free" }), "Free for as long as you like");
});

test("only the SAT promises short videos on public pages", () => {
  assert.equal(courseHasVideos("sat"), true);
  assert.equal(courseHasVideos("gre"), false);
  assert.equal(courseHasVideos("gmat"), false);
});

test("the access length key matches the English wording", () => {
  assert.deepEqual(accessLengthKey(null), { key: "always", n: 0 });
  assert.deepEqual(accessLengthKey(120), { key: "months", n: 4 });
  assert.deepEqual(accessLengthKey(30), { key: "month", n: 1 });
  assert.deepEqual(accessLengthKey(45), { key: "days", n: 45 });
});

test("the translated access line uses the same lengths as the English one", () => {
  const t = (k: string, v?: Record<string, string | number>) => (v ? `${k}${JSON.stringify(v)}` : k);
  assert.equal(accessLineT({ ...sprint, kind: "free" }, t), "pkgs.line.free");
  assert.equal(accessLineT(sprint, t), 'pkgs.line.plan{"plan":"pkgs.length.days{\\"n\\":30}","access":"pkgs.length.days{\\"n\\":45}"}');
  assert.equal(accessLineT({ ...sprint, access_days: 120, features: [] }, t), 'pkgs.line.once{"access":"pkgs.length.months{\\"n\\":4}"}');
});
