// Calls for Rasikh closure mode (B8, Rasikh 2031): closures, the remote timetable, "here today"
// check-ins, the reach list and offline lesson packs. The server authorises every call (anything
// not visible is a 404); these pages only choose what to show. Kept thin until the B12 design
// system lands.

import { get, newKey, post, put } from "@/lib/api";

const C = "/continuity";

export type Reason = "weather" | "health" | "security" | "building" | "other";
export type Need = "device" | "internet" | "printed_pack";

export type Closure = {
  id: string; starts_on: string; ends_on: string; reason: Reason; class_ids: string[];
  status: "active" | "ended"; families_notified: number;
};
export type RemoteSession = {
  id: string; class_id: string; day: string; subject: string; title: string;
  starts_at: string; ends_at: string; mode: "live" | "self_paced"; status: string;
  meeting_id: string | null; explanation_url: string | null; recap: string | null;
  needs_link?: boolean;
};
export type ReachRow = {
  pupil_id: string; name: string; status: "reached" | "no_answer" | "not_yet";
  needs: Need[]; follow_up: boolean; days_unreached_before_today: number;
};
export type Reach = { closure: string | null; day: string; late?: boolean; pupils: ReachRow[] };
export type Pack = { id: string; from_day: string; to_day: string; language: "ar" | "en" | "both"; lessons: number; size_bytes: number };

const q = (pupil?: string) => (pupil ? `pupil_id=${pupil}` : "");

export const continuityApi = {
  closures: (org: string) => get<Closure[]>(`${C}/schools/${org}/closures`),
  declare: (org: string, body: { starts_on: string; ends_on: string; reason: Reason; class_ids: string[] }) =>
    post<Closure>(`${C}/schools/${org}/closures`, body, newKey("closure")),
  end: (id: string) => post<Closure>(`${C}/closures/${id}/end`),
  timetable: (cls: string, start: string, end: string, pupil?: string) =>
    get<RemoteSession[]>(`${C}/classes/${cls}/timetable?start=${start}&end=${end}&${q(pupil)}`),
  checkIn: (need: Need | null, pupil?: string) => post<unknown>(`${C}/check-in?${q(pupil)}`, { need }),
  reach: (cls: string) => get<Reach>(`${C}/classes/${cls}/reach`),
  contact: (cls: string, pupil: string, outcome: "reached" | "no_answer") =>
    post<unknown>(`${C}/classes/${cls}/reach/${pupil}`, { outcome, need: null }),
  packs: (cls: string, pupil?: string) => get<Pack[]>(`${C}/classes/${cls}/packs?${q(pupil)}`),
  buildPack: (cls: string, body: { start: string; end: string; language: "ar" | "en" | "both" }) =>
    post<Pack>(`${C}/classes/${cls}/packs`, body, newKey("pack")),
  packLink: (pack: string, pupil?: string) => get<{ url: string }>(`${C}/packs/${pack}/link?${q(pupil)}`),
  setRecap: (session: string, text: string | null) => put<RemoteSession>(`${C}/sessions/${session}/recap`, { text }),
  join: (meeting: string, pupil?: string) => post<{ url: string }>(`/meetings/meetings/${meeting}/join?${q(pupil)}`),
};

/** Today and the next `days` days as ISO dates (YYYY-MM-DD), in the browser's calendar. */
export function span(days: number, from = new Date()): [string, string] {
  const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const end = new Date(from);
  end.setDate(end.getDate() + days);
  return [iso(from), iso(end)];
}

export function hhmm(iso: string, locale: string): string {
  return new Date(iso).toLocaleTimeString(locale === "ar" ? "ar-QA" : "en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "Asia/Qatar" });
}
