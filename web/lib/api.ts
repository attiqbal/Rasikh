// Thin client for the Rasikh API. Every state-changing call carries the CSRF token and, where
// the server requires one, an Idempotency-Key so a retry cannot repeat the action.

import { readable } from "@/lib/server-errors";

const CSRF_KEY = "examutor.csrf";

const arabicPage = () => typeof document !== "undefined" && document.documentElement.lang === "ar";

/** What the server said, before it is put in the reader's language. */
function rawMessage(status: number, detail: unknown): string {
  if (Array.isArray(detail)) return "Check the form and try again.";
  if (typeof detail === "string") return detail;
  const m = (detail as { message?: unknown } | undefined)?.message;
  return typeof m === "string" ? m : `Request failed (${status})`;
}

/** `message` is ready to show, in the page's language. `raw` is the server's own text or code. */
export class ApiError extends Error {
  readonly raw: string;
  constructor(
    public status: number,
    public detail: unknown,
  ) {
    const raw = rawMessage(status, detail);
    super(readable(raw, status, arabicPage()));
    this.raw = raw;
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

/**
 * The message for a failed one-time email link (confirm email, reset password, consent, invite).
 * A link cut short by an email app fails validation, which would otherwise read as a form error.
 */
export function linkError(err: unknown): string {
  const say = (m: string) => readable(m, 0, arabicPage());
  if (!(err instanceof ApiError)) return say("We could not reach Rasikh. Check your connection and open the link again.");
  if (err.status === 422 && Array.isArray(err.detail)) return say("This link is incomplete. Open it again from the email, or copy the whole address.");
  return err.message;
}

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
    throw new ApiError(res.status, detail ?? "Something went wrong.");
  }
  return data as T;
}

export const get = <T,>(path: string) => api<T>("GET", path);
export const post = <T,>(path: string, body?: unknown, key?: string) =>
  api<T>("POST", path, { body, key });
export const put = <T,>(path: string, body?: unknown, key?: string) => api<T>("PUT", path, { body, key });
export const patch = <T,>(path: string, body?: unknown) => api<T>("PATCH", path, { body });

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
  /** The account holder's own study profile (an adult learner, or a parent who studies too). */
  is_self: boolean;
  /** Courses this student has open, by exam id from content/exams.json ("sat", ...). */
  exams: string[];
  /** The day the student sits each real exam (ISO date), or null when not set. */
  exam_dates?: Record<string, string | null>;
  /** This account is the student's guardian: it manages consents, sign-in, export and delete. */
  managed_by_me?: boolean;
  /** This account signs in to this profile (an adult's own, or a child's own login). */
  signs_in_here?: boolean;
  /** For the guardian only: the child's own sign-in. */
  sign_in?: ChildSignIn;
  /** This account decides about the student's data: the guardian, or the student from 18. */
  controlled_by_me?: boolean;
  /** For a child's own sign-in: they asked to keep the guardian linked after turning 18. */
  keep_guardian_linked?: boolean;
};
/** "after_consent": the invite goes out when the parent confirms consent. */
export type ChildSignIn = { status: "none" | "after_consent" | "invited" | "active"; email: string | null };
/** "learner" lands on their own study area; "parent" on the family dashboard. */
export type AccountType = "parent" | "learner";
export type Me = { id: string; email: string; role: string; account_type: AccountType; locale?: "en" | "ar"; has_password?: boolean; /** The sign-in was issued by a school. */ school_pupil?: boolean; students: Student[] };

export type Question = {
  question_id: string;
  answer_type:
    | "multiple_choice" | "student_produced_response" | "quantitative_comparison" | "numeric_entry"
    | "multi_select" | "text_completion" | "data_sufficiency" | "two_part_analysis"
    | "table_analysis" | "graphics_interpretation";
  /** Display fields of GRE/GMAT formats (never the key). */
  table?: string[][];
  statements?: string[];
  statement_options?: string[];
  columns?: string[];
  blanks?: { label?: string; options: string[] }[];
  select_count?: number;
  stem: string;
  stimulus?: string;
  figure?: { asset: string; svg?: string; alt_text: string };
  options?: string[];
  section: string;
  unreviewed?: boolean;
  calculator_allowed?: boolean;
  /** The language the item is written in (WS1); absent means English. See lib/item-lang.ts. */
  lang?: "en" | "ar";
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
  confidence?: "sure" | "think" | "guess" | null;
  hint_level_used?: number;
  feedback?: Feedback;
};
export type PracticeSet = { id: string; status: string; items: PracticeItem[]; selection?: Record<string, unknown> };

export type ExamQuestion = {
  position: number;
  /** Order served (GMAT); for staged exams it equals the position. */
  number?: number;
  question: Question;
  answer: string | null;
  flagged: boolean;
  eliminated: string[];
  revision: number;
};
export type ExamModule = {
  section: string;
  module_no: number;
  started_at: string;
  deadline_at: string;
  questions: ExamQuestion[];
  /** GMAT: one question at a time, then review and edit. The server decides what comes next. */
  adaptive?: { phase: "answering" | "review"; total: number; served: number; current: number | null; edits_left: number; policy: string };
  /** Whether this exam gives an on-screen calculator in this section (decided by the server). */
  calculator?: boolean;
};
/** What this course's mock says about itself (backend mock_rules.py): one table per exam. */
export type ExamRules = {
  exam: string;
  /** What one timed stretch is called: Module (SAT), Part (GRE), Section (GMAT), Session (CFA). */
  unit: string;
  calculator_sections: string[];
  finish_note: string | null;
  faq: { topic: string; q: string; a: string }[];
  /** During a break: the section that comes next. */
  after_break?: string | null;
};
export type ExamState = {
  id: string;
  mode: "mock" | "practice";
  status: string;
  server_now: string;
  label: string;
  break_deadline_at?: string;
  can_end_break_early?: boolean;
  /** GMAT: the break may be skipped; it is offered after section 1 and, if skipped, section 2. */
  break_optional?: boolean;
  exam?: string;
  section_order?: string[];
  sections_done?: string[];
  answered?: number;
  /** What the server says this student may use. The built-in calculator is always free. */
  features?: { desmos?: boolean };
  rules?: ExamRules;
  module?: ExamModule;
};
/** The home screen's view of a live exam: the clock, not the questions. */
export type CurrentExam = {
  id: string;
  mode: "mock" | "practice";
  status: string;
  server_now: string;
  break_deadline_at?: string;
  module?: { section: string; module_no: number; deadline_at: string };
};
export type Report = {
  id: string;
  mode: string;
  /** What one timed stretch is called in this exam: Module, Part, Section or Session. */
  unit?: string;
  label: string;
  estimate: null | { score: number; low: number; high: number };
  counts: {
    sections: Record<
      string,
      {
        correct: number;
        scored: number;
        modules: Record<string, { correct: number; scored: number; route: string | null; unreached?: number; answered?: number; band?: number }>;
        answered?: number;
      }
    >;
    /** Sections nobody answered a question in: the mock is left out of the trend and the skill map. */
    incomplete?: string[];
    domains: Record<string, { correct: number; scored: number }>;
    skills: Record<string, { correct: number; scored: number }>;
  };
  review: {
    section: string;
    module_no: number;
    position: number;
    /** GMAT: the order the question was served in. */
    number?: number;
    counted: boolean;
    your_answer: string | null;
    correct: boolean;
    /** Time on the question up to the last change to it; null when none was recorded. */
    seconds: number | null;
    pace: "rushed" | "steady" | "slow" | null;
    question: Question;
    feedback: Feedback;
  }[];
  /** Questions in this mock the student had already met in an earlier mock or in practice. */
  repeated_questions?: number;
  /** Where the time went, by section (backend mock_pace.py). A study aid; never changes marks. */
  pacing: {
    pace_version: string;
    timed: number;
    sections: Record<
      string,
      {
        target_seconds: number | null;
        questions: number;
        timed: number;
        median_seconds: number | null;
        rushed_misses: number;
        slow_misses: number;
        slow_correct: number;
      }
    >;
  };
};
/** One finished mock in the trend (GET /students/{id}/exams/history, oldest first). */
export type MockTrendRow = {
  id: string;
  exam: string;
  mode: "mock" | "practice";
  finished_at: string;
  estimate: null | { score: number; low: number; high: number };
  sections: Record<string, { correct: number; scored: number }>;
  correct: number;
  scored: number;
  percent: number | null;
  /** The route reached (SAT, GRE: "harder/easier") or the average band reached (GMAT). */
  route?: string | null;
  band?: number | null;
  /** A section was left untouched: shown, but never compared with other mocks. */
  incomplete?: boolean;
};
export type MockTrend = { trend_version: string; mocks: MockTrendRow[] };

export type SkillLevel = "not_started" | "building" | "solid" | "mastered";
export type SkillRow = {
  skill_id: string;
  name: string;
  section: string;
  domain: string;
  level: SkillLevel;
  answered: number;
  recent_accuracy: number | null;
  lesson_id: string | null;
  questions: number;
  videos: number;
};
export type SkillMap = { skills: SkillRow[]; focus: string | null };
/** Seconds per question by skill (pace-v1) and the test's pace per section. A study aid. */
export type Pace = {
  pace_version: string;
  targets: Record<string, number>;
  skills: Record<string, { timed: number; median_seconds: number | null; correct: number }>;
};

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
  questions: number;
};
export type LessonListItem = LessonSummary & {
  section: "reading_writing" | "math" | null;
  domain: string | null;
  videos: number;
  videos_ready: number;
  videos_watched?: number;
};
// A lecture video. "coming" until the video files are hosted; then src and captions are set.
export type Video = {
  label: string;
  skill_id: string | null;
  kind: "intro" | "concept" | "words" | "worked" | "hard" | "traps" | "basics" | "short" | "howto" | "promo";
  group: "start" | "skill" | "test_day" | "basics" | "trap" | "app" | "promo";
  draft: boolean;
  title: string;
  seconds: number;
  status: "ready" | "coming";
  src: string | null;
  captions: string | null;
  exercise: { exercise_id: string; purpose: string; questions: number } | null;
  /** This student's progress: set once the video has been played to the end. */
  watched?: boolean;
  seconds_watched?: number;
};
export type VideoLibrary = Record<"test_day" | "basics" | "trap" | "app" | "promo", Video[]>;
export type LessonList = { lessons: LessonListItem[]; orientation: Video[]; library: VideoLibrary };
export type Lesson = LessonSummary & {
  blocks: LessonBlock[];
  ask: { available: boolean; reason: string | null; ai?: boolean };
  videos: Video[];
};

// ---- traps and pitfalls ----------------------------------------------------------------------

export type TrapSummary = {
  code: string;
  kind: "trap" | "routine";
  section: "reading_writing" | "math";
  family: string;
  family_name: string;
  name: string;
  one_liner: string;
  quick_check: string;
  unreviewed: boolean;
  version: number;
};
export type TrapExample = {
  text: string;
  question: string;
  trap_choice: string;
  better_choice: string;
  why: string;
};
export type TrapPage = TrapSummary & {
  video: Video | null;
  definition: string;
  how_it_fools_you: string;
  checklist: string[];
  examples: TrapExample[];
  skills: string[];
};
export type TrapCard = {
  code: string;
  name: string;
  one_liner: string;
  quick_check: string;
  checklist: string[];
  unreviewed: boolean;
};
export type MyTrapRow = {
  code: string;
  name: string | null;
  has_page: boolean;
  offered: number;
  caught: number;
  spot_asked: number;
  spot_named: number;
};
export type MyTraps = {
  method_version: string;
  min_caught: number;
  top: string[];
  traps: MyTrapRow[];
  misses_with_traps: number;
};
export type SpotRound = {
  id: string;
  method_version: string;
  question: Question;
  answered: boolean;
  named: boolean;
  your_answer?: string;
  correct?: boolean;
  correct_answer?: string;
  menus?: Record<string, { code: string; name: string }[]>;
  spotted?: number;
  out_of?: number;
  results?: Record<string, { guess: string | null; code: string; right: boolean; trap?: TrapCard }>;
  feedback?: Feedback;
};

export type PlanSummary = {
  plan_id: string;
  version: number;
  title: string;
  days: number;
  weeks: number;
  summary: string;
  best_for: string;
  target_minutes_per_day: number;
  study_days: number;
  mocks: number;
  videos: number;
  practice_questions: number;
  unreviewed: boolean;
};
export type PlanTask = {
  key: string;
  type: "video" | "reading" | "practice" | "spot_trap" | "flashcards" | "mock" | "mock_review" | "focus" | "unit_check" | "essay";
  title: string;
  minutes: number;
  done: boolean;
  ref?: string;
  skill_id?: string | null;
  unit_id?: string;
  section?: string;
  skills?: { skill_id: string; name: string; level: string }[];
};
export type PlanDay = {
  day: number;
  date: string;
  kind: string;
  minutes: number;
  tasks: PlanTask[];
  complete: boolean;
};
export type PlanState =
  | { enrolled: false }
  | {
      enrolled: true;
      plan_id: string;
      title: string;
      day: number;
      days: number;
      start_date: string;
      end_date: string;
      /** The student's own test date, if they gave one. */
      test_date?: string | null;
      status: "not_started" | "in_progress" | "finished";
      progress: { done: number; total: number; percent: number; overdue: number };
      today: PlanDay | null;
      catch_up: PlanDay | null;
      error?: string;
    };
