// Rasikh 2031 B9: the AI layer's API (teacher AI controls per class, usage).
import { get, newKey, post, put } from "@/lib/api";

const A = "/ai"; // the client adds /api/v1

export const CLASS_AI_FEATURES = ["task_tutor", "ask_lesson", "handwriting_read", "ai_subject_genai", "study_space", "oral_transcribe"] as const;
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

// Teacher copilot (design rule 6): drafts a teacher edits and keeps or throws away, and jobs that
// run several drafts only after the teacher signs off. Nothing reaches pupils or families until
// the teacher uses it themselves.
export const DRAFT_KINDS = ["lesson_plan", "differentiated_task", "parent_message", "lesson_recap"] as const;
export type DraftKind = (typeof DRAFT_KINDS)[number];
export const JOB_TEMPLATES = ["lesson_and_task", "week_pack", "parent_week"] as const;
export type JobTemplate = (typeof JOB_TEMPLATES)[number];

export type Draft = {
  id: string; kind: DraftKind; language: "ar" | "en";
  status: "draft" | "used" | "discarded" | "refused" | "failed";
  reason: string | null; draft_text: string | null; final_text: string | null;
  edit_share: number | null; requested_at: string; notice: string | null;
  // Parent messages (copilot-v4 on): the teacher's own sentence behind the praise, or null.
  draft: { praise_note?: string | null; praise_unsure?: boolean } | null;
};
export type JobStep = { kind: DraftKind; status: string; reason?: string | null; draft_id: string | null };
export type Job = {
  id: string; template: JobTemplate; status: "proposed" | "done" | "cancelled";
  steps: JobStep[]; language: "ar" | "en"; proposed_at: string; signed_off_at: string | null;
};
export type DraftBrief = { language: "ar" | "en"; subject: string; standard_ids: string[]; notes: string };

export type TutorTurnLog = HintTurn & { note: string | null; outcome: string; reason: string | null };
export type TutorLog = {
  pupils_by_top_level: Record<string, number>;
  safety: number;
  sessions: { assignment_id: string; pupil_id: string; top_level: number; last_at: string; turns: TutorTurnLog[] }[];
};
export type PupilQuestion = LessonAnswer & { pupil_id: string; question: string; at: string; lesson_version?: string };

export const copilotApi = {
  drafts: (cls: string) => get<Draft[]>(`${A}/classes/${cls}/drafts`),
  requestDraft: (cls: string, kind: DraftKind, brief: DraftBrief) =>
    post<Draft>(`${A}/classes/${cls}/drafts`, { kind, ...brief }, newKey("draft")),
  use: (draft: string, text: string) => post<Draft>(`${A}/drafts/${draft}/use`, { text }),
  discard: (draft: string) => post<Draft>(`${A}/drafts/${draft}/discard`),
  jobs: (cls: string) => get<Job[]>(`${A}/classes/${cls}/jobs`),
  proposeJob: (cls: string, template: JobTemplate, brief: DraftBrief) =>
    post<Job>(`${A}/classes/${cls}/jobs`, { template, ...brief }, newKey("job")),
  signOff: (job: string) => post<Job>(`${A}/jobs/${job}/sign-off`),
  cancel: (job: string) => post<Job>(`${A}/jobs/${job}/cancel`),
  tutorLog: (cls: string) => get<TutorLog>(`${A}/classes/${cls}/hints`),
  lessonQuestions: (cls: string) => get<PupilQuestion[]>(`${A}/classes/${cls}/lesson-questions`),
};
