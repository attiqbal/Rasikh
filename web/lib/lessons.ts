// Shapes and calls for Rasikh lessons and the resource library (B2). The server authorises every
// call (anything not visible is a 404); these screens only choose what to show. Pupils never
// receive teacher notes or check questions: the server leaves them out of the pupil view.

import { ApiError, csrf, get, newKey, patch, post, put } from "@/lib/api";

import type { Bi } from "@/lib/lesson-text";
import type { PackedInk } from "@/lib/ink";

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

export type TagGroup = { code: string; provenance: string; title: Bi; tags: { code: string; ar: string; en: string }[] };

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
  tags: () => get<{ groups: TagGroup[] }>(`${LI}/cross-tags`),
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

// ---- lesson studio (item 30) ------------------------------------------------------------------

export type TemplateSection = {
  code: string; core: boolean; checks: boolean; suggested_minutes: number | null;
  title: { ar: string; en: string }; guide: { ar: string; en: string };
};
export type LessonTemplate = { version: "rosenshine-v1" | "free-v1"; source: string; text_status: string; sections: TemplateSection[] };
export type StudioSimulation = { source: "phet" | "geogebra"; ref: string; title?: Bi | null };
export type StudioSection = {
  code: string; minutes?: number | null; teacher_notes?: Bi | null; pupil_text?: Bi | null;
  checks?: Bi[]; resource_ids?: string[]; simulations?: StudioSimulation[];
};
export type StandardRef = { id: string; code?: string; text_ar?: string | null; text_en?: string | null };
export type LessonVersionView = {
  lesson_id: string; version: number; status: "draft" | "published" | "superseded"; subject: string; grade: number;
  template: "rosenshine-v1" | "free-v1" | null; title: string; language: "ar" | "en" | "both";
  duration_minutes: number | null; standards: StandardRef[]; cross_tags: { code: string; name_ar: string; name_en: string }[];
  resources: ResourceSummary[]; published_at: string | null; drafted_by: string | null;
  sections: StudioSection[]; latest_version: number; published_version: number | null; publish_problems?: string[];
};
export type StudioLesson = LessonSummary & { mine: boolean };
export type PickableStandard = { id: string; subject: string; code: string; text_ar: string | null; text_en: string | null; grade: number; provenance: string };
export type Draft = {
  title: string; language: "ar" | "en" | "both"; template?: "rosenshine-v1" | "free-v1" | null;
  duration_minutes?: number | null; sections: StudioSection[]; standard_ids: string[]; cross_tags: string[];
};

export const studioApi = {
  templates: () => get<LessonTemplate[]>(`${LE}/templates`),
  lessons: (org: string, mine = false) => get<StudioLesson[]>(`${LE}/schools/${org}${mine ? "?mine=true" : ""}`),
  standards: (org: string, subject: string, grade: number) =>
    get<PickableStandard[]>(`${LE}/schools/${org}/standards?subject=${subject}&grade=${grade}`),
  starter: (standard_ids: string[], language: "ar" | "en" | "both", template: "rosenshine-v1" | "free-v1") =>
    post<Draft & { cross_tag_codes: string[] }>(`${LE}/starter`, { standard_ids, language, template }),
  create: (org: string, body: { subject: string; grade: number; title: string; language: "ar" | "en" | "both";
    template?: string; draft?: Draft; from_starter?: boolean }) => post<LessonVersionView>(`${LE}/schools/${org}`, body, newKey("lesson")),
  view: (id: string, version?: number) => get<LessonVersionView>(`${LE}/${id}${version ? `?version=${version}` : ""}`),
  versions: (id: string) => get<{ version: number; status: string; title: string; published_at: string | null }[]>(`${LE}/${id}/versions`),
  save: (id: string, draft: Draft) => put<LessonVersionView>(`${LE}/${id}/draft`, draft),
  publish: (id: string) => post<LessonVersionView>(`${LE}/${id}/publish`),
  newVersion: (id: string) => post<LessonVersionView>(`${LE}/${id}/new-version`),
  copy: (id: string) => post<LessonVersionView>(`${LE}/${id}/copy`, undefined, newKey("copy")),
  archive: (id: string) => post<LessonSummary>(`${LE}/${id}/archive`),
};

/** The draft to save from a lesson as shown: sections keep only what the editor writes. */
export function draftOf(v: LessonVersionView): Draft {
  return {
    title: v.title, language: v.language, template: v.template, duration_minutes: v.duration_minutes,
    standard_ids: v.standards.map((s) => s.id), cross_tags: v.cross_tags.map((c) => c.code),
    sections: v.sections.map(({ code, minutes, teacher_notes, pupil_text, checks, resource_ids, simulations }) =>
      ({ code, minutes: minutes ?? null, teacher_notes: teacher_notes ?? null, pupil_text: pupil_text ?? null,
        checks: checks ?? [], resource_ids: resource_ids ?? [], simulations: simulations ?? [] })),
  };
}

// ---- full library (item 30) -------------------------------------------------------------------

export type LibraryResource = Resource & { latest_version: number; updated_at: string; archived: boolean };
export type ResourceVersion = { number: number; note: string | null; created_at: string; file_name?: string | null };
export type FolderRow = Folder & { parent_id: string | null };

export const libraryStudioApi = {
  folders: (org: string) => get<FolderRow[]>(`${LI}/schools/${org}/folders`),
  createFolder: (org: string, scope: "school" | "personal", name: string, parent_id?: string) =>
    post<FolderRow>(`${LI}/schools/${org}/folders`, { scope, name, parent_id }, newKey("folder")),
  rename: (folder: string, name: string) => put<FolderRow>(`${LI}/folders/${folder}/name`, { name }),
  archiveFolder: (folder: string) => post<FolderRow>(`${LI}/folders/${folder}/archive`),
  search: (org: string, f: { q?: string; folder_id?: string; subject?: string; grade?: number; kind?: string; language?: string }) => {
    const qs = new URLSearchParams({ limit: "100" });
    for (const [k, v] of Object.entries(f)) if (v !== undefined && v !== "") qs.set(k, String(v));
    return get<LibraryResource[]>(`${LI}/schools/${org}/resources?${qs}`);
  },
  resource: (id: string) => get<LibraryResource & { versions: ResourceVersion[] }>(`${LI}/resources/${id}`),
  open: (id: string, version?: number) => get<Content>(`${LI}/resources/${id}/content${version ? `?version=${version}` : ""}`),
  addVersion: (id: string, body: { url?: string; body?: string; note?: string }) =>
    post<ResourceVersion>(`${LI}/resources/${id}/versions`, body, newKey("ver")),
  move: (id: string, folder_id: string) => post<LibraryResource>(`${LI}/resources/${id}/move`, { folder_id }),
  archive: (id: string) => post<LibraryResource>(`${LI}/resources/${id}/archive`),
  upload: (folder: string, file: File, title: string, language: "ar" | "en" | "both") =>
    sendFile<LibraryResource>(`${LI}/folders/${folder}/files?title=${encodeURIComponent(title)}&language=${language}`, file, newKey("file")),
  uploadVersion: (id: string, file: File, note: string) =>
    sendFile<ResourceVersion>(`${LI}/resources/${id}/file-versions${note ? `?note=${encodeURIComponent(note)}` : ""}`, file, newKey("filever")),
};

async function sendFile<T>(path: string, file: File, key: string): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": file.type || "application/octet-stream", "Idempotency-Key": key, "X-File-Name": encodeURIComponent(file.name),
  };
  const token = csrf.get();
  if (token) headers["X-CSRF-Token"] = token;
  const res = await fetch(`/api/v1${path}`, { method: "POST", headers, credentials: "same-origin", body: file });
  const data = await res.json().catch(() => undefined);
  if (!res.ok) throw new ApiError(res.status, data?.detail ?? "Something went wrong.");
  return data as T;
}

// ---- pupil ink (worksheets, letter formation) and live slide annotation ------------------------
// The pupil's own pages are stored on the server so they follow the pupil between devices and
// their teacher can look at them (each look is logged). Nothing here is marked or reported.

export type InkSummary = { pupil_id: string; ref: string; strokes: number; tries: number; updated_at: string };
export type InkPage = { ref: string; strokes: number; tries: number; updated_at: string; ink: PackedInk };
export type LiveState = { seq: number; changed: boolean; section: string | null; ink?: PackedInk | null };

export const inkApi = {
  myPages: (cls: string, plan: string) => get<InkSummary[]>(`${LE}/classes/${cls}/me/${plan}/ink`),
  myPage: (cls: string, plan: string, section: string) => get<InkPage>(`${LE}/classes/${cls}/me/${plan}/ink/${section}`),
  savePage: (cls: string, plan: string, section: string, ink: PackedInk) =>
    put<InkSummary>(`${LE}/classes/${cls}/me/${plan}/ink/${section}`, { ink }),
  myLive: (cls: string, plan: string, since?: number) =>
    get<LiveState>(`${LE}/classes/${cls}/me/${plan}/live${since !== undefined ? `?since=${since}` : ""}`),
  classPages: (cls: string, plan: string) => get<InkSummary[]>(`${LE}/classes/${cls}/plans/${plan}/ink`),
  pupilPage: (cls: string, plan: string, pupil: string, section: string) =>
    get<InkPage>(`${LE}/classes/${cls}/plans/${plan}/ink/${pupil}/${section}`),
  present: (cls: string, plan: string, section: string | null) =>
    put<LiveState>(`${LE}/classes/${cls}/plans/${plan}/live`, { section }),
  annotate: (cls: string, plan: string, section: string, ink: PackedInk) =>
    put<{ section: string; seq: number }>(`${LE}/classes/${cls}/plans/${plan}/live/${section}`, { ink }),
  live: (cls: string, plan: string, opts: { since?: number; section?: string } = {}) => {
    const q = new URLSearchParams();
    if (opts.since !== undefined) q.set("since", String(opts.since));
    if (opts.section) q.set("section", opts.section);
    const s = q.toString();
    return get<LiveState>(`${LE}/classes/${cls}/plans/${plan}/live${s ? `?${s}` : ""}`);
  },
  myLetters: (cls: string) => get<{ open: boolean; letters: InkSummary[] }>(`${LE}/classes/${cls}/letters/me`),
  myLetter: (cls: string, code: string) => get<InkPage>(`${LE}/classes/${cls}/letters/me/${code}`),
  saveLetter: (cls: string, code: string, ink: PackedInk) => put<InkSummary>(`${LE}/classes/${cls}/letters/me/${code}`, { ink }),
  classLetters: (cls: string) => get<InkSummary[]>(`${LE}/classes/${cls}/letters`),
  pupilLetter: (cls: string, pupil: string, code: string) => get<InkPage>(`${LE}/classes/${cls}/letters/${pupil}/${code}`),
};
