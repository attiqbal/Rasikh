// Shapes and calls for Rasikh thinking skills (WS12): the pupil's plan and review, sure-or-guess
// feedback and spaced recall, and the teacher's class reflections and thinking routines.
// The server authorises every call (anything not visible is a 404). Nothing here is a score.

import { get, newKey, post } from "@/lib/api";

export type Bi = { en: string; ar: string };
export type Choice = { code: string } & Bi;
export type Prompts = {
  mode: "off" | "weekly" | "each_practice"; offer_plan: boolean; review_plan_id: string | null;
  notes_allowed: boolean; note_max: number; goals: Choice[]; strategies: Choice[];
  outcomes: Choice[]; next: Choice[]; method_version: string;
};
export type Calibration = {
  message: string; text: Bi; counts: Record<"sure" | "think" | "guess", { answers: number; right: number }>;
  method_version: string;
};
export type RecallDue = {
  standard_id: string; code: string | null; title_ar: string | null; title_en: string | null;
  step: number; due_on: string; interval_days: number;
};
export type MyThinking = {
  prompts: Prompts; calibration: Calibration | null;
  recall: { method_version: string; due: RecallDue[] } | null;
};
export type Reflection = {
  id: string; phase: "plan" | "review"; plan_id: string | null; goal: string | null;
  strategy: string | null; outcome: string | null; next: string | null; note?: string | null;
  created_at: string; method_version: string;
};
export type Move = { code: string; competencies: string[]; evidence: string; bands: string[]; name: Bi; prompt: Bi };
export type Routine = {
  code: string; moves: string[]; evidence: string; bands: string[]; minutes: number; origin: string;
  name: Bi; steps: { en: string[]; ar: string[] };
};
export type Framework = { version: string; band: string; competencies: string[] | null; moves: Move[]; routines: Routine[] };
export type ClassReflections = {
  class_id: string; days: number; pupils_reflecting: number; pupils_in_class: number;
  goals: Record<string, number>; strategies: Record<string, number>;
  strategy_outcomes: Record<string, Record<string, number>>;
  choices: { goals: Choice[]; strategies: Choice[]; outcomes: Choice[]; next: Choice[] };
  pupils: Record<string, Reflection[]> | null;
};
export type RoutineSession = {
  id: string; class_id: string; routine: string; standard_id: string | null; moves: string[];
  planned_for: string; status: "planned" | "done" | "skipped"; teacher_note: string | null;
  done_at: string | null;
};

const T = "/thinking";
export const thinkingApi = {
  mine: (cls: string) => get<MyThinking>(`${T}/classes/${cls}/me`),
  myReflections: (cls: string) => get<Reflection[]>(`${T}/classes/${cls}/me/reflections`),
  plan: (cls: string, body: { goal: string; strategy: string; note?: string }) =>
    post<Reflection>(`${T}/classes/${cls}/me/plans`, body, newKey("plan")),
  review: (cls: string, plan: string, body: { outcome: string; next?: string; note?: string }) =>
    post<Reflection>(`${T}/classes/${cls}/me/plans/${plan}/review`, body, newKey("review")),
  child: (cls: string, pupil: string) => get<Reflection[]>(`${T}/classes/${cls}/pupils/${pupil}/reflections`),
  klass: (cls: string) => get<ClassReflections>(`${T}/classes/${cls}/reflections`),
  suggested: (cls: string, standard?: string) =>
    get<Framework>(`${T}/classes/${cls}/routines/suggested${standard ? `?standard_id=${standard}` : ""}`),
  routines: (cls: string) => get<RoutineSession[]>(`${T}/classes/${cls}/routines`),
  planRoutine: (cls: string, body: { routine: string; planned_for: string; standard_id?: string }) =>
    post<RoutineSession>(`${T}/classes/${cls}/routines`, body, newKey("routine")),
  closeRoutine: (cls: string, id: string, body: { status: "done" | "skipped"; teacher_note?: string }) =>
    post<RoutineSession>(`${T}/classes/${cls}/routines/${id}/close`, body),
};

/** The text of a framework entry in the reader's language (Arabic falls back to English). */
export function bi(x: Bi | Choice | null | undefined, locale: string): string {
  if (!x) return "";
  return (locale === "ar" ? x.ar : x.en) || x.en;
}

/** A choice's text by code, or the code itself if the framework no longer lists it. */
export function choiceText(list: Choice[], code: string | null, locale: string): string {
  if (!code) return "";
  const c = list.find((x) => x.code === code);
  return c ? bi(c, locale) : code;
}
