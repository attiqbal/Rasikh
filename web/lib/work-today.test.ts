import { test } from "node:test";
import assert from "node:assert/strict";
import { checksOpen, marking, openNotices, unreadMessages, workDue } from "./work-today.ts";
import { FORBIDDEN_KEYS, planToday } from "./today.ts";
import type { MyAssignment } from "./assignments.ts";
import type { Notice, Thread } from "./family.ts";

const work = (id: string, over: Partial<MyAssignment> = {}): MyAssignment => ({
  id, class_id: "c", kind: "homework", subject: "arabic", title: `Task ${id}`, instructions: "", standard_ids: [], task_tags: [],
  rubric_id: null, max_points: null, response_types: ["text", "ink", "file"], required_input: null, estimated_minutes: 15, supervised: false,
  opens_at: "2026-12-20T05:00:00Z", due_at: "2026-12-24T12:00:00Z", late_until: null, status: "published", criteria: null,
  accepting: true, late_now: false, submission: null, ...over,
});
const sent = (status: "draft" | "submitted" | "returned") => ({
  id: "s", assignment_id: "a", pupil_id: "p", status, round: 1, text: null, file_ids: [], ink_ids: [], late: false, submitted_at: null,
});

test("a pupil sees work they can still hand in, not work handed in, closed or done in class", () => {
  const items = workDue([
    work("a"), work("b", { submission: sent("draft") }), work("c", { submission: sent("submitted") }),
    work("d", { submission: sent("returned") }), work("e", { accepting: false }), work("f", { response_types: [] }),
  ]);
  assert.deepEqual(items.map((i) => i.id), ["a", "b"]);
  assert.deepEqual(items[0].inputs, ["keyboard", "ink", "photo"]);
  assert.equal(items[0].minutes, 15);
});

test("open checks and practice, until one sitting is finished", () => {
  const a = (assignment_id: string, kind: string, statuses: string[]) => ({
    assignment_id, kind, subject: "qatar_history", closes_at: "2026-12-24T12:00:00Z",
    sittings: statuses.map((status, i) => ({ sitting_id: `${i}`, status })),
  });
  const items = checksOpen({ assignments: [a("1", "diagnostic", []), a("2", "practice", ["in_progress"]), a("3", "check_in", ["submitted"])], focus: [], labels: {} });
  assert.deepEqual(items.map((i) => [i.id, i.kind]), [["1", "check"], ["2", "task"]]);
  assert.deepEqual(items[0].varKeys, { subject: "b7.subjects.qatarHistory" });
});

test("marking says how many answers wait, and never whose", () => {
  const [i] = marking([{ assignment_id: "a", class_id: "c", title: "Describe your home", waiting: 7 }]);
  assert.deepEqual(i.titleVars, { title: "Describe your home", n: 7 });
  assert.equal(i.minutes, 21);
});

test("unread messages are one item, and one conversation opens directly", () => {
  const th = (id: string, unread: number) => ({ id, unread }) as Thread;
  assert.deepEqual(unreadMessages([th("a", 0)]), []);
  assert.equal(unreadMessages([th("a", 2), th("b", 0)])[0].href, "/app/messages/a");
  const [both] = unreadMessages([th("a", 2), th("b", 1)]);
  assert.equal(both.href, "/app/messages");
  assert.deepEqual(both.titleVars, { n: 3 });
});

test("notices stay until read, and until confirmed when the school asked for that", () => {
  const n = (id: string, read: boolean, needs_ack = false, acknowledged = false) => ({ id, read, needs_ack, acknowledged }) as Notice;
  const items = openNotices([n("a", false), n("b", true), n("c", true, true), n("d", true, true, true)], (x) => x.id);
  assert.deepEqual(items.map((i) => [i.id, i.titleKey]), [["a", "today.notice"], ["c", "today.noticeConfirm"]]);
});

test("none of these is dropped by the calm rules", () => {
  const items = [...workDue([work("a")]), ...marking([{ assignment_id: "m", class_id: "c", title: "x", waiting: 1 }])];
  assert.ok(items.every((i) => !FORBIDDEN_KEYS.test(i.titleKey)));
  assert.equal(planToday(items, { now: new Date("2026-12-23T08:00:00Z"), audience: "staff" }).next.length, 2);
});
