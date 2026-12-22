// The study space (Rasikh's notebook): API and small pure helpers. The server decides who sees
// what, whether AI is allowed and which citations are real; the screen only shows it.
import { api, get, newKey, patch, post, put } from "@/lib/api";

const S = "/study";

export type PupilMode = "guide" | "explain";
export type SourceKind = "lesson" | "resource" | "standard" | "note" | "pdf";
export type ToolKind = "study_guide" | "flashcards" | "practice_questions" | "mind_map" | "listen";
export const TOOL_KINDS: ToolKind[] = ["study_guide", "flashcards", "practice_questions", "mind_map", "listen"];

export type NotebookSummary = {
  id: string; class_id: string; title: string; language: "ar" | "en";
  pupil_mode: PupilMode; shared: boolean; updated_at: string; sources: number;
};

export type SourceInfo = {
  id: string; kind: SourceKind; title: string; language: string; passages: number; chars: number;
  enabled: boolean; standard_ids: string[]; ref_id?: string | null; ref_version?: number | null;
};

export type OutputInfo = {
  id: string; kind: ToolKind; language: "ar" | "en"; status: "draft" | "shared" | "withdrawn" | "failed";
  requested_at: string; shared_at: string | null; notice: string;
  reason?: string | null; dropped?: number; edit_share?: number | null; model?: string; focus?: string | null;
  content?: Record<string, unknown>; source_titles?: Record<string, string>;
};

export type Notebook = Omit<NotebookSummary, "sources"> & {
  grade: number; can_edit: boolean; explain_mode_allowed: boolean;
  ai: { available: boolean; reason: string | null; notice: string };
  sources: SourceInfo[]; outputs: OutputInfo[];
};

export type Cite = { source_id: string; passage: string; quote: string; source_title?: string };
export type PassageRef = { source_id: string; source_title: string; passage: string; text: string };

export type Turn = {
  id: string; question: string | null; created_at: string;
  outcome: "served" | "not_covered" | "fell_back" | "refused" | "capped" | "safety" | "rejected";
  reason: string | null; mode: PupilMode; language: "ar" | "en"; ai: boolean; notice: string | null;
  points: { text: string; cites: Cite[] }[]; follow_up: string | null; closest: PassageRef[];
};

export type SourceText = SourceInfo & { passages: { id: string; text: string; page?: string }[] };

export type Insights = {
  questions: number; pupils: number; outcomes: Record<string, number>;
  unanswered: { question: string; created_at: string; outcome: string }[];
  top_passages: (PassageRef & { count: number })[];
  hard_cards: { output_id: string; card_id: string; front: string; pupils: number }[];
};

export type Card = { card_id: string; front: string; back: string; cites: ToolCite[] };
export type DueCards = { output_id: string; method: string; due: (Card & { box: number; new: boolean })[]; later: number; total: number };
/** Citations inside a study tool name the source by id in `source`. */
export type ToolCite = { source: string; passage: string; quote: string };

export const studyApi = {
  list: (cls: string) => get<NotebookSummary[]>(`${S}/classes/${cls}/notebooks`),
  create: (cls: string, title: string, language: "ar" | "en") =>
    post<NotebookSummary>(`${S}/classes/${cls}/notebooks`, { title, language }, newKey("nb")),
  get: (id: string, lang: string) => get<Notebook>(`${S}/notebooks/${id}?lang=${lang}`),
  update: (id: string, body: Partial<{ title: string; pupil_mode: PupilMode; shared: boolean }>) =>
    patch<NotebookSummary>(`${S}/notebooks/${id}`, body),
  archive: (id: string) => post<NotebookSummary>(`${S}/notebooks/${id}/archive`),
  addSource: (id: string, body: { kind: SourceKind; ref_id?: string; title?: string; body?: string; standard_ids?: string[]; pdf_base64?: string }) =>
    post<SourceInfo>(`${S}/notebooks/${id}/sources`, body, newKey("src")),
  setSource: (id: string, src: string, enabled: boolean) => patch<SourceInfo>(`${S}/notebooks/${id}/sources/${src}`, { enabled }),
  removeSource: (id: string, src: string) => api<SourceInfo>("DELETE", `${S}/notebooks/${id}/sources/${src}`),
  source: (id: string, src: string) => get<SourceText>(`${S}/notebooks/${id}/sources/${src}`),
  find: (id: string, q: string) => get<PassageRef[]>(`${S}/notebooks/${id}/find?q=${encodeURIComponent(q)}`),
  ask: (id: string, question: string, language: "ar" | "en") =>
    post<Turn>(`${S}/notebooks/${id}/ask`, { question, language }, newKey("ask")),
  turns: (id: string) => get<Turn[]>(`${S}/notebooks/${id}/turns`),
  questions: (id: string) => get<(Turn & { pupil_id: string })[]>(`${S}/notebooks/${id}/questions`),
  insights: (id: string) => get<Insights>(`${S}/notebooks/${id}/insights`),
  makeTool: (id: string, kind: ToolKind, language: "ar" | "en", focus: string) =>
    post<OutputInfo>(`${S}/notebooks/${id}/outputs`, { kind, language, focus }, newKey("tool")),
  tool: (out: string) => get<OutputInfo>(`${S}/outputs/${out}`),
  editTool: (out: string, content: Record<string, unknown>) => put<OutputInfo>(`${S}/outputs/${out}`, { content }),
  share: (out: string) => post<OutputInfo>(`${S}/outputs/${out}/share`),
  withdraw: (out: string) => post<OutputInfo>(`${S}/outputs/${out}/withdraw`),
  due: (out: string) => get<DueCards>(`${S}/outputs/${out}/due`),
  review: (out: string, card: string, result: "knew" | "again") =>
    post<unknown>(`${S}/outputs/${out}/cards/${card}/review`, { result }, newKey("rev")),
};

export { camelKey, highlight, pickVoices, removeAt, setAt, textFields } from "./study-helpers.ts";

/** Largest PDF the server reads (10 MB); checked here too so a teacher is told before uploading. */
export const MAX_PDF_BYTES = 10 * 1024 * 1024;
/** Bytes as base64, in chunks so a large file does not overflow the call stack. */
export function toBase64(bytes: Uint8Array): string {
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}
