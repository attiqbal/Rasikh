// Calls for the early reading checks (P5, KG to grade 3). The server keeps the minute and does
// the scoring; this file only carries what the teacher tapped.
import { api, csrf, get, newKey, post, put } from "@/lib/api";
import type { Place } from "@/lib/questions";

const F = "/fluency";
export type Kind = "letter_sounds" | "words" | "nonwords" | "passage";
export type Band = "on_track" | "developing" | "needs_support";
export type Week = { id: string; grade: number; level: string; opens_at: string; closes_at: string; supervised: boolean; locked: boolean };
export type Reading = {
  reading_id: string; pupil_id: string; kind: Kind; status: "started" | "scored" | "stopped"; tier: string; at: string; placeholder: boolean;
  per_minute?: number; accuracy?: number | null; correct?: number; attempted?: number; band?: Band | null; discontinued?: boolean;
  missed?: string[]; comprehension?: { asked: number; right: number } | null; next_step?: [string, string] | null;
};
export type Probe = { key: string; kind: Kind; time_limit_s: number; items: string[]; questions: { after_item: number; text_ar: string; text_en: string }[] };
export type Started = { reading_id: string; status: string; started_at: string; tier: string; probe: Probe; placeholder: boolean };
export type Listener = { pupil_id: string; name: string; latest: Partial<Record<Kind, Reading>>; listen_due: boolean; may_record: boolean };
export type Overview = { grade: number; for_this_grade: boolean; kinds: Kind[]; weeks: Week[]; pupils: Listener[] };
export type Marking = { attempted: number; errors: number[]; questions_right: number[]; stopped: boolean };

export const fluencyApi = {
  overview: (cls: string) => get<Overview>(`${F}/classes/${cls}`),
  history: (cls: string, pupil: string) => get<Reading[]>(`${F}/classes/${cls}/pupils/${pupil}`),
  start: (cls: string, pupil: string, kind: Kind, week: string | null) =>
    post<Started>(`${F}/classes/${cls}/pupils/${pupil}/readings`, { kind, week_id: week }, newKey("read")),
  finish: (reading: string) => post<unknown>(`${F}/readings/${reading}/finish`),
  save: (reading: string, m: Marking) => put<Reading>(`${F}/readings/${reading}/marking`, m),
  weeks: (p: Place) => get<Week[]>(`${F}/${p.level}/${p.scope}/weeks`),
  addWeek: (p: Place, body: { grade: number; opens_at: string; closes_at: string; supervised: boolean; locked: boolean }, key: string) =>
    post<Week>(`${F}/${p.level}/${p.scope}/weeks`, body, key),
  dropWeek: (id: string) => api<void>("DELETE", `${F}/weeks/${id}`),
  consent: (pupil: string) => get<{ asked: boolean; granted: boolean }>(`${F}/children/${pupil}/recording-consent`),
  setConsent: (pupil: string, granted: boolean) => put<{ asked: boolean; granted: boolean }>(`${F}/children/${pupil}/recording-consent`, { granted }),
  play: async (reading: string) => (await get<{ url: string }>(`${F}/readings/${reading}/recording`)).url,
  async record(reading: string, audio: Blob): Promise<boolean> {
    const res = await fetch(`/api/v1${F}/readings/${reading}/recording`, {
      method: "POST", credentials: "same-origin", body: audio,
      headers: { "Content-Type": audio.type.split(";")[0], "X-CSRF-Token": csrf.get() ?? "" },
    });
    return res.ok;
  },
};
