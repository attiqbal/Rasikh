// The ministry's Student Protection and Care Policy (B6): the named officer, who to call, how a
// pupil asks for help, and the yearly report. The server decides who sees what.

import { api, get, newKey, post, put } from "@/lib/api";
import type { Category } from "@/lib/safeguarding";

const S = "/safeguarding";
export type Contact = { key: string; phone: string };
export type OfficerCard = { name: string; kind: "officer" | "deputy"; phone: string | null; covers: string | null };
export type OfficerRow = OfficerCard & {
  officer_id: string; person_id: string; accreditation: string | null; trained_on: string | null;
  ministry_told_on: string | null; started_on: string; ended_on: string | null; left_team: boolean;
};
export type Officers = { officers: OfficerCard[]; contacts: Contact[]; can_manage: boolean; all?: OfficerRow[]; team?: { person_id: string; name: string }[] };
export type Help = { officers: OfficerCard[]; contacts: Contact[]; can_ask: boolean; worries: Category[] };
export type OfficerFields = { name?: string; phone?: string | null; covers?: string | null; accreditation?: string | null; trained_on?: string | null; ministry_told_on?: string | null };

export const YEAR_DATES = ["shared_with_staff_on", "shared_with_families_on", "pupils_taught_on", "staff_trained_on", "backgrounds_checked_on", "policy_reviewed_on"] as const;
export type YearDates = Record<(typeof YEAR_DATES)[number], string | null> & { staff_trained: number | null };
type Counts = Record<string, number>;
export type Report = {
  school_year: string; from: string; to: string; made_at: string;
  officers: (OfficerCard & { started_on: string; ended_on: string | null })[];
  duties: { key: string; state: "done" | "missing" | "none"; on: string | null }[];
  dates: YearDates;
  concerns: {
    total: number; open: number; asked_by_pupils: number; by_category: Counts; by_urgency: Counts; by_outcome: Counts; by_agency: Counts;
    read_late: number; median_hours_to_read: number | null; immediate: number; immediate_reported: number; allegations: number; allegations_investigated: number;
  };
};

export const protectionApi = {
  officers: (org: string) => get<Officers>(`${S}/orgs/${org}/officers`),
  appoint: (org: string, body: OfficerFields & { person_id: string; kind: string }, key: string) => post<Officers>(`${S}/orgs/${org}/officers`, body, key),
  change: (id: string, body: OfficerFields) => put<Officers>(`${S}/officers/${id}`, body, newKey("officer")),
  end: (id: string) => api("DELETE", `${S}/officers/${id}`),
  mine: () => get<Help>(`${S}/me/help`),
  child: (pupil: string) => get<Help>(`${S}/pupils/${pupil}/help`),
  ask: (body: { category: string; danger_now: boolean; words: string }, key: string) => post<{ received: boolean; told: boolean }>(`${S}/me/ask`, body, key),
  report: (org: string, year?: string) => get<Report>(`${S}/orgs/${org}/protection-report${year ? `?school_year=${year}` : ""}`),
  saveYear: (org: string, year: string, dates: YearDates) => put<Report>(`${S}/orgs/${org}/protection-years/${year}`, dates, newKey("protection")),
};
