// B7: supervised in-class and oral checks, and the school evidence pack. The server authorises
// every call (anything not visible is a 404) and decides every score; these pages only show.

import { api, get, newKey, post, put } from "@/lib/api";
import type { Json } from "@/lib/rasikh";

export type Outcome = "secure" | "developing" | "not_yet" | "absent";
export type Kind = "in_class" | "oral";
export type Mode = "written" | "practical" | "observed" | "spoken";

export type PickStandard = { standard_id: string; code: string; title_ar: string | null; title_en: string | null; placeholder: boolean };

export type ResultIn = {
  pupil_id: string;
  standard_id: string;
  outcome: Outcome;
  next_step?: string | null;
  note?: string | null;
};

export type CheckIn = {
  kind: Kind;
  mode: Mode;
  conditions: "closed" | "open_book";
  title: string;
  standard_ids: string[];
  supervised: boolean;
  results: ResultIn[];
};

export type ClassEvidence = {
  class_id: string;
  checks: { check_id: string; title: string; kind: Kind; held_at: string; voided: boolean; reportable: boolean }[];
  latest: Record<string, Record<string, { outcome: Outcome; kind: Kind; at: string; reportable: boolean }>>;
  follow_up: { pupil_id: string; standard_id: string }[];
};

export type CheckResult = {
  id: string; pupil_id: string; standard_id: string; outcome: Outcome; next_step: string | null; note: string | null;
  explained: string | null; supersedes_id: string | null;
};
export type CheckView = {
  check_id: string; title: string; kind: Kind; standard_ids: string[]; voided: boolean; correct_until: string; results: CheckResult[];
};

export type PackHeader = { pack_id: string; school_year: number; version: number; status: string; built_at: string; sha256: string };

export type Criterion = {
  domain: string; code: string; en: string; ar: string;
  reports_evidence: string[]; b7_and_connected_evidence: string[];
  gap: boolean; school_level: number | null; school_judgement: string; school_actions: string;
};

export type EntryKind = "criterion_level" | "plan_section" | "checklist";
export type ChecklistStatus = "in_place" | "in_progress" | "not_started" | "not_applicable";
export const CHECKLIST_STATUSES: ChecklistStatus[] = ["in_place", "in_progress", "not_started", "not_applicable"];
export type Entry = { kind: EntryKind; code: string; level: number | null; status: ChecklistStatus | null; text: string | null; revision: number };
export type Entries = Json & {
  plan_sections: { code: string; en: string; ar: string; drafted: boolean }[];
  checklist: { code: string; en: string; ar: string; items: { code: string; en: string; ar: string }[] }[];
  entries: Entry[];
};

export type Tracker = Json & {
  criteria: Criterion[];
  criteria_count: number;
  gaps: string[];
  school_rating: Json & {
    overall: { average: number; en: string; ar: string; passes: boolean } | null;
    criteria_without_level: string[];
    label_en: string; label_ar: string;
  };
};

export type Transcript = { text: string; language: "ar" | "en"; engine: string; edited: boolean; method_version: string; confirmed_at: string };
export type OralPupil = { pupil_id: string; draft_available: boolean; draft_reason: string | null; transcript: Transcript | null };
export type OralStatus = { check_id: string; engine: string; max_seconds: number; pupils: OralPupil[] };
export type OralDraft = { pupil_id: string; draft: string; language: "ar" | "en"; seconds: number; engine: string; empty: boolean };
export type TranscriptIn = { text: string; language: "ar" | "en"; engine: string; edited: boolean };

const E = "/evidence";

export const evidenceApi = {
  standards: (cls: string, subject = "arabic") => get<PickStandard[]>(`${E}/classes/${cls}/standards?subject=${subject}`),
  classView: (cls: string) => get<ClassEvidence>(`${E}/classes/${cls}`),
  record: (cls: string, body: CheckIn, key: string) => post<Json>(`${E}/classes/${cls}/checks`, body, key),
  check: (id: string) => get<CheckView>(`${E}/checks/${id}`),
  correct: (result: string, body: { outcome: Outcome; next_step: string | null; note: string | null; explained: string | null }) =>
    put<CheckResult>(`${E}/results/${result}`, body),
  voidCheck: (id: string, reason: string) => post<CheckView>(`${E}/checks/${id}/void`, { reason }),
  tracker: (org: string, year: number) => get<Tracker>(`${E}/orgs/${org}/tracker?school_year=${year}`),
  packs: (org: string, year: number) => get<PackHeader[]>(`${E}/orgs/${org}/packs?school_year=${year}`),
  build: (org: string, year: number) => post<PackHeader>(`${E}/orgs/${org}/packs?school_year=${year}`, {}, newKey("pack")),
  withdraw: (pack: string) => post<PackHeader>(`${E}/packs/${pack}/withdraw`),
  saveEntry: (org: string, kind: EntryKind, code: string, body: { school_year: number; status?: ChecklistStatus; text?: string | null; revision: number }) =>
    put<Entry>(`${E}/orgs/${org}/entries/${kind}/${code}`, body),
  packJsonUrl: (pack: string) => `/api/v1${E}/packs/${pack}`,
  packCsvUrl: (pack: string) => `/api/v1${E}/packs/${pack}/csv`,
  saveLevel: (org: string, code: string, body: { school_year: number; level: number; revision: number }) =>
    put<{ revision: number }>(`${E}/orgs/${org}/entries/criterion_level/${code}`, body),
  oral: (check: string) => get<OralStatus>(`${E}/checks/${check}/transcripts`),
  oralDraft: (check: string, pupil: string, body: { audio_base64: string; language: "ar" | "en" }) =>
    post<OralDraft>(`${E}/checks/${check}/transcripts/${pupil}/draft`, body),
  confirmTranscript: (check: string, pupil: string, body: TranscriptIn) =>
    put<Transcript>(`${E}/checks/${check}/transcripts/${pupil}`, body),
  removeTranscript: (check: string, pupil: string) => api<void>("DELETE", `${E}/checks/${check}/transcripts/${pupil}`),
  entries: (org: string, year: number) => get<Entries>(`${E}/orgs/${org}/entries?school_year=${year}`),
};

/** One key per check form in this tab, so a double tap or a retry records one check. */
export function newCheckKey(): string {
  return newKey("check");
}

