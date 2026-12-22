// The AI lab's prompt studio (B11): calls and shapes. The server decides who may run a prompt
// (B9's permission, Grade 8 and up for pupils), checks the prompt with code and the reply like
// any AI text; this screen only shows what it is given. Nothing here is a mark.

import { get, newKey, post } from "@/lib/api";

export type Challenge = { id: string; title: string; goal: string; material: string | null };
export type CheckKey = "audience" | "format" | "limit" | "example" | "check";
export type Studio = {
  challenges: Challenge[]; available: boolean; reason: string | null; checks: CheckKey[]; runs_per_day: number;
};
export type Run = {
  id: string; challenge: string; language: "ar" | "en"; prompt: string | null; checks: Partial<Record<CheckKey, boolean>>;
  reply: string | null; outcome: "served" | "refused_by_model" | "rejected" | "failed" | "refused" | "capped" | "safety" | "fell_back";
  reason: string | null; pupil_id: string | null; prompt_version: string; created_at: string;
};

const P = (cls: string) => `/ai-lab/classes/${cls}/prompt-studio`;
export const promptStudioApi = {
  studio: (cls: string, lang: "ar" | "en") => get<Studio>(`${P(cls)}?lang=${lang}`),
  run: (cls: string, body: { challenge: string; prompt: string; language: "ar" | "en" }) =>
    post<Run>(`${P(cls)}/runs`, body, newKey("prompt")),
  mine: (cls: string) => get<Run[]>(`${P(cls)}/runs`),
  pupilRuns: (cls: string) => get<Run[]>(`${P(cls)}/pupil-runs`),
};
