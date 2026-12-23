import assert from "node:assert/strict";
import { test } from "node:test";
import { activeSchoolTab, schoolTabs, staffRows, usesSchool } from "./school-nav.ts";
import type { SchoolsMe, Staff } from "./schools.ts";

const me = (over: Partial<SchoolsMe>): SchoolsMe => ({ rasikh_staff: false, memberships: [], children: [], ...over });
const job = (role: string) => ({ role, scope_level: "school", scope_id: "o1", organisation_id: "o1" }) as unknown as SchoolsMe["memberships"][number];
const child = (id: string) => ({ id, display_name: id, grade: 4, organisation_id: "o1", consent_status: "given", classes: [] }) as SchoolsMe["children"][number];
const pupil = { id: "p1", display_name: "P", grade: 5, organisation_id: "o1", ai_help: false, classes: [] };
const keys = (m: SchoolsMe) => schoolTabs(m).map((t) => t.key);

test("each person gets a menu for what they do, never exam preparation", () => {
  assert.deepEqual(keys(me({ memberships: [job("teacher")] })), ["today", "school", "timetable", "messages"]);
  assert.deepEqual(keys(me({ memberships: [job("authority_admin")] })), ["today", "school"]);
  assert.deepEqual(keys(me({ pupil })), ["today", "learning", "timetable", "help"]);
  assert.deepEqual(keys(me({ children: [child("a")] })), ["today", "child", "messages", "notices"]);
  assert.deepEqual(keys(me({ children: [child("a"), child("b")] })), ["today", "children", "messages", "notices"]);
});

test("only a teacher has a week of their own; leaders open the school's", () => {
  const tab = (role: string) => schoolTabs(me({ memberships: [job(role)] })).find((t) => t.key === "timetable")?.href;
  assert.equal(tab("teacher"), "/app/timetable");
  assert.equal(tab("school_leader"), "/app/school/timetable/o1");
  assert.equal(tab("welfare_team"), undefined);
});

test("a teacher who is also a parent keeps the staff menu", () => {
  assert.equal(keys(me({ memberships: [job("teacher")], children: [child("a")] }))[1], "school");
});

test("someone with no school keeps the exam preparation menu", () => {
  assert.equal(usesSchool(me({})), false);
  assert.equal(usesSchool(null), false);
  assert.equal(usesSchool(undefined), false);
  assert.equal(usesSchool(me({ pupil })), true);
});

test("the right tab is lit, and the longest address wins", () => {
  const p = schoolTabs(me({ pupil }));
  assert.equal(activeSchoolTab(p, "/app/pupil/help"), "help");
  assert.equal(activeSchoolTab(p, "/app/pupil/pathway/c1"), "learning");
  assert.equal(activeSchoolTab(p, "/app/pupils"), null);
  const parent = schoolTabs(me({ children: [child("a")] }));
  assert.equal(activeSchoolTab(parent, "/app/child/a/week"), "child");
  assert.equal(activeSchoolTab(parent, "/app/account"), null);
});

test("a teacher with two classes is one row in the staff list", () => {
  const row = (id: string, email: string, scope_level: string) => ({ membership_id: id, email, role: "teacher", scope_level }) as Staff;
  const rows = staffRows([row("1", "a@x.qa", "school"), row("2", "a@x.qa", "class"), row("3", "a@x.qa", "class"), row("4", "b@x.qa", "class")]);
  assert.deepEqual(rows.map((r) => r.membership_id), ["1", "4"]);
});
