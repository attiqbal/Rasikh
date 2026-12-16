// Rasikh 2031 B9: the AI layer's API (teacher AI controls per class, usage).
import { get, newKey, post } from "@/lib/api";

const A = "/api/v1/ai";

export const CLASS_AI_FEATURES = ["task_tutor", "ask_lesson", "handwriting_read", "ai_subject_genai", "study_space"] as const;
export type ClassAiFeature = (typeof CLASS_AI_FEATURES)[number];

export type FeatureState = {
  available: boolean;
  reason: string | null;
  teacher_allowed: boolean | null;
  set_at: string | null;
};

export type ClassAi = {
  class_id: string;
  grade: number;
  min_grade: number;
  parent_consent_needed: boolean;
  model: string;
  below_min_grade?: boolean;
  features: Record<string, FeatureState>;
};

type Tally = { calls: number; tokens_in: number; tokens_out: number };
export type AiUsage = {
  scope: "school" | "class";
  task_tutor: Tally;
  ask_lesson: Tally;
  copilot: Tally;
  copilot_drafts: { used: number; discarded: number; light_edits: number; median_edit_share: number | null };
};

export const aiApi = {
  klass: (cls: string) => get<ClassAi>(`${A}/classes/${cls}`),
  setControl: (cls: string, feature: ClassAiFeature, allowed: boolean) =>
    post<unknown>(`${A}/classes/${cls}/controls`, { feature, allowed }, newKey("ai-control")),
  usage: (cls: string, days = 30) => get<AiUsage>(`${A}/classes/${cls}/usage?days=${days}`),
};

/** "under_min_grade" -> "underMinGrade", for message keys. */
export const camelKey = (s: string) => s.replace(/_([a-z])/g, (_, c: string) => c.toUpperCase());
