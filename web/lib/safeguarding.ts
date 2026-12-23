// Calls for the safeguarding concern queue (Rasikh 2031, B6). The server decides who sees what:
// anything not visible is a 404. These pages only choose what to show.

import { api, get, newKey, post } from "@/lib/api";

export type Category = "self_harm" | "abuse" | "bullying" | "distress" | "inappropriate_contact" | "attendance" | "other" | "behaviour"
  | "neglect" | "peer_abuse" | "inappropriate_content" | "staff_allegation" | "critical_incident";
export type Urgency = "routine" | "urgent" | "immediate";
export type Outcome = "no_further_action" | "support_in_school" | "monitoring" | "referred_external" | "noted" | "flag_not_a_concern";
export const CATEGORIES: Category[] = ["bullying", "distress", "self_harm", "abuse", "neglect", "peer_abuse", "inappropriate_contact", "inappropriate_content",
  "staff_allegation", "critical_incident", "attendance", "behaviour", "other"];
export const URGENCIES: Urgency[] = ["routine", "urgent", "immediate"];
export const OUTCOMES: Outcome[] = ["no_further_action", "support_in_school", "monitoring", "referred_external", "noted", "flag_not_a_concern"];

export type Mine = { concern_id: string; raised_at: string; received: boolean; told?: boolean; state: "open" | "closed" | null };
export type Counts = { open: number; new: number; overdue: number; immediate: number };
export type Row = {
  concern_id: string; source: string; category: Category; urgency: Urgency; status: string;
  raised_at: string; triage_due_at: string; overdue: boolean;
  pupils: { pupil_id: string; name: string }[]; assigned_to: string | null;
};
export const ESCALATE_TO = ["external_agency", "school_leader", "welfare_lead"] as const;
export type EscalateTo = (typeof ESCALATE_TO)[number];
// Outside bodies the ministry's policy names, most urgent first.
export const AGENCIES = ["scap", "police", "aman", "hmc", "phcc", "ministry", "other"] as const;
export type Agency = (typeof AGENCIES)[number];
export const STAGES = ["started", "ministry_told", "ministry_approved", "finished"] as const;
export type Stage = (typeof STAGES)[number];
export type Escalation = { to: EscalateTo; to_person?: string; agency_key?: Agency; agency?: string; reference?: string; note: string };
export type Opened = { person: string | null; at: string; why: string };
export type Case = Row & {
  excerpt_ref?: { kind: string; id: string } | null;
  summary: string; raised_by: string | null; outcome: Outcome | null; access: string; can_manage: boolean;
  chronology: { kind: string; at: string; by: string | null; note: string | null; data?: { stage?: Stage } }[];
  report_now: boolean; investigation: Stage[]; contacts: { key: string; phone: string }[]; about_person?: string | null;
  escalations: { to: EscalateTo; agency: string | null; agency_key: Agency | null; reference: string | null; person: string | null; at: string }[];
  grants?: { grant_id: string; person: string | null; reason: string; expires_at: string; active: boolean }[];
  staff?: { person_id: string; name: string; roles: string[] }[];
  other_concerns?: { concern_id: string; category: Category; status: string; raised_at: string }[];
};

const G = "/safeguarding";
export const safeguardingApi = {
  // One key per form, so a double tap or a retry records one concern.
  raise: (org: string, body: { pupil_ids: string[]; category: Category; urgency: Urgency; summary: string; about_person?: string }, key: string) =>
    post<Mine>(`${G}/orgs/${org}/concerns`, body, key),
  staff: (org: string) => get<{ person_id: string; name: string }[]>(`${G}/orgs/${org}/staff`),
  investigate: (id: string, stage: Stage, note: string) => post<Case>(`${G}/concerns/${id}/investigation`, { stage, note }, newKey("investigation")),
  mine: (org: string) => get<Mine[]>(`${G}/orgs/${org}/concerns/mine`),
  queue: (org: string) => get<{ concerns: Row[]; counts: Counts }>(`${G}/orgs/${org}/queue`),
  summary: (org: string) => get<{ counts: Counts }>(`${G}/orgs/${org}/summary`),
  case: (id: string) => get<Case>(`${G}/concerns/${id}`),
  note: (id: string, note: string) => post<Case>(`${G}/concerns/${id}/notes`, { note }, newKey("note")),
  triage: (id: string, category: Category, urgency: Urgency, assign_to?: string) =>
    post<Case>(`${G}/concerns/${id}/triage`, { category, urgency, assign_to: assign_to || null }, newKey("triage")),
  escalate: (id: string, body: Escalation) => post<Case>(`${G}/concerns/${id}/escalations`, body, newKey("escalate")),
  reopen: (id: string, reason: string) => post<Case>(`${G}/concerns/${id}/reopen`, { reason }, newKey("reopen")),
  grant: (id: string, person_id: string, reason: string) => post<unknown>(`${G}/concerns/${id}/access`, { person_id, reason }, newKey("grant")),
  accessLog: (id: string) => get<Opened[]>(`${G}/concerns/${id}/access-log`),
  close: (id: string, outcome: Outcome, note: string) => post<Case>(`${G}/concerns/${id}/close`, { outcome, note }, newKey("close")),
  revoke: (grant: string) => api("DELETE", `${G}/access/${grant}`),
};

/** Server codes are snake_case; message keys are camelCase ("in_progress" -> "inProgress"). */
export const key = (code: string) => code.replace(/_([a-z])/g, (_, c: string) => c.toUpperCase());
