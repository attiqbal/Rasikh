// Shapes and calls for the schools API (Rasikh WS3, backend module app/modules/schools).
// The server checks memberships on every call; these pages only choose what to show.

import { api, get, newKey, post, put } from "@/lib/api";

export type Membership = {
  role: "authority_admin" | "school_admin" | "school_leader" | "teacher" | "welfare_team" | "parent" | "pupil";
  organisation_id: string;
  scope_level: "nation" | "region" | "school" | "class";
  scope_id: string;
};
export type ConsentStatus = "not_needed" | "pending" | "given" | "withdrawn";
export type ClassRef = { id: string; name: string; grade: number };
export type SchoolsMe = {
  rasikh_staff: boolean;
  memberships: Membership[];
  pupil?: { id: string; display_name: string; grade: number; organisation_id: string; ai_help: boolean; classes: ClassRef[] };
  children: { id: string; display_name: string; grade: number; organisation_id: string; consent_status: ConsentStatus; classes: ClassRef[] }[];
  /** Display settings from the school (item 27); absent from older servers. */
  experience?: Experience;
};
export type Experience = {
  large_type_max_grade: number;
  handwriting_recognition: boolean;
  voice_staff_cloud?: boolean;
  quiet_hours: { start: number; end: number; for: "pupil" | "adult" };
  quiet_now: boolean;
};

/** "HH:00" quiet-hour bounds for the Today planner; the old fixed 20:00 to 07:00 when unknown. */
export function quietWindow(e: Experience | undefined): { start: string; end: string } {
  const hh = (n: number) => `${String(n).padStart(2, "0")}:00`;
  return e ? { start: hh(e.quiet_hours.start), end: hh(e.quiet_hours.end) } : { start: "20:00", end: "07:00" };
}
export type School = {
  id: string;
  name: string;
  name_ar: string | null;
  region_id: string | null;
  curriculum_type: string;
  school_type: string;
  voucher: boolean;
  data_controller: string;
  my_roles: string[];
};
export type SchoolClass = { id: string; organisation_id: string; name: string; grade: number; academic_year: string };
export type Staff = { membership_id: string; email: string; role: string; scope_level: string };
export type ClassDetail = SchoolClass & {
  can_manage: boolean;
  teachers: { membership_id: string; email: string }[];
  pupils: { id: string; display_name: string; username: string; generated: boolean; consent_status: ConsentStatus }[];
  join_requests: { id: string; display_name: string; created_at: string }[];
};
export type SignIn = { pupil_id: string; display_name: string; username: string; secret: string };
export type Setting = {
  key: string;
  description: string;
  class: "display" | "measurement";
  type: "bool" | "int" | "str";
  value: boolean | number | string;
  source: string;
  locked_at: string | null;
  minimum: number | null;
  maximum: number | null;
  choices: (boolean | number | string)[] | null;
  locally_configured: boolean;
  this_level_may_set: boolean;
  set_here: { value: unknown; locked: boolean } | null;
};
export type Term = { seq: number; name: string; name_ar: string | null; starts_on: string; ends_on: string };
export type CalendarOut = {
  academic_year: string;
  calendar: { structure: string; source: string; locked_at: string | null; terms: Term[] } | null;
};

const S = "/schools";
export const schoolsApi = {
  me: () => get<SchoolsMe>(`${S}/me`),
  school: (org: string) => get<School>(`${S}/orgs/${org}`),
  classes: (org: string) => get<{ classes: SchoolClass[] }>(`${S}/orgs/${org}/classes`),
  staff: (org: string) => get<{ staff: Staff[] }>(`${S}/orgs/${org}/staff`),
  grantStaff: (org: string, email: string, role: string) => put(`${S}/orgs/${org}/staff`, { email, role }),
  revokeStaff: (org: string, id: string) => api("DELETE", `${S}/orgs/${org}/staff/${id}`),
  createClass: (org: string, body: { name: string; grade: number; academic_year: string }) =>
    post<SchoolClass>(`${S}/orgs/${org}/classes`, body, newKey("class")),
  klass: (id: string) => get<ClassDetail>(`${S}/classes/${id}`),
  assignTeacher: (id: string, email: string) => put(`${S}/classes/${id}/teachers`, { email }),
  unassignTeacher: (id: string, m: string) => api("DELETE", `${S}/classes/${id}/teachers/${m}`),
  generated: (id: string, count: number) =>
    post<{ sign_ins: SignIn[] }>(`${S}/classes/${id}/generated-pupils`, { count }, newKey("gen")),
  addPupils: (id: string, names: string[]) =>
    post<{ sign_ins: SignIn[] }>(`${S}/classes/${id}/pupils`, { names }, newKey("pupils")),
  leave: (pupil: string) => post(`${S}/pupils/${pupil}/leave`),
  parentConsent: (pupil: string, give: boolean) => put<{ consent_status: ConsentStatus }>(`${S}/children/${pupil}/consent`, { give }),
  joinCode: (id: string) => post<{ code: string; expires_at: string }>(`${S}/classes/${id}/join-codes`, undefined, newKey("code")),
  revokeCodes: (id: string) => api<{ revoked: number }>("DELETE", `${S}/classes/${id}/join-codes`),
  decide: (id: string, req: string, approve: boolean) => put(`${S}/classes/${id}/join-requests/${req}`, { approve }),
  reset: (pupil: string) => post<SignIn>(`${S}/pupils/${pupil}/reset-sign-in`, undefined, newKey("reset")),
  settings: (level: string, id: string) => get<{ settings: Setting[] }>(`${S}/settings/${level}/${id}`),
  setSetting: (level: string, id: string, key: string, body: { value?: unknown; locked?: boolean }) =>
    put<{ changed: boolean }>(`${S}/settings/${level}/${id}/${key}`, body),
  calendar: (level: string, id: string, year: string) => get<CalendarOut>(`${S}/calendars/${level}/${id}/${year}`),
  setCalendar: (level: string, id: string, year: string, body: { structure: string; locked: boolean; terms: Omit<Term, "seq">[] }) =>
    put<CalendarOut>(`${S}/calendars/${level}/${id}/${year}`, body),
};

/** The school year a date falls in: 1 July starts a new one ("2026-2027"). */
export function schoolYear(d = new Date()): string {
  const y = d.getMonth() >= 6 ? d.getFullYear() : d.getFullYear() - 1;
  return `${y}-${y + 1}`;
}

/** Schools where this person holds a staff role, with their roles in each. */
export function staffSchools(me: SchoolsMe): Map<string, Set<string>> {
  const out = new Map<string, Set<string>>();
  for (const m of me.memberships) {
    if (!["school_admin", "school_leader", "teacher", "welfare_team"].includes(m.role)) continue;
    if (!out.has(m.organisation_id)) out.set(m.organisation_id, new Set());
    out.get(m.organisation_id)!.add(m.role);
  }
  return out;
}
