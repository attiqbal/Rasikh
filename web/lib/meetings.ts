// Calls for live lessons (Rasikh 2031, B8) on any day, not only during a closure: a school connects
// Zoom, Teams or Meet, or a teacher pastes a link; pupils join through Rasikh, so their names never
// go to the provider. The server authorises every call (anything not visible is a 404).

import { api, get, newKey, post, put } from "@/lib/api";

const M = "/meetings";
export const PROVIDERS = ["manual", "zoom", "teams", "meet"] as const;
export type Provider = (typeof PROVIDERS)[number];
export type Connection = { provider: Provider; connected: boolean; processor_terms: string | null; data_region: string | null; terms_recorded_at: string | null };
export type LiveLesson = {
  id: string; class_id: string; provider: Provider; title: string; starts_at: string; ends_at: string;
  status: "scheduled" | "cancelled"; record_to_cloud?: boolean;
};
export type AttendanceLine = { pupil_id: string | null; unmatched_label: string | null; minutes: number | null; sources: string[]; present: boolean; status: "proposed" | "confirmed" };
export type Join = { url: string; passcode: string | null; dial_in: string | null };

export const meetingsApi = {
  connections: (org: string) => get<Connection[]>(`${M}/schools/${org}/connections`),
  connect: (org: string, provider: Provider, body: { credential_ref: string | null; processor_terms: string; data_region: string }) =>
    put<unknown>(`${M}/schools/${org}/connections/${provider}`, body),
  disconnect: (org: string, provider: Provider) => api<void>("DELETE", `${M}/schools/${org}/connections/${provider}`),
  hostAccount: (org: string, provider: Provider, host_account: string) => put<void>(`${M}/schools/${org}/host-accounts/${provider}`, { host_account }),
  list: (cls: string, start: Date, end: Date, pupil?: string) =>
    get<LiveLesson[]>(`${M}/classes/${cls}/meetings?${new URLSearchParams({ start: start.toISOString(), end: end.toISOString(), ...(pupil ? { pupil_id: pupil } : {}) })}`),
  schedule: (cls: string, body: { provider: Provider; starts_at: string; ends_at: string; title: string; link: string | null }, key: string) =>
    post<LiveLesson>(`${M}/classes/${cls}/meetings`, body, key),
  move: (id: string, body: { starts_at: string; ends_at: string; link: string | null }) => api<LiveLesson>("PATCH", `${M}/meetings/${id}`, { body }),
  cancel: (id: string) => api<LiveLesson>("DELETE", `${M}/meetings/${id}`),
  host: (id: string) => get<Join>(`${M}/meetings/${id}/host-join`),
  join: (id: string, pupil?: string) => post<Join>(`${M}/meetings/${id}/join${pupil ? `?pupil_id=${pupil}` : ""}`),
  recordings: (id: string) => get<{ kind: string; external_id: string; available_until: string | null }[]>(`${M}/meetings/${id}/artifacts`),
  attendance: (id: string) => get<AttendanceLine[]>(`${M}/meetings/${id}/attendance`),
  propose: (id: string) => post<AttendanceLine[]>(`${M}/meetings/${id}/attendance/propose`),
  confirm: (id: string, present: Record<string, boolean>) => post<AttendanceLine[]>(`${M}/meetings/${id}/attendance/confirm`, { present }),
};

export const newLessonKey = () => newKey("live");
