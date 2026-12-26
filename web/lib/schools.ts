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
  /** The name a school knows this person by (a pupil, or staff the school has named). Never an email or username. */
  name?: string;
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
  /** Pupils only: the highest grade that keeps a portfolio at this school. */
  portfolio_max_grade?: number;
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
export type Staff = { membership_id: string; email: string; name?: string | null; role: string; scope_level: string };
export type ClassDetail = SchoolClass & {
  can_manage: boolean;
  teachers: { membership_id: string; email: string; name?: string | null }[];
  pupils: { id: string; display_name: string; username: string; generated: boolean; consent_status: ConsentStatus }[];
  join_requests: { id: string; display_name: string; created_at: string }[];
};
export type SignIn = { pupil_id: string; display_name: string; username: string; secret: string };
export type Setting = {
  key: string;
  name: string;
  name_ar: string;
  description: string;
  description_ar: string | null;
  group: { key: string; name: string; name_ar: string };
  /** Words for choices that are codes, by code. */
  choice_labels: Record<string, { name: string; name_ar: string }>;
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
  set_here: { value: unknown; locked: boolean; minimum: number | null; maximum: number | null; choices: (boolean | number | string)[] | null } | null;
};
type SettingRecord = { value: boolean | number | string | null; locked: boolean };
export type SettingChange = { old: SettingRecord | null; new: SettingRecord | null; by: string | null; at: string; reason: string | null };
/** Everything empty clears what this level has set, so the value is inherited again. */
export type SettingBody = { value?: unknown; locked?: boolean; minimum?: number | null; maximum?: number | null; choices?: unknown[] | null; reason?: string | null };
export type Term = { seq: number; name: string; name_ar: string | null; starts_on: string; ends_on: string };
export type CalendarOut = {
  academic_year: string;
  calendar: { structure: string; source: string; locked_at: string | null; terms: Term[] } | null;
};

export type JoinStatus = "pending" | "approved" | "refused" | "collected";
export type AuthoritySchool = { id: string; name: string; name_ar: string | null; region_id: string | null; curriculum_type: string; voucher: boolean; classes: number };

const S = "/schools";
export const schoolsApi = {
  me: () => get<SchoolsMe>(`${S}/me`),
  school: (org: string) => get<School>(`${S}/orgs/${org}`),
  classes: (org: string) => get<{ classes: SchoolClass[] }>(`${S}/orgs/${org}/classes`),
  staff: (org: string) => get<{ staff: Staff[] }>(`${S}/orgs/${org}/staff`),
  grantStaff: (org: string, email: string, role: string, name?: string) => put(`${S}/orgs/${org}/staff`, { email, role, name }),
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
  /** A school admin records a signed paper form, or that a parent has withdrawn. */
  schoolConsent: (pupil: string, give: boolean, reference: string | null) => put<{ consent_status: ConsentStatus }>(`${S}/pupils/${pupil}/consent`, { give, reference }),
  parentConsent: (pupil: string, give: boolean) => put<{ consent_status: ConsentStatus }>(`${S}/children/${pupil}/consent`, { give }),
  joinCode: (id: string) => post<{ code: string; expires_at: string }>(`${S}/classes/${id}/join-codes`, undefined, newKey("code")),
  revokeCodes: (id: string) => api<{ revoked: number }>("DELETE", `${S}/classes/${id}/join-codes`),
  decide: (id: string, req: string, approve: boolean) => put(`${S}/classes/${id}/join-requests/${req}`, { approve }),
  reset: (pupil: string) => post<SignIn>(`${S}/pupils/${pupil}/reset-sign-in`, undefined, newKey("reset")),
  settings: (level: string, id: string) => get<{ settings: Setting[] }>(`${S}/settings/${level}/${id}`),
  setSetting: (level: string, id: string, key: string, body: SettingBody) =>
    put<{ changed: boolean }>(`${S}/settings/${level}/${id}/${key}`, body),
  settingHistory: (level: string, id: string, key: string) => get<{ history: SettingChange[] }>(`${S}/settings/${level}/${id}/${key}/history`),
  expected: (id: string, names: string[]) => post<{ added: number }>(`${S}/classes/${id}/expected-pupils`, { names }, newKey("expected")),
  join: (code: string, display_name: string) => post<{ ticket: string; status: JoinStatus }>(`${S}/join`, { code, display_name }),
  collectJoin: (ticket: string) => post<{ status: JoinStatus; sign_in: SignIn | null }>(`${S}/join/collect`, { ticket }),
  authoritySchools: (id: string) => get<{ schools: AuthoritySchool[] }>(`${S}/authorities/${id}/schools`),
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
