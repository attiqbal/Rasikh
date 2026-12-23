// What each notification says and where it leads. The server sends a template name and ids only,
// never message text; a template this table does not know still shows a plain line.

type Note = { template: string; data: Record<string, string | number | boolean | null> };

const TABLE: Record<string, { key: string; href: (d: Note["data"]) => string }> = {
  "b5.notice": { key: "notice", href: () => "/app/notices" },
  "safety.urgent_notice": { key: "urgentNotice", href: () => "/app/notices" },
  "b5.message": { key: "message", href: (d) => (d.thread_id ? `/app/messages/${d.thread_id}` : "/app/messages") },
  "b5.weekly_message": { key: "weekly", href: (d) => (d.pupil_id ? `/app/child/${d.pupil_id}/week` : "/app/school") },
  "b5.portfolio_item": { key: "portfolio", href: (d) => (d.pupil_id ? `/app/child/${d.pupil_id}/portfolio` : "/app/school") },
  "b3.assignment_set": { key: "assignment", href: () => "/app/pupil" },
  "b3.feedback_ready": { key: "feedback", href: () => "/app/pupil" },
  "wellbeing.asksToTalk": { key: "asksToTalk", href: () => "/app/school" },
  "b1.absence_guardian": { key: "absence", href: (d) => (d.pupil_id ? `/app/child/${d.pupil_id}` : "/app/school") },
  "b8.closure_declared": { key: "closure", href: () => "/app/school" },
  "b8.closure_declared_staff": { key: "closure", href: () => "/app/school" },
  "b8.closure_ended": { key: "closureEnded", href: () => "/app/school" },
  "b8.closure_ended_staff": { key: "closureEnded", href: () => "/app/school" },
};

export function notificationView(n: Note): { key: string; href: string; title: string } {
  const row = TABLE[n.template] ?? (n.template.startsWith("b6.") || n.template.startsWith("safety.")
    ? { key: "welfare", href: () => "/app/school" } : { key: "other", href: () => "/app/school" });
  return { key: row.key, href: row.href(n.data), title: typeof n.data.title === "string" ? n.data.title : "" };
}
