// Questions a school or authority writes, and the checks built from them (backend module
// app/modules/school_questions). One school's questions are never shown to another.

import { api } from "@/lib/api";
import { upload } from "@/lib/family";

const get = <T,>(p: string) => api<T>("GET", p);
const Q = "/questions";

export type Place = { level: "nation" | "region" | "school"; scope: string };
export type Use = "practice" | "check";
export type Level = "easy" | "medium" | "hard";
export type Status = "draft" | "in_review" | "published" | "retired";
export const QUESTION_SUBJECTS = ["arabic", "islamic", "english", "maths", "science", "computing"] as const;
export const LEVELS: Level[] = ["easy", "medium", "hard"];
export const STATUSES: Status[] = ["draft", "in_review", "published", "retired"];
export const LETTERS = ["A", "B", "C", "D", "E", "F"];

export type Tag = { id: string; code: string; grade: number; text_ar: string; text_en: string | null };
export type SchoolQuestion = {
  id: string; version: number; status: Status; live: boolean; subject: string; use: Use; level: Level;
  mine: boolean; from_above: boolean; stem: string; options: string[]; answers: string[]; passage: string | null;
  explanation: string | null; hints: string[]; language: "ar" | "en"; note: string | null; standards: Tag[];
  can_change: boolean; can_review: boolean;
};
export type Listing = { second_check: boolean; leads: boolean; waiting: number; questions: SchoolQuestion[] };
export type Counted = Omit<Tag, "grade"> & { stream: string | null; provenance: string; practice: number; check: number };
export type QuestionIn = {
  stem: string; options: string[]; answers: string[]; language: "ar" | "en"; level: Level; use: Use;
  passage: string | null; explanation: string | null; hints: string[]; standard_ids: string[];
};
export type ImportError = { line: number | string; code: string; message: string; value?: string };
export type Imported = { added: number; already_there: number; errors: ImportError[] };
export type Check = {
  id: string; kind: "diagnostic" | "recheck" | "check_in"; subject: string; grade: number; opens_at: string;
  closes_at: string; supervised: boolean; locked: boolean; questions: number; standards: number;
};
export type CheckIn = {
  kind: Check["kind"]; standard_ids: string[]; per_standard: number; opens_at: string; closes_at: string;
  supervised: boolean; locked: boolean; repeat_of: string | null;
};

const at = (p: Place) => `${Q}/${p.level}/${p.scope}`;
export const placePath = (p: Place) => `/app/questions/${p.level}/${p.scope}`;

export const questionsApi = {
  list: (p: Place, f: { subject: string; grade: string; status: string }) =>
    get<Listing>(`${at(p)}?${new URLSearchParams(Object.entries(f).filter(([, v]) => v !== ""))}`),
  one: (id: string) => get<SchoolQuestion>(`${Q}/items/${id}`),
  standards: (p: Place, subject: string, grade: number) => get<Counted[]>(`${at(p)}/standards?subject=${subject}&grade=${grade}`),
  forClass: (cls: string, subject: string) => get<Counted[]>(`${Q}/classes/${cls}/standards?subject=${subject}`),
  write: (p: Place, body: QuestionIn, key: string) => api<SchoolQuestion>("POST", at(p), { body, key }),
  change: (id: string, body: QuestionIn) => api<SchoolQuestion>("PUT", `${Q}/items/${id}`, { body }),
  submit: (id: string) => api<SchoolQuestion>("POST", `${Q}/items/${id}/submit`),
  retire: (id: string) => api<void>("DELETE", `${Q}/items/${id}`),
  review: (ids: string[], accept: boolean, note: string | null) => api<{ changed: number }>("POST", `${Q}/reviews`, { body: { ids, accept, note } }),
  importFile: (p: Place, file: File, use: Use) => upload<Imported>(`${at(p)}/import?use=${use}&filename=${encodeURIComponent(file.name)}`, file),
  templateUrl: `/api/v1${Q}/template.csv`,
  checks: (p: Place) => get<Check[]>(`${at(p)}/checks`),
  setUp: (p: Place, body: CheckIn, key: string) => api<Check>("POST", `${at(p)}/checks`, { body, key }),
  drop: (p: Place, id: string) => api<void>("DELETE", `${at(p)}/checks/${id}`),
};
