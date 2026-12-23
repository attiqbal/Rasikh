// The main menu for people who use Rasikh through a school: staff, pupils and linked parents.
// Exam preparation keeps its own four tabs (components/app-nav.tsx). Pure, tested in
// school-nav.test.ts. Four tabs at most, so a phone's bottom bar never crowds.
import type { SchoolsMe, Staff } from "./schools.ts";

export type SchoolTab = { key: string; href: string; /** Message key. */ label: string; /** Paths that light this tab, besides its own. */ also: string[] };

const TODAY: SchoolTab = { key: "today", href: "/app/today", label: "schoolNav.today", also: ["/app/notifications"] };
const TIMETABLE: SchoolTab = { key: "timetable", href: "/app/timetable", label: "schoolNav.timetable", also: [] };
const MESSAGES: SchoolTab = { key: "messages", href: "/app/messages", label: "schoolNav.messages", also: [] };
const STAFF = ["school_admin", "school_leader", "teacher", "welfare_team"];

/** Works at a school or an authority, is a pupil, or is a parent the school has linked. */
export function usesSchool(me: SchoolsMe | null | undefined): boolean {
  return !!me && (me.memberships.length > 0 || me.children.length > 0 || !!me.pupil);
}

export function schoolTabs(me: SchoolsMe): SchoolTab[] {
  const school: SchoolTab = { key: "school", href: "/app/school", label: "schoolNav.school", also: ["/app/questions", "/app/national"] };
  const roles = new Set(me.memberships.map((m) => m.role as string));
  if (STAFF.some((r) => roles.has(r))) {
    // Only teachers have lessons of their own; leaders open the whole school's week instead.
    const lead = me.memberships.find((m) => m.role === "school_admin" || m.role === "school_leader");
    const week = roles.has("teacher") ? [TIMETABLE]
      : lead?.organisation_id ? [{ ...TIMETABLE, href: `/app/school/timetable/${lead.organisation_id}` }] : [];
    return [TODAY, school, ...week, MESSAGES];
  }
  if (me.memberships.some((m) => m.role === "authority_admin")) return [TODAY, school]; // an authority has no lessons or families of its own
  if (me.pupil) {
    return [
      TODAY,
      { key: "learning", href: "/app/pupil", label: "schoolNav.learning", also: ["/app/study", "/app/ai-lab", "/app/passport"] },
      TIMETABLE,
      { key: "help", href: "/app/pupil/help", label: "schoolNav.help", also: [] },
    ];
  }
  const one = me.children.length === 1 ? me.children[0] : null;
  return [
    TODAY,
    one
      ? { key: "child", href: `/app/child/${one.id}`, label: "schoolNav.child", also: ["/app/school"] }
      : { key: "children", href: "/app/school", label: "schoolNav.children", also: ["/app/child"] },
    MESSAGES,
    { key: "notices", href: "/app/notices", label: "schoolNav.notices", also: ["/app/surveys"] },
  ];
}

const under = (path: string, root: string) => path === root || path.startsWith(`${root}/`);

/** The tab a page belongs to: the longest matching address wins, so Help is not "My learning". */
export function activeSchoolTab(tabs: SchoolTab[], path: string): string | null {
  let best: { key: string; length: number } | null = null;
  for (const tab of tabs) {
    for (const root of [tab.href, ...tab.also]) {
      if (under(path, root) && (!best || root.length > best.length)) best = { key: tab.key, length: root.length };
    }
  }
  return best?.key ?? null;
}

/** A teacher with classes holds one role for the school and one per class: list the school's once. */
export function staffRows(staff: Staff[]): Staff[] {
  const whole = new Set(staff.filter((s) => s.scope_level !== "class").map((s) => `${s.role} ${s.email}`));
  return staff.filter((s) => s.scope_level !== "class" || !whole.has(`${s.role} ${s.email}`));
}
