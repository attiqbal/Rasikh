// The public course outline (sections, domains, skills, lessons, videos, plans), generated from
// content/sat by scripts/build-catalogue.mjs. Safe to show signed out: titles and counts only.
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
export type Catalogue = {
  sections: CatalogueSection[];
  orientation: { title: string; seconds: number }[];
  totals: { skills: number; lessons: number; videos: number };
  plans: CataloguePlan[];
};

export const catalogue = data as Catalogue;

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
