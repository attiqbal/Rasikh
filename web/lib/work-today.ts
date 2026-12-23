// Pure helpers for what is waiting on the Today view: work to do (pupils), work to mark
// (teachers), unread messages and notices. No app imports, so node --test can load them.
import type { TodayItem } from "./today.ts";
import type { MyAssignment } from "./assignments.ts";
import type { MyWork } from "./rasikh.ts";
import type { Notice, Thread } from "./family.ts";

/** Homework and classwork a pupil can still hand in. Work already handed in is off their mind. */
export function workDue(assignments: MyAssignment[]): TodayItem[] {
  return assignments
    .filter((a) => a.accepting && a.response_types.length > 0 && (!a.submission || a.submission.status === "draft"))
    .map((a) => ({
      id: a.id, source: "b3", kind: "task" as const, titleKey: "today.work", titleVars: { title: a.title },
      href: "/app/pupil#work", dueAt: a.due_at, minutes: a.estimated_minutes,
      inputs: a.response_types.flatMap((r) => (r === "ink" ? (["ink"] as const) : r === "text" ? (["keyboard"] as const) : (["photo"] as const))),
    }));
}

/** Checks and practice that are open and not finished. */
export function checksOpen(work: MyWork): TodayItem[] {
  return work.assignments
    .filter((a) => !a.sittings.some((s) => s.status !== "in_progress"))
    .map((a) => ({
      id: a.assignment_id, source: "ws4", kind: a.kind === "practice" ? ("task" as const) : ("check" as const),
      titleKey: a.kind === "practice" ? "today.practice" : "today.check", varKeys: { subject: `b7.subjects.${a.subject === "qatar_history" ? "qatarHistory" : a.subject}` },
      href: "/app/pupil#open", dueAt: a.closes_at,
    }));
}

export type ToMark = { assignment_id: string; class_id: string; title: string; waiting: number };

/** Answers waiting for the teacher, oldest first (the server's order). About three minutes each. */
export function marking(rows: ToMark[]): TodayItem[] {
  return rows.map((r) => ({
    id: r.assignment_id, source: "b3", kind: "task" as const, titleKey: "today.toMark",
    titleVars: { title: r.title, n: r.waiting }, href: `/app/school/class/${r.class_id}/assignments`, minutes: r.waiting * 3,
  }));
}

/** One item for all unread messages, so a busy inbox never fills the screen. */
export function unreadMessages(threads: Thread[]): TodayItem[] {
  const waiting = threads.filter((x) => (x.unread ?? 0) > 0);
  if (waiting.length === 0) return [];
  const n = waiting.reduce((sum, x) => sum + (x.unread ?? 0), 0);
  return [{
    id: "unread", source: "b5.messages", kind: "message", titleKey: "today.messages", titleVars: { n },
    href: waiting.length === 1 ? `/app/messages/${waiting[0].id}` : "/app/messages", minutes: Math.min(waiting.length * 2, 20),
  }];
}

/** Unread notices, or read ones still waiting for the family's confirmation. */
export function openNotices(notices: Notice[], title: (n: Notice) => string): TodayItem[] {
  return notices.filter((n) => !n.read || (n.needs_ack && !n.acknowledged)).map((n) => ({
    id: n.id, source: "b5.notices", kind: "notice" as const, titleKey: n.needs_ack && !n.acknowledged ? "today.noticeConfirm" : "today.notice",
    titleVars: { title: title(n) }, href: "/app/notices", minutes: 1,
  }));
}
