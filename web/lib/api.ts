// Thin client for the Examutor API. Every state-changing call carries the CSRF token and, where
// the server requires one, an Idempotency-Key so a retry cannot repeat the action.

const CSRF_KEY = "examutor.csrf";

export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: unknown,
  ) {
    super(typeof detail === "string" ? detail : `Request failed (${status})`);
  }
  /** The `error` code when the server sent {error: "..."} */
  get code(): string | undefined {
    const d = this.detail as { error?: string } | undefined;
    return typeof d === "object" && d ? d.error : undefined;
  }
}

export const csrf = {
  get: () => (typeof window === "undefined" ? null : window.localStorage.getItem(CSRF_KEY)),
  set: (v: string) => window.localStorage.setItem(CSRF_KEY, v),
  clear: () => window.localStorage.removeItem(CSRF_KEY),
};

export function newKey(prefix = "k"): string {
  return `${prefix}-${crypto.randomUUID()}`;
}

type Opts = { body?: unknown; key?: string };

export async function api<T>(method: string, path: string, opts: Opts = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  const token = csrf.get();
  if (token && method !== "GET") headers["X-CSRF-Token"] = token;
  if (opts.key) headers["Idempotency-Key"] = opts.key;
  const res = await fetch(`/api/v1${path}`, {
    method,
    headers,
    credentials: "same-origin",
    body: opts.body === undefined ? undefined : JSON.stringify(opts.body),
  });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => undefined);
  if (!res.ok) {
    const detail = data?.detail;
    throw new ApiError(
      res.status,
      Array.isArray(detail) ? "Check the form and try again." : (detail ?? "Something went wrong."),
    );
  }
  return data as T;
}

export const get = <T,>(path: string) => api<T>("GET", path);
export const post = <T,>(path: string, body?: unknown, key?: string) =>
  api<T>("POST", path, { body, key });
export const put = <T,>(path: string, body?: unknown) => api<T>("PUT", path, { body });

// ---- shapes returned by the API ------------------------------------------------------------

export type Consents = {
  guardian_consent: boolean;
  ai_tutor: boolean;
  research: boolean;
  marketing: boolean;
};
export type Student = {
  id: string;
  nickname: string;
  age_band: string;
  timing_profile: string;
  consents: Consents;
};
export type Me = { id: string; email: string; role: string; students: Student[] };

export type Question = {
  question_id: string;
  answer_type: "multiple_choice" | "student_produced_response";
  stem: string;
  stimulus?: string;
  figure?: { asset: string; svg?: string; alt_text: string };
  options?: string[];
  section: string;
  unreviewed?: boolean;
  calculator_allowed?: boolean;
};
export type Feedback = {
  correct_answer: string;
  explanation?: string;
  distractor_rationales?: Record<string, string> | null;
  solution_steps?: string[];
};
export type PracticeItem = {
  position: number;
  question: Question;
  answered: boolean;
  your_answer?: string;
  correct?: boolean;
  feedback?: Feedback;
};
export type PracticeSet = { id: string; status: string; items: PracticeItem[] };

export type ExamQuestion = {
  position: number;
  question: Question;
  answer: string | null;
  flagged: boolean;
  eliminated: string[];
  revision: number;
};
export type ExamModule = {
  section: "reading_writing" | "math";
  module_no: number;
  started_at: string;
  deadline_at: string;
  questions: ExamQuestion[];
};
export type ExamState = {
  id: string;
  mode: "mock" | "practice";
  status: string;
  server_now: string;
  label: string;
  break_deadline_at?: string;
  can_end_break_early?: boolean;
  module?: ExamModule;
};
export type Report = {
  id: string;
  mode: string;
  label: string;
  estimate: null | { score: number; low: number; high: number };
  counts: {
    sections: Record<
      string,
      {
        correct: number;
        scored: number;
        modules: Record<string, { correct: number; scored: number; route: string | null }>;
      }
    >;
    domains: Record<string, { correct: number; scored: number }>;
    skills: Record<string, { correct: number; scored: number }>;
  };
  review: {
    section: string;
    module_no: number;
    position: number;
    counted: boolean;
    your_answer: string | null;
    correct: boolean;
    question: Question;
    feedback: Feedback;
  }[];
};

export type SkillLevel = "not_started" | "building" | "solid" | "mastered";
export type SkillRow = {
  skill_id: string;
  name: string;
  section: string;
  domain: string;
  level: SkillLevel;
  answered: number;
  recent_accuracy: number | null;
};
export type SkillMap = { skills: SkillRow[]; focus: string | null };

export type LessonBlock = {
  type: "text" | "worked_example" | "key_points" | "checkpoint";
  title?: string;
  body?: string;
  problem?: string;
  steps?: string[];
  answer?: string;
  items?: string[];
  prompt?: string;
};
export type LessonSummary = {
  lesson_id: string;
  skill_id: string;
  title: string;
  summary: string;
  minutes: number;
  unreviewed: boolean;
  version: number;
  furthest_block: number;
  completed: boolean;
};
export type Lesson = LessonSummary & { blocks: LessonBlock[] };
