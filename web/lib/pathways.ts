// Shapes and calls for the learner pathways: each pupil's route through their class's
// standards, moving on by mastery, worked out live on every call. The server authorises every
// call; these pages only choose what to show.

import { api, get, newKey, post, put } from "@/lib/api";
import type { Labels } from "@/lib/rasikh";

export type StepStatus = "secure" | "slipping" | "working" | "ready" | "later" | "skipped";
export type Activity = "learn" | "relearn" | "practise" | "show" | "refresh" | "stretch" | "later";
export type LiveLesson = { meeting_id: string; title: string; provider: string; starts_at: string; ends_at: string };
export type Material = {
  kind: "lesson" | "practice"; mode: "in_class" | "anywhere"; plan_id?: string; title?: string; planned_for?: string;
  adaptive?: boolean; live?: LiveLesson[];
};
export type Mastery = {
  state: "secure" | "slipping" | "developing" | "not_started"; reported_results: number;
  reported_recent: number | null; practice_results: number; practice_recent: number | null;
  last_evidence_at: string | null; teacher_confirmed: boolean; method_version: string;
};
export type Step = {
  standard_id: string; status: StepStatus; activity: Activity; activity_ar: string; activity_en: string;
  waiting_on: string[]; pinned: boolean; catch_up_for: string | null; mastery: Mastery; materials?: Material[];
};
export type Pathway = {
  class_id: string; pupil_id: string; subject: string; as_of: string; method_version: string;
  framework: { code: string; provenance: string };
  rules: { secure_percent: number; min_reported_results: number };
  progress: { secure: number; on_route: number }; next_steps: string[]; steps: Step[];
  labels: Labels;
};
export type BoardRow = { pupil_id: string; progress: { secure: number; on_route: number }; next_steps: string[]; catch_up: string[]; steps: Record<string, StepStatus> };
export type Board = {
  class_id: string; subject: string; as_of: string; route: string[]; pupils: BoardRow[];
  framework: { code: string; provenance: string };
  standards: Record<string, Partial<Record<StepStatus, number>>>;
  ready_to_show: { pupil_id: string; standard_id: string }[]; labels: Labels;
};
export type Skill = { standard_id: string; code: string; grade: number; competencies: string[]; evidence: string[]; first_secured_on: string | null; last_shown_on: string | null };
export type Skills = { pupil_id: string; subjects: Record<string, Skill[]>; competencies: Record<string, number>; labels: Labels };
export type Change = { id: string; pupil_id: string; standard_id: string; action: "pin" | "skip" | "confirm" | "clear"; reason: string | null; at: string };

export type ArabicTrack = "native" | "additional";
export type TrackState = { offered: "both" | ArabicTrack; track: ArabicTrack | null; reason: string | null; set_at: string | null };
export type Focus = { standard_id: string; reason: string; set_by: string };

const P = "/pathways";
const L = "/loop/classes";
const q = (subject: string) => `?subject=${encodeURIComponent(subject)}`;
export const pathwaysApi = {
  mine: (cls: string, subject: string) => get<Pathway>(`${P}/classes/${cls}/mine${q(subject)}`),
  mySkills: (cls: string) => get<Skills>(`${P}/classes/${cls}/mine/skills`),
  child: (pupil: string, cls: string, subject: string) => get<Pathway>(`${P}/children/${pupil}/classes/${cls}${q(subject)}`),
  childSkills: (pupil: string, cls: string) => get<Skills>(`${P}/children/${pupil}/classes/${cls}/skills`),
  board: (cls: string, subject: string) => get<Board>(`${P}/classes/${cls}${q(subject)}`),
  pupil: (cls: string, pupil: string, subject: string) => get<Pathway>(`${P}/classes/${cls}/pupils/${pupil}${q(subject)}`),
  pupilSkills: (cls: string, pupil: string) => get<Skills>(`${P}/classes/${cls}/pupils/${pupil}/skills`),
  changes: (cls: string, pupil: string) => get<Change[]>(`${P}/classes/${cls}/pupils/${pupil}/changes`),
  focus: (cls: string, pupil: string, subject: string) => get<Focus[]>(`${L}/${cls}/pupils/${pupil}/focus${q(subject)}`),
  setFocus: (cls: string, pupil: string, subject: string, standard_ids: string[]) => put<Focus[]>(`${L}/${cls}/pupils/${pupil}/focus`, { standard_ids, subject }),
  track: (cls: string, pupil: string) => get<TrackState>(`${L}/${cls}/pupils/${pupil}/track`),
  setTrack: (cls: string, pupil: string, track: ArabicTrack, reason: string) => put<unknown>(`${L}/${cls}/pupils/${pupil}/track`, { subject: "arabic", track, reason }),
  adjust: (cls: string, pupil: string, standard: string, action: Change["action"], reason: string | null) =>
    api<Change>("PUT", `${P}/classes/${cls}/pupils/${pupil}/steps/${standard}`, { body: { action, reason }, key: newKey("pw-adj") }),
  sendPractice: (cls: string, subject: string) =>
    post<{ assignments: { assignment_id: string; standards: string[]; pupils: number }[]; pupils_with_practice: number; pupils_without: number }>(
      `${P}/classes/${cls}/practice${q(subject)}`, undefined, newKey("pw-send")),
};
