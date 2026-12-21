// Shapes and calls for Rasikh lessons and the resource library (B2). The server authorises every
// call (anything not visible is a 404); these screens only choose what to show. Pupils never
// receive teacher notes or check questions: the server leaves them out of the pupil view.

import { get, newKey, patch, post, put } from "@/lib/api";

import type { Bi } from "@/lib/lesson-text";

export type { Bi };
export type SimulationEmbed = {
  source: "phet" | "geogebra"; source_name: { ar: string; en: string }; title: Bi | null;
  url_ar: string; url_en: string;
};
export type PupilSection = {
  code: string; pupil_text: Bi | null; resource_ids: string[]; simulation_embeds?: SimulationEmbed[];
};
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
  language: "ar" | "en" | "both"; subject: string | null; grade_min: number | null; grade_max: number | null;
  pupil_visible: boolean; untagged: boolean; standards: { id: string }[];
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
export type Folder = { id: string; scope: "school" | "class" | "personal"; name: string; class_id: string | null; mine: boolean };
export type Details = {
  title: string; language: "ar" | "en" | "both"; description?: string | null; subject?: string | null;
  grade_min?: number | null; grade_max?: number | null; standard_ids?: string[]; cross_tags?: string[]; pupil_visible: boolean;
};
export const libraryApi = {
  folders: (org: string, cls?: string) => get<Folder[]>(`${LI}/schools/${org}/folders${cls ? `?class_id=${cls}` : ""}`),
  createClassFolder: (org: string, cls: string, name: string) =>
    post<Folder>(`${LI}/schools/${org}/folders`, { scope: "class", class_id: cls, name }, newKey("folder")),
  inFolder: (org: string, folder: string) => get<Resource[]>(`${LI}/schools/${org}/resources?folder_id=${folder}&limit=100`),
  addLink: (folder: string, body: Details & { kind: "link" | "text"; url?: string; body?: string }) =>
    post<Resource>(`${LI}/folders/${folder}/resources`, body, newKey("res")),
  setDetails: (res: string, body: Details) => put<Resource>(`${LI}/resources/${res}/details`, body),
  search: (org: string, q: string) => get<Resource[]>(`${LI}/schools/${org}/resources?q=${encodeURIComponent(q)}`),
  classResources: (cls: string) => get<ResourceSummary[]>(`${LI}/classes/${cls}/me/resources`),
  classResource: (cls: string, res: string) => get<Content>(`${LI}/classes/${cls}/me/resources/${res}/content`),
};

export { pick, safeHref, withoutDiacritics } from "@/lib/lesson-text";

/** The details of a resource as they are, with pupil visibility changed (PUT replaces all of them). */
export function withVisibility(r: Resource, pupil_visible: boolean): Details {
  return {
    title: r.title, language: r.language, description: r.description, subject: r.subject,
    grade_min: r.grade_min, grade_max: r.grade_max, standard_ids: r.standards.map((s) => s.id),
    cross_tags: r.cross_tags.map((c) => c.code), pupil_visible,
  };
}
