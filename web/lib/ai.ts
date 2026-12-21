// Rasikh 2031 B9: the AI layer's API (teacher AI controls per class, usage).
import { get, newKey, post, put } from "@/lib/api";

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

// Pupil side of the tutor inside a set task (hints only, levels 1 to 3) and ask-this-lesson.
export type HintTurn = {
  id: string; level: number; hint: string; source: "ai" | "teacher" | "generic" | "safety";
  ai: boolean; safety: boolean; at: string; notice: string | null;
};
export type MyHints = { tutor_on: boolean; next_level: number | null; max_level: number; hints: HintTurn[] };
export type LessonAnswer = {
  id: string; outcome: string; reason: string | null; answer: string | null;
  citations: { section_id: string; quote: string }[]; closest_section: string | null; notice: string | null;
};
export type TaskAi = { mode: "off" | "hints"; hints: string[]; withheld: string[] };

export type MyAiFeatures = { task_tutor: boolean; ask_lesson: boolean; study_space: boolean };

export const pupilAiApi = {
  features: (cls: string) => get<MyAiFeatures>(`${A}/me/classes/${cls}/features`),
  myHints: (task: string) => get<MyHints>(`${A}/me/tasks/${task}/hints`),
  askHint: (task: string, level: number, note: string, lang: "ar" | "en") =>
    post<HintTurn>(`${A}/me/tasks/${task}/hints?language=${lang}`, { level, note }, newKey("hint")),
  askLesson: (cls: string, lesson: string, question: string, lang: "ar" | "en") =>
    post<LessonAnswer>(`${A}/classes/${cls}/lessons/${lesson}/questions?language=${lang}`, { question }, newKey("ask")),
  taskAi: (task: string) => get<TaskAi>(`${A}/tasks/${task}`),
  setTaskAi: (task: string, body: TaskAi) => put<TaskAi>(`${A}/tasks/${task}`, body),
};

/** "under_min_grade" -> "underMinGrade", for message keys. */
export const camelKey = (s: string) => s.replace(/_([a-z])/g, (_, c: string) => c.toUpperCase());
