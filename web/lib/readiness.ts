// Grade 12 readiness and STEM pathways (Rasikh WS6): guidance from supervised checks only, never
// a predicted certificate result. The server authorises every call and decides every status.

import { get, put } from "@/lib/api";
import type { Labels } from "@/lib/rasikh";

export type Track = "scientific" | "humanities" | "technological";
export const TRACKS: Track[] = ["scientific", "humanities", "technological"];
export type Guidance = "not_enough_evidence" | "secure_so_far" | "mostly_secure" | "needs_support";
export type SubjectView = {
  subject: string; grades: number[]; standards_in_scope: number; guidance: Guidance;
  counts: { secure: number; working_towards: number; too_few_answers: number; not_checked: number };
  next_steps: { standard_id: string; code: string; grade: number; why: "working_towards" | "plan_a_check" }[];
};
type Sourced = { source: string; url: string | null; verified: boolean };
export type EntryBar = Sourced & { id: string; body_en: string; body_ar: string; min_school_average: number | null; other_en: string; other_ar: string };
export type PathwayInfo = { id: string; name_en: string; name_ar: string; stem: boolean; tracks: Track[]; subjects: string[]; entry_bars: string[] };
export type Bridge = Sourced & { id: string; name_en: string; name_ar: string; text_en: string; text_ar: string; opens: string[]; from_tracks: Track[] };
export type Catalogue = {
  as_of: string; entry_bars: EntryBar[]; pathways: PathwayInfo[]; bridges: Bridge[];
  certificate: { facts: (Sourced & { id: string; text_en: string; text_ar: string })[] };
  track_choice_note_en: string; track_choice_note_ar: string;
};
export type OwnReadiness = {
  grade: number; track: Track | null; subjects: SubjectView[]; catalogue: Catalogue; labels: Labels;
  interests: { pathway: PathwayInfo; bridges: Bridge[] }[]; placeholder_note: string | null;
};
export type Stem = {
  grade: number; pathways: PathwayInfo[]; bridges: Bridge[]; track_choice_note_en: string; track_choice_note_ar: string;
  secured_so_far: { subject: string; grade: number; secured: number; standards_in_grade: number }[];
};
export type ClassReadiness = {
  grade: number; labels: Labels; catalogue: Catalogue; placeholder_note: string | null;
  pupils: { pupil_id: string; name: string; track: Track | null; subjects: SubjectView[] }[];
  class_focus: { subject: string; standard_id: string; code: string; pupils_working_towards: number }[];
};
export type TrackRow = { pupil_id: string; name: string; track: Track | null };

const R = "/readiness";
export const readinessApi = {
  mine: (cls: string) => get<OwnReadiness>(`${R}/classes/${cls}/mine`),
  stem: (cls: string) => get<Stem>(`${R}/classes/${cls}/mine/stem`),
  interests: (cls: string, pathway_ids: string[]) => put<{ pathway_ids: string[] }>(`${R}/classes/${cls}/mine/interests`, { pathway_ids }),
  child: (pupil: string, cls: string) => get<OwnReadiness>(`${R}/children/${pupil}/classes/${cls}`),
  klass: (cls: string) => get<ClassReadiness>(`${R}/classes/${cls}`),
  tracks: (cls: string) => get<TrackRow[]>(`${R}/classes/${cls}/tracks`),
  setTrack: (cls: string, pupil: string, track: Track, reason: string) => put<{ track: Track }>(`${R}/classes/${cls}/pupils/${pupil}/track`, { track, reason }),
};
