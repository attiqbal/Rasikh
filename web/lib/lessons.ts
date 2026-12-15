// Shapes and calls for Rasikh lessons and the resource library (B2). The server authorises every
// call (anything not visible is a 404); these screens only choose what to show. Pupils never
// receive teacher notes or check questions: the server leaves them out of the pupil view.

import { get, newKey, patch, post } from "@/lib/api";

import type { Bi } from "@/lib/lesson-text";

export type { Bi };
export type PupilSection = { code: string; pupil_text: Bi | null; resource_ids: string[] };
export type ResourceSummary = { id: string; title: string; kind: "file" | "link" | "text"; language: string; version: number };
export type PupilLessonItem = { id: string; title: string; language: string; subject: string; planned_for: string };
export type PupilLesson = {
  plan_id: string; planned_for: string; lesson_id: string; title: string; language: "ar" | "en" | "both";
  subject: string; sections: PupilSection[]; resources: ResourceSummary[];
};
export type Content =
  | { kind: "file"; resource_id: string; version: number; file_name: string; url: string }
  | { kind: "link"; resource_id: string; version: number; url: string }
  | { kind: "text"; resource_id: string; version: number; body: string };
export type LessonSummary = {
  id: string; subject: string; grade: number; title: string;
  latest_version: number; published_version: number | null; archived: boolean;
};
export type ClassPlan = {
  id: string; class_id: string; lesson_id: string; version: number; newer_version: boolean;
  title: string; subject: string; grade: number; planned_for: string;
  status: "planned" | "taught" | "skipped"; released_to_pupils: boolean;
};
export type Resource = {
  id: string; folder_id: string; kind: "file" | "link" | "text"; title: string; description: string | null;
  language: string; subject: string | null; pupil_visible: boolean; untagged: boolean;
  cross_tags: { code: string; name_ar: string; name_en: string }[];
};

const LE = "/lessons";
const LI = "/library";
export const lessonsApi = {
  forSchool: (org: string) => get<LessonSummary[]>(`${LE}/schools/${org}`),
  plans: (cls: string) => get<ClassPlan[]>(`${LE}/classes/${cls}/plans`),
  plan: (cls: string, lesson_id: string, planned_for: string) =>
    post<ClassPlan>(`${LE}/classes/${cls}/plans`, { lesson_id, planned_for }, newKey("plan")),
  setPlan: (cls: string, plan: string, body: Partial<Pick<ClassPlan, "status" | "released_to_pupils">>) =>
    patch<ClassPlan>(`${LE}/classes/${cls}/plans/${plan}`, body),
  mine: (cls: string) => get<PupilLessonItem[]>(`${LE}/classes/${cls}/me`),
  mineOne: (cls: string, plan: string) => get<PupilLesson>(`${LE}/classes/${cls}/me/${plan}`),
  mineResource: (cls: string, plan: string, res: string) => get<Content>(`${LE}/classes/${cls}/me/${plan}/resources/${res}`),
};
export const libraryApi = {
  search: (org: string, q: string) => get<Resource[]>(`${LI}/schools/${org}/resources?q=${encodeURIComponent(q)}`),
  classResources: (cls: string) => get<ResourceSummary[]>(`${LI}/classes/${cls}/me/resources`),
  classResource: (cls: string, res: string) => get<Content>(`${LI}/classes/${cls}/me/resources/${res}/content`),
};

export { pick, safeHref, withoutDiacritics } from "@/lib/lesson-text";
