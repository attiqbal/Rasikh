// The exam list and the public course outline (sections, domains, skills, lessons, videos,
// plans), generated from content/ by scripts/build-catalogue.mjs. Safe to show signed out: titles
// and counts only. The outline is the SAT's for now; a second exam gets its own outline keyed by
// exam id (docs/architecture/ADDING_AN_EXAM.md).
import data from "./catalogue.json" with { type: "json" };

export type CatalogueSkill = {
  id: string;
  name: string;
  description: string;
  lesson: { title: string; summary: string; minutes: number } | null;
  videos: number;
  traps: { code: string; name: string }[];
};
export type CatalogueDomain = { name: string; skills: CatalogueSkill[] };
export type CatalogueSection = {
  id: "reading_writing" | "math";
  name: string;
  minutes: number;
  modules: number;
  questions: number;
  domains: CatalogueDomain[];
};
export type CataloguePlan = {
  id: string;
  title: string;
  days: number;
  minutes_per_day: number;
  mocks: number;
  summary: string;
  best_for: string;
};
export type CatalogueExam = {
  id: string;
  name: string;
  short: string;
  status: "live" | "planned";
  audience: string;
  tagline: string;
  score_label: string;
  disclaimer: string;
  stage?: string;
  subject?: string;
};
export type PathVideo = { label: string; title: string; seconds: number };
export type PathUnit = { id: string; title: string; summary: string; basics: PathVideo[]; skills: string[] };
export type PathSubject = { id: "math" | "reading_writing"; name: string; goal: string; units: PathUnit[] };
export type LearningPath = {
  version: string;
  subjects: PathSubject[];
  /** How the digital SAT works and test-day skills: the Mock tab's tracker. */
  exam_guide: { title: string; summary: string; units: PathUnit[] };
};
export type Catalogue = {
  path: LearningPath;
  exams: CatalogueExam[];
  sections: CatalogueSection[];
  orientation: { title: string; seconds: number }[];
  totals: { skills: number; lessons: number; videos: number };
  plans: CataloguePlan[];
};

export const catalogue = data as Catalogue;

/** Every exam on the site: live courses first, then listed planned ones. */
export const exams: CatalogueExam[] = catalogue.exams;
export const liveExams = exams.filter((e) => e.status === "live");

/** Name of an exam id for chips and the course switcher; falls back to the id. */
export function examName(id: string): string {
  return exams.find((e) => e.id === id)?.name ?? id.toUpperCase();
}

/** Public course page of an exam. */
export const courseHref = (id: string) => `/courses/${id}`;

const bySkill = new Map(
  catalogue.sections.flatMap((s) => s.domains.flatMap((d) => d.skills.map((k) => [k.id, { ...k, section: s.id, domain: d.name }] as const))),
);

/** A skill with its section and domain, or undefined for an unknown id. */
export function skillInfo(id: string) {
  return bySkill.get(id);
}

/** Readable name for a skill id such as "MATH-ALG-01"; falls back to the id itself. */
export function skillName(id: string): string {
  return bySkill.get(id)?.name ?? id;
}

/** Skills in course order, for "next lesson" links. */
export const skillOrder: string[] = catalogue.sections.flatMap((s) => s.domains.flatMap((d) => d.skills.map((k) => k.id)));

/** The lesson page for a skill, inside a student's area. */
export function lessonHref(studentId: string, skillId: string): string {
  return `/app/s/${studentId}/lessons/LESSON-${skillId}`;
}

/** The order Examutor teaches in: subjects, then units, foundations first (content/sat/learning_path.json). */
export const learningPath: LearningPath = catalogue.path;
