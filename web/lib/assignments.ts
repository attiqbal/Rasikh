// Shapes and calls for Rasikh's assignments, gradebook and weekly retrieval (B3). The server
// authorises every call (anything not visible is a 404) and decides every mark; these pages only
// choose what to show. Pupils are never ranked; the knowledge map shows states, not numbers.

import { ApiError, csrf, get, newKey, post, put, api } from "@/lib/api";
import type { Labels } from "@/lib/rasikh";

export type InputKind = "text" | "ink" | "file";
export type PickStandard = {
  id: string; subject: string; code: string; text_ar: string; text_en: string | null; grade: number; provenance: string;
};
export type Assignment = {
  id: string; class_id: string; kind: "classwork" | "homework"; subject: string; title: string; instructions: string;
  standard_ids: string[]; task_tags: string[]; rubric_id: string | null; max_points: number | null;
  response_types: InputKind[]; required_input: InputKind | null; estimated_minutes: number; supervised: boolean;
  opens_at: string; due_at: string; late_until: string | null; status: "draft" | "published" | "closed";
};
export type Submission = {
  id: string; assignment_id: string; pupil_id: string; status: "draft" | "submitted" | "returned"; round: number;
  text: string | null; file_ids: string[]; ink_ids: string[]; late: boolean; submitted_at: string | null;
};
export type NextStep = { step: number; text: string; standard_id?: string | null; response: string | null };
export type Feedback = {
  id: string; submission_id: string; round: number; comment: string | null; has_voice: boolean; has_ink: boolean;
  next_steps: NextStep[]; levels: Record<string, number> | null; points: number | null; max_points: number | null;
  points_hidden: boolean; method_version: string; released_at: string | null;
};
export type Words = { ar?: string; en?: string };
export type Criterion = Words & { code: string; standard_id: string | null; levels: (Words & { points: number })[] };
export type Rubric = { id: string; family_id: string; version: number; title: string; criteria: Criterion[]; max_points: number; status: "draft" | "published" };
export type RubricIn = { title: string; criteria: { code: string; ar: string | null; en: string | null; standard_id: string | null; levels: { points: number; ar: string | null; en: string | null }[] }[] };
export type Reading = { text: string; method: string; at: string };
export type ChildFeedback = Feedback & { assignment_id: string; title: string; subject: string };
export type MyAssignment = Assignment & { criteria: Criterion[] | null;  accepting: boolean; late_now: boolean; submission: Submission | null };
export type Submissions = {
  assignment: Assignment & { criteria: Criterion[] | null };
  pupils: { pupil_id: string; submission: (Submission & { transcripts: Record<string, Reading> }) | null; feedback: Feedback | null }[];
};
export type Published = Assignment & { over_homework_limit: Record<string, number> };
export type NewAssignment = {
  kind: "classwork" | "homework"; title: string; instructions: string; standard_ids: string[];
  opens_at: string; due_at: string; estimated_minutes: number; max_points?: number; rubric_id?: string;
  response_types: InputKind[]; required_input?: InputKind | null; task_tags?: "pisa_style"[];
};

export type Entry = {
  id: string; assignment_id: string; pupil_id: string; status: "marked" | "missing" | "excused";
  points: number | null; max_points: number | null;
};
export type Grid = {
  class_id: string; bar_percent: number; method_version: string;
  assignments: { id: string; title: string; kind: string; subject: string; max_points: number | null; due_at: string; standard_ids: string[]; task_tags: string[] }[];
  summary: Record<string, { marked: number; missing: number; mean_percent: number | null }>;
  rows: { pupil_id: string; marks: Record<string, Entry>; standards: Record<string, { percent: number | null; below_bar: boolean }> }[];
};
export type MarkState = { status: Entry["status"]; points: number | null; max_points: number | null };
export type MarkChange = { action: "create" | "change"; before: MarkState | null; after: MarkState; reason: string | null; at: string };
export type OwnMark = { assignment_id: string; title: string; subject: string; status: Entry["status"]; points: number | null; max_points: number | null };
export type Competencies = { bar_percent: number; competencies: { code: string; name_en: string; name_ar: string; pupils_with_evidence: number; at_or_above_bar: number }[] };
export type Suggested = {
  bar_percent: number; enrichment_bar_percent: number; method_version: string;
  standards: { standard_id: string; catch_up: string[]; enrichment: string[] }[];
};
export type Group = { id: string; kind: "catch_up" | "enrichment"; standard_id: string; pupil_ids: string[]; status: "open" | "done" };
export type KnowledgeMap = {
  method_version: string; secure: number;
  standards: { standard_id: string; subject: string; state: "not_yet" | "growing" | "secure" }[];
};
export type RetrievalSet = {
  id: string; subject: string; week_start: string; standard_ids: string[];
  reasons: Record<string, { weeks_ago: number; source: string; weak_share: number | null }>;
  status: "proposed" | "published" | "skipped"; method_version: string;
};
export type Week = { enabled: boolean; week_start: string; sets: RetrievalSet[] };

const A = "/assignments";
const G = "/gradebook";

export const b3Api = {
  labels: (ids: string[]) =>
    ids.length === 0 ? Promise.resolve({} as Labels)
      : get<Labels>(`${A}/labels?${[...new Set(ids)].slice(0, 100).map((i) => `ids=${encodeURIComponent(i)}`).join("&")}`),
  standards: (cls: string) => get<PickStandard[]>(`${A}/classes/${cls}/standards`),
  forClass: (cls: string) => get<Assignment[]>(`${A}/classes/${cls}`),
  create: (cls: string, body: NewAssignment, key: string) => post<Assignment>(`${A}/classes/${cls}`, body, key),
  remove: (id: string) => api<void>("DELETE", `${A}/${id}`),
  publish: (id: string) => post<Published>(`${A}/${id}/publish`),
  close: (id: string) => post<Assignment>(`${A}/${id}/close`),
  submissions: (id: string) => get<Submissions>(`${A}/${id}/submissions`),
  feedback: (id: string, pupil: string, body: { next_steps: { text: string }[]; comment?: string; points?: number; levels?: Record<string, number>; release: boolean }) =>
    put<Feedback>(`${A}/${id}/pupils/${pupil}/feedback`, body),
  release: (feedback: string) => post<Feedback>(`${A}/feedback/${feedback}/release`),
  sendVoice: (feedback: string, audio: Blob) => upload<Feedback>(`${A}/feedback/${feedback}/voice`, audio, audio.type.split(";")[0]),
  sendInk: (feedback: string, body: string, contentType: string) => upload<Feedback>(`${A}/feedback/${feedback}/ink`, body, contentType),
  /** A short-lived link to one handed-in file, or to the teacher's voice or pen marks. */
  fileUrl: async (id: string, pupil: string, file: string) => (await get<{ url: string }>(`${A}/${id}/pupils/${pupil}/files/${file}`)).url,
  mediaUrl: async (feedback: string, media: "voice" | "ink") => (await get<{ url: string }>(`${A}/feedback/${feedback}/${media}`)).url,
  readFile: (id: string, pupil: string, file: string) => post<Reading>(`${A}/${id}/pupils/${pupil}/files/${file}/read`),
  removeFile: (id: string, file: string) => api<Submission>("DELETE", `${A}/${id}/me/files/${file}`),
  childFeedback: (cls: string, pupil: string) => get<ChildFeedback[]>(`${A}/classes/${cls}/pupils/${pupil}/feedback`),
  rubrics: (org: string) => get<Rubric[]>(`${A}/schools/${org}/rubrics`),
  saveRubric: (org: string, id: string | null, body: RubricIn, key: string) =>
    id ? api<Rubric>("PUT", `${A}/schools/${org}/rubrics/${id}`, { body, key }) : post<Rubric>(`${A}/schools/${org}/rubrics`, body, key),
  publishRubric: (org: string, id: string) => post<Rubric>(`${A}/schools/${org}/rubrics/${id}/publish`),
  releaseAll: (id: string) => post<unknown>(`${A}/${id}/release-all`),
  // pupil
  mine: (cls: string) => get<MyAssignment[]>(`${A}/classes/${cls}/me`),
  saveDraft: (id: string, text: string) => put<Submission>(`${A}/${id}/me`, { text }),
  saveInk: (id: string, body: string, contentType: string, opts: { confirmedText?: string; replaces?: string }) => {
    const q = new URLSearchParams();
    if (opts.confirmedText) q.set("confirmed_text", opts.confirmedText);
    if (opts.replaces) q.set("replaces", opts.replaces);
    return upload<Submission>(`${A}/${id}/me/ink${q.size ? `?${q}` : ""}`, body, contentType);
  },
  attachFile: (id: string, file: File) => upload<Submission>(`${A}/${id}/me/files`, file, file.type || "application/octet-stream"),
  submit: (id: string) => post<Submission>(`${A}/${id}/me/submit`),
  myFeedback: (id: string) => get<Feedback[]>(`${A}/${id}/me/feedback`),
  respond: (feedback: string, step: number, response: string) =>
    post<{ step: number; response: string }>(`${A}/feedback/${feedback}/steps/${step}`, { response }, newKey("step")),
  // gradebook
  grid: (cls: string) => get<Grid>(`${G}/classes/${cls}`),
  setStatus: (cls: string, assignment: string, pupil: string, status: "missing" | "excused", reason: string | null) =>
    put<Entry>(`${G}/classes/${cls}/assignments/${assignment}/pupils/${pupil}/status`, { status, reason }),
  setPoints: (cls: string, assignment: string, pupil: string, points: number, reason: string) =>
    put<Entry>(`${G}/classes/${cls}/assignments/${assignment}/pupils/${pupil}/points`, { points, reason }),
  markHistory: (cls: string, entry: string) => get<MarkChange[]>(`${G}/classes/${cls}/entries/${entry}/history`),
  competencies: (cls: string) => get<Competencies>(`${G}/classes/${cls}/competencies`),
  myMarks: (cls: string) => get<OwnMark[]>(`${G}/classes/${cls}/me`),
  childMarks: (cls: string, pupil: string) => get<OwnMark[]>(`${G}/classes/${cls}/pupils/${pupil}`),
  suggested: (cls: string) => get<Suggested>(`${G}/classes/${cls}/groups/suggested`),
  groups: (cls: string) => get<Group[]>(`${G}/classes/${cls}/groups`),
  createGroup: (cls: string, body: { kind: Group["kind"]; standard_id: string; pupil_ids: string[] }) =>
    post<Group>(`${G}/classes/${cls}/groups`, body, newKey("group")),
  groupDone: (cls: string, id: string) => post<Group>(`${G}/classes/${cls}/groups/${id}/done`),
  childMap: (cls: string, pupil: string) => get<KnowledgeMap>(`${G}/classes/${cls}/pupils/${pupil}/map`),
  myMap: (cls: string) => get<KnowledgeMap>(`${G}/classes/${cls}/me/map`),
  // retrieval
  week: (cls: string) => get<Week>(`/retrieval/classes/${cls}/week`),
  publishSet: (id: string) => post<RetrievalSet>(`/retrieval/sets/${id}/publish`),
  skipSet: (id: string) => post<RetrievalSet>(`/retrieval/sets/${id}/skip`),
};

/** One raw upload (an ink page, photo or voice note): the bytes are the body, the type is
 * Content-Type. The server takes no multipart. */
async function upload<T>(path: string, body: BodyInit, contentType: string): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": contentType };
  const token = csrf.get();
  if (token) headers["X-CSRF-Token"] = token;
  const res = await fetch(`/api/v1${path}`, { method: "POST", headers, credentials: "same-origin", body });
  const data = await res.json().catch(() => undefined);
  if (!res.ok) throw new ApiError(res.status, data?.detail ?? "Something went wrong.");
  return data as T;
}

/** A local date and time (from a datetime-local box) as an ISO instant. */
export function isoFrom(local: string): string {
  return new Date(local).toISOString();
}
