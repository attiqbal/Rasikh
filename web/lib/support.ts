// Calls for the screens around one pupil's support: individual plans (B6), exemptions from a
// compulsory subject (B2), and a parent's yes or no to AI (B9). The server decides who sees what.

import { get, newKey, post, put } from "@/lib/api";

const S = "/safeguarding";

export type SchoolPupil = { pupil_id: string; name: string; class: string };
export const schoolPupils = (org: string) => get<SchoolPupil[]>(`${S}/orgs/${org}/pupils`);

export type PlanStatus = "draft" | "ready" | "submitted" | "approved" | "returned" | "ended";
export const NEED_AREAS = ["learning", "communication", "sensory", "physical", "social_emotional", "other"] as const;
export type NeedArea = (typeof NEED_AREAS)[number];
export type Goal = { goal: string; measure: string; standard_code?: string | null; review_on?: string | null };
export type Provision = { what: string; who: string; how_often: string };
export type SectionValue = string | string[] | Goal[] | Provision[];
export type Sections = Record<string, SectionValue | undefined>;
export type FormatSection = { key: string; kind: "text" | "list" | "goals" | "provision"; required: boolean; label_en: string; label_ar: string };
export type PlanRow = {
  plan_id: string; pupil_id: string; pupil: string; status: PlanStatus; version: number;
  voucher: boolean; need_area: NeedArea; review_on: string | null; updated_at: string;
};
export type Plan = {
  plan_id: string; pupil_id: string; status: PlanStatus; version: number; format: FormatSection[];
  placeholder_format: boolean; sections: Sections; review_on: string | null; view: "full" | "teaching";
  voucher?: boolean; need_area?: NeedArea; decision_reference?: string | null; missing?: string[]; can_manage?: boolean; pupil?: string;
  history?: { kind: string; status: PlanStatus; version: number; note: string | null; at: string }[];
};

export const plansApi = {
  school: (org: string) => get<PlanRow[]>(`${S}/orgs/${org}/plans`),
  klass: (cls: string) => get<Plan[]>(`${S}/classes/${cls}/plans`),
  one: (id: string) => get<Plan>(`${S}/plans/${id}`),
  create: (org: string, body: { pupil_id: string; voucher: boolean; need_area: NeedArea }, key: string) =>
    post<Plan>(`${S}/orgs/${org}/plans`, body, key),
  edit: (id: string, sections: Sections, review_on: string | null) =>
    put<Plan>(`${S}/plans/${id}`, { sections, review_on }, newKey("plan")),
  move: (id: string, to: PlanStatus, body: { note?: string; reference?: string }) =>
    post<Plan>(`${S}/plans/${id}/status`, { to, ...body }, newKey("plan-step")),
};

export const EXEMPT_SUBJECTS = ["arabic", "islamic", "qatar_history"] as const;
export type ExemptSubject = (typeof EXEMPT_SUBJECTS)[number];
export type Exemption = {
  id: string; pupil_id: string; pupil: string; subject: ExemptSubject; academic_year: string;
  ministry_reference: string | null; decided_on: string | null; status: "granted" | "withdrawn";
};

const X = "/exemptions";
export const exemptionsApi = {
  school: (org: string, year: string) => get<Exemption[]>(`${X}/schools/${org}?year=${year}`),
  klass: (cls: string) => get<{ pupil_id: string; subject: ExemptSubject }[]>(`${X}/classes/${cls}`),
  record: (pupil: string, body: { subject: ExemptSubject; academic_year: string; ministry_reference?: string; decided_on?: string }, key: string) =>
    post<Exemption>(`${X}/pupils/${pupil}`, body, key),
  withdraw: (id: string) => post<Exemption>(`${X}/${id}/withdraw`, undefined, newKey("exempt")),
};

export const aiConsentApi = {
  get: (cls: string, pupil: string) => get<{ granted: boolean | null }>(`/ai/classes/${cls}/pupils/${pupil}/consent`),
  set: (cls: string, pupil: string, granted: boolean) => put<{ granted: boolean }>(`/ai/classes/${cls}/pupils/${pupil}/consent`, { granted }),
};
