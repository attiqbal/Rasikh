// Shapes and calls for the timetable and attendance (Rasikh 2031 B1, backend modules
// app/modules/timetable and app/modules/attendance). The server checks every call (anything not
// visible is a 404); these pages only choose what to show.

import { ApiError, api, get, newKey, post, put } from "@/lib/api";
import { camel } from "@/lib/rasikh";

export type Subject = { id: string; code: string; name: string; name_ar: string | null; standards_subject: string | null; archived: boolean };
export type Period = { id: string; weekday: number; seq: number; label: string; starts_at: string; ends_at: string; kind: "lesson" | "break" };
export type Lesson = {
  id: string; period_id: string; weekday: number; seq: number; label: string; starts_at: string; ends_at: string;
  week: "all" | "A" | "B"; room: string | null; class_id: string; class_name: string | null; allocation_id: string;
  subject: Subject; teacher_id?: string; teacher?: string | null;
};
export type Week = { academic_year: string; school_days: number[]; two_week: boolean; periods: Period[]; lessons: Lesson[] };
export type Allocation = { id: string; class_id: string; subject: Subject; periods_per_week: number; scheduled: number; teacher_id?: string; teacher?: string | null };
export type MinutesCheck = { subject: string; required: number; planned: number; status: "met" | "short" | "upcoming"; would_meet: boolean; from_year: string; source: string; method: string };
export type ClassMinutes = { class_id: string; class_name: string; grade: number; minutes: Record<string, number>; rule_set: string; checks: MinutesCheck[] };
export type Overview = {
  class: { id: string; name: string; grade: number; academic_year: string; organisation_id: string };
  pupils: number; subjects: Allocation[]; can_allocate: boolean; can_edit_timetable: boolean; teaches?: boolean;
  minutes: ClassMinutes; timetable: Week;
};
export type SchoolWeek = Week & {
  classes: { id: string; name: string; grade: number }[]; allocations: Allocation[]; can_edit: boolean; can_allocate: boolean;
};
export type SolveOut = {
  method: string; applied: boolean;
  placed: { allocation_id: string; period_id: string; weekday: number; seq: number; class_name: string; subject: Subject }[];
  unplaced: { allocation_id: string; lessons: number; class_name: string; subject: Subject }[];
};
export type StaffImport = { id: string; applied: boolean; rows_total: number; rows_ok: number; problems: { row: number; code: string }[]; created_at: string | null };
export type PeriodIn = Omit<Period, "id">;

const T = "/timetable";
const y = (year: string) => `year=${encodeURIComponent(year)}`;
export const timetableApi = {
  subjects: (org: string) => get<Subject[]>(`${T}/schools/${org}/subjects`),
  addStandardSubjects: (org: string) => post<Subject[]>(`${T}/schools/${org}/subjects/standard`),
  addSubject: (org: string, body: { code: string; name: string; name_ar?: string; standards_subject?: string }) =>
    post<Subject>(`${T}/schools/${org}/subjects`, body, newKey("subject")),
  archiveSubject: (id: string) => post<Subject>(`${T}/subjects/${id}/archive`),
  allocations: (cls: string) => get<Allocation[]>(`${T}/classes/${cls}/allocations`),
  allocate: (cls: string, body: { subject_id: string; teacher_email: string; periods_per_week: number }) =>
    post<{ allocations: Allocation[] }>(`${T}/classes/${cls}/allocations`, body, newKey("alloc")),
  endAllocation: (id: string) => post<void>(`${T}/allocations/${id}/end`),
  periods: (org: string, year: string) => get<Period[]>(`${T}/schools/${org}/periods?${y(year)}`),
  setPeriods: (org: string, year: string, periods: PeriodIn[]) => put<Period[]>(`${T}/schools/${org}/periods?${y(year)}`, { periods }),
  school: (org: string, year: string) => get<SchoolWeek>(`${T}/schools/${org}?${y(year)}`),
  addLesson: (org: string, body: { allocation_id: string; period_id: string; week: string; room?: string }) =>
    post<{ id: string }>(`${T}/schools/${org}/lessons`, body, newKey("lesson")),
  removeLesson: (id: string) => api<void>("DELETE", `${T}/lessons/${id}`),
  moveLesson: (id: string, period_id: string, week?: "all" | "A" | "B") =>
    post<{ id: string; period_id: string; week: string }>(`${T}/lessons/${id}/move`, { period_id, week }),
  solve: (org: string, year: string, apply: boolean) => post<SolveOut>(`${T}/schools/${org}/solve?${y(year)}`, { apply }),
  minutes: (org: string, year: string) => get<{ academic_year: string; method: string; classes: ClassMinutes[]; short: number }>(`${T}/schools/${org}/minutes?${y(year)}`),
  klass: (cls: string) => get<Week & { class_id: string; class_name: string }>(`${T}/classes/${cls}`),
  overview: (cls: string) => get<Overview>(`${T}/classes/${cls}/overview`),
  me: (year: string) => get<Week & { role: "teacher" | "pupil" }>(`${T}/me?${y(year)}`),
  child: (pupil: string, year: string) => get<Week & { display_name: string }>(`${T}/children/${pupil}?${y(year)}`),
  importStaff: (org: string, csv: string, apply: boolean) => post<StaffImport>(`${T}/schools/${org}/staff-imports`, { csv, apply }, newKey("import")),
  imports: (org: string) => get<StaffImport[]>(`${T}/schools/${org}/staff-imports`),
};

export type AttendanceStatus = "present" | "late" | "absent" | "excused";
export type Register = {
  class_id: string; day: string; taken: boolean; statuses: AttendanceStatus[]; reasons: string[];
  pupils: { pupil_id: string; display_name: string; status: AttendanceStatus | null; reason: string | null }[];
};
export type Notice = {
  id: string; pupil_id: string; kind: "guardian" | "ministry"; absence_from: string; days: number;
  status: "due" | "sent" | "cancelled"; channel: string | null; reference: string | null; sent_at: string | null; display_name?: string | null;
};
const A = "/attendance";
export const attendanceApi = {
  enabled: (org: string) => get<{ enabled: boolean }>(`${A}/schools/${org}/enabled`),
  register: (cls: string, day: string) => get<Register>(`${A}/classes/${cls}/days/${day}`),
  take: (cls: string, day: string, marks: { pupil_id: string; status: AttendanceStatus; reason?: string | null }[]) =>
    put<Register & { notices: Notice[] }>(`${A}/classes/${cls}/days/${day}`, { marks }),
  notices: (org: string, all = false) => get<Notice[]>(`${A}/schools/${org}/notices${all ? "?all=true" : ""}`),
  recordSent: (id: string, channel: string, reference: string) => post<Notice>(`${A}/notices/${id}/sent`, { channel, reference }),
  child: (pupil: string) => get<{ pupil_id: string; days: { day: string; status: string }[] }>(`${A}/children/${pupil}`),
};

/** The stable `code` the timetable and attendance APIs send with a refusal, camelCased for a
 * message key under `b1.err`. */
export function b1Code(e: unknown): string | null {
  if (!(e instanceof ApiError)) return null;
  const d = e.detail as { code?: unknown } | undefined;
  return d && typeof d === "object" && typeof d.code === "string" ? camel(d.code) : null;
}

/** ISO weekday (1 Monday ... 7 Sunday) to a message key. */
export const WEEKDAY_KEYS: Record<number, string> = { 1: "mon", 2: "tue", 3: "wed", 4: "thu", 5: "fri", 6: "sat", 7: "sun" };
