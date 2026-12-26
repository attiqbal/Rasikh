// Shapes and calls for Rasikh's learning loop (WS4), reports (WS5) and learner profile (WS9).
// The server authorises every call (anything not visible is a 404); these pages only choose
// what to show. Practice results are study aids and are never shown as reported evidence.

import { api, get, newKey, post, put } from "@/lib/api";

export type Label = { code: string; text_ar: string; text_en: string | null; grade: number; provenance: string };
export type Labels = Record<string, Label>;

// ---- learning loop -------------------------------------------------------------------------
export type Window = {
  id: string; kind: "diagnostic" | "recheck" | "check_in"; subject: string; grade: number;
  level: string; opens_at: string; closes_at: string; supervised: boolean; locked: boolean;
  measurement_profile: string;
};
export type Assignment = { id: string; class_id: string; kind: string; window_id: string | null; opens_at: string; closes_at: string };
export type MyWork = {
  assignments: { assignment_id: string; kind: string; subject: string; closes_at: string; sittings: { sitting_id: string; status: string }[] }[];
  focus: { standard_id: string; reason: string }[];
  labels: Labels;
};
export type Question = {
  question_version_id: string; stem?: string; stimulus?: string; options?: string[];
  answer_type: string; unreviewed?: boolean; lang?: "en" | "ar";
};
// `answered` and `adaptive` (practice that picks each next question from the answers so far,
// adaptive-live-v1) were added 21 Dec 2026; older servers leave them out.
export type SittingView = {
  sitting_id: string; kind: string; status: string;
  // `is_correct` and `summary` come only with a finished practice: what the pupil answered and how it went.
  questions: (Question & { answered?: boolean; answer?: string; revision?: number; is_correct?: boolean | null })[];
  ask_confidence: boolean; adaptive?: boolean; summary?: { answered: number; right: number };
};
export type Saved = {
  question_version_id: string; revision: number; is_correct: boolean | null;
  feedback: { correct_answer?: string; explanation?: string } | null; suggest_break: boolean;
};
export type StandardResult = {
  standard_id: string; band: number | null; band_range: [number, number]; answers_scored: number;
  too_few_answers: boolean; below_minimum: boolean; method_version: string; profile: string;
  placeholder_note: string | null;
};
export type Results = { sitting_id: string; standards: StandardResult[]; labels: Labels };
export type Picture = {
  class_id: string; window_id: string; sat: number; roster: number; profile: string | null;
  placeholder_note: string | null; reportable: boolean;
  bands_by_standard: Record<string, Record<string, number>>;
  groups: { standard_id: string; pupils: string[] }[]; needs_recheck: string[]; labels: Labels;
};

const L = "/loop";
export const loopApi = {
  windows: (cls: string) => get<Window[]>(`${L}/classes/${cls}/windows`),
  assignCheck: (cls: string, window_id: string) => post<Assignment>(`${L}/classes/${cls}/checks`, { window_id }, newKey("check")),
  assignPractice: (cls: string, standard_ids: string[], opens_at: string, closes_at: string) =>
    post<Assignment>(`${L}/classes/${cls}/practice`, { standard_ids, opens_at, closes_at }, newKey("practice")),
  picture: (cls: string, win: string) => get<Picture>(`${L}/classes/${cls}/windows/${win}/picture`),
  mine: (cls: string, subject: string) => get<MyWork>(`${L}/classes/${cls}/mine?subject=${subject}`),
  start: (assignment: string, key: string) => post<{ id: string; kind: string; status: string }>(`${L}/assignments/${assignment}/sittings`, undefined, key),
  sitting: (id: string) => get<SittingView>(`${L}/sittings/${id}`),
  answer: (id: string, q: string, body: { answer: string; revision: number; time_ms?: number; confidence?: string }) =>
    put<Saved>(`${L}/sittings/${id}/answers/${q}`, body),
  hint: (id: string, q: string) => post<{ hint: string | null; hints_used: number; hints_available: number }>(`${L}/sittings/${id}/questions/${q}/hint`),
  submit: (id: string) => post<{ id: string; status: string }>(`${L}/sittings/${id}/submit`),
  results: (id: string) => get<Results>(`${L}/sittings/${id}/results`),
};

// ---- learner profile -----------------------------------------------------------------------
export type FocusView = { standard_id: string; reason: string; set_by: string; practice_kind: string | null };
export type OwnProfile = {
  pupil_id: string; audience: "pupil" | "parent";
  standards: { standard_id: string; band: number | null; based_on_answers: number; early_estimate: boolean; secure: boolean; review_due: boolean }[];
  focus: FocusView[];
  growth: {
    band_start: number | null; band_now: number | null; checks: number; growth: number | null;
    compared_with: number; similar_start_middle_growth: number | null; middle_of_group: number | null;
    percentile: number | null; method_version: string;
  };
  note: string; placeholder_note: string | null; locally_configured: string[]; labels: Labels;
};
export type ClassProfile = {
  class_id: string; week_start: string; min_group: number;
  pupils: {
    pupil_id: string; name: string; growth: number | null; band_start: number | null; band_now: number | null;
    compared_with: number; similar_start_middle_growth: number | null; percentile_now: number | null;
    focus: { standard_id: string; reason: string }[]; focus_status: string | null; needs_conversation: boolean;
  }[];
  heatmap: Record<string, Record<string, number>>;
  suggestions: { id: string; kind: string; standard_id: string; pupils: string[]; outline: string; status: string }[];
  note: string; placeholder_note: string | null; locally_configured: string[]; labels: Labels;
};

const P = "/profile";
export const profileApi = {
  klass: (cls: string, subject: string) => get<ClassProfile>(`${P}/classes/${cls}?subject=${subject}`),
  refresh: (cls: string, subject: string) => post<{ ok: boolean }>(`${P}/classes/${cls}/refresh?subject=${subject}`),
  decideFocus: (cls: string, pupil: string, week: string, approve: boolean, subject: string) =>
    put(`${P}/classes/${cls}/pupils/${pupil}/focus-decision`, { week, approve, subject }),
  decideSuggestion: (id: string, status: "approved" | "dismissed") => put(`${P}/suggestions/${id}`, { status }),
  mine: (cls: string, subject: string) => get<OwnProfile>(`${P}/classes/${cls}/mine?subject=${subject}`),
  child: (pupil: string, cls: string, subject: string) => get<OwnProfile>(`${P}/children/${pupil}/classes/${cls}?subject=${subject}`),
};

// ---- reports -------------------------------------------------------------------------------
export type Period = { seq: number; name_en: string; name_ar: string; starts_on: string; ends_on: string };
export type Snapshot = {
  id: string; subject: string; school_year: number; period: Period; version: number;
  evidence: "reported" | "placeholder_preview"; method_version: string; locally_configured: string[]; taken_at: string;
};
export type Header = {
  snapshot_id: string; version: number; subject: string; school_year: number; period: Period; evidence: string;
  method_version: string; stamp_en: string | null; stamp_ar: string | null; placeholder_note: string | null;
};
export type Plan = {
  plan_id: string; pupil_id: string; name?: string; subject: string; level: number; standards: string[]; actions: string;
  review_on: string; parent_agreed_on: string | null; awaiting_parent_agreement?: boolean; status?: string;
  can_change?: boolean; is_welfare?: boolean;
};
export type PlanEvent = { kind: string; detail: Record<string, unknown>; by_name: string; at: string };
export type ExclusionReason = "absent_or_ill" | "accommodation_not_given" | "technical_problem" | "new_arrival" | "other";
export type PeriodSitting = {
  sitting_id: string; pupil_id: string; name: string; class: string; kind: string; status: string; started_at: string;
  exclusion: { id: string; reason: ExclusionReason } | null;
};
// Report bodies are rich and versioned by the server; pages read the fields they show.
export type Json = Record<string, unknown>;

const R = "/reports";
export const reportsApi = {
  snapshots: (org: string, subject: string, preview = false) => get<Snapshot[]>(`${R}/orgs/${org}/snapshots?subject=${subject}&include_preview=${preview}`),
  closePeriod: (org: string, body: { school_year: number; period_seq: number; preview: boolean }) =>
    post<Snapshot[]>(`${R}/orgs/${org}/period-snapshots`, body, newKey("snap")),
  summary: (org: string, year: number, subject: string) => get<Json>(`${R}/orgs/${org}/summary?school_year=${year}&subject=${subject}`),
  readiness: (org: string, year: number) => get<Json>(`${R}/orgs/${org}/readiness?school_year=${year}`),
  teachers: (org: string, snap: string) => get<Json>(`${R}/orgs/${org}/snapshots/${snap}/teachers`),
  selfReview: (org: string, year: number, subject: string) => get<Json>(`${R}/orgs/${org}/self-review?school_year=${year}&subject=${subject}`),
  saveSelfReview: (org: string, criterion: string, body: { school_year: number; judgement: string; actions: string; revision: number }) =>
    put<{ revision: number }>(`${R}/orgs/${org}/self-review/${criterion}`, body),
  welfare: (org: string) => get<Json>(`${R}/orgs/${org}/welfare`),
  classReport: (cls: string, snap: string) => get<Json>(`${R}/classes/${cls}/snapshots/${snap}`),
  packUrl: (cls: string, snap: string, format: "csv" | "html") => `/api/v1${R}/classes/${cls}/snapshots/${snap}/pack?format=${format}`,
  plans: (cls: string) => get<Plan[]>(`${R}/classes/${cls}/plans`),
  openPlan: (cls: string, body: { pupil_id: string; subject: string; level: number; actions: string; review_on: string; standard_ids: string[] }) =>
    post<Plan>(`${R}/classes/${cls}/plans`, body, newKey("plan")),
  closePlan: (plan: string, reason: "met" | "moved_school" | "escalated" | "other") => put<Plan>(`${R}/plans/${plan}/closed`, { reason }),
  reviewPlan: (plan: string, body: { actions: string; review_on: string }) => put<Plan>(`${R}/plans/${plan}/review`, body),
  planLevel: (plan: string, level: number) => put<Plan>(`${R}/plans/${plan}/level`, { level }),
  planAgreed: (plan: string, agreed_on: string) => put<Plan>(`${R}/plans/${plan}/parent-agreement`, { agreed_on }),
  planHistory: (plan: string) => get<PlanEvent[]>(`${R}/plans/${plan}/history`),
  periodSittings: (org: string, seq: number, year: number, subject: string) =>
    get<{ sittings: PeriodSitting[] }>(`${R}/orgs/${org}/periods/${seq}/sittings?school_year=${year}&subject=${subject}`),
  exclude: (sitting: string, reason: ExclusionReason) => put<unknown>(`${R}/sittings/${sitting}/exclusion`, { reason }),
  putBack: (exclusion: string) => api<unknown>("DELETE", `${R}/exclusions/${exclusion}`),
  childReports: (pupil: string) => get<Header[]>(`${R}/children/${pupil}`),
  childReport: (pupil: string, snap: string) => get<Json>(`${R}/children/${pupil}/snapshots/${snap}`),
  childReportUrl: (pupil: string, snap: string) => `/api/v1${R}/children/${pupil}/snapshots/${snap}?format=html`,
};

export const del = (path: string) => api("DELETE", path);

/** One Idempotency-Key per assignment in this tab, so a double tap or a retry starts one sitting. */
export function newSittingKey(assignment: string): string {
  const k = `rasikh.start.${assignment}`;
  const have = typeof window === "undefined" ? null : window.sessionStorage.getItem(k);
  if (have) return have;
  const made = newKey("sit");
  window.sessionStorage.setItem(k, made);
  return made;
}

/** The label of a standard in the reader's language: code, then text. */
export function standardText(labels: Labels, id: string, locale: string): { code: string; text: string } {
  const l = labels[id];
  if (!l) return { code: "", text: "" };
  return { code: l.code, text: (locale === "ar" ? l.text_ar || l.text_en : l.text_en || l.text_ar) ?? "" };
}

/** The school year (as the starting calendar year) a date falls in: 1 July starts a new one. */
export function schoolYearStart(d = new Date()): number {
  return d.getMonth() >= 6 ? d.getFullYear() : d.getFullYear() - 1;
}

/** A server value ("check_in") as a message key part ("checkIn"). */
export function camel(s: string): string {
  return s.replace(/_([a-z])/g, (_, c: string) => c.toUpperCase());
}
