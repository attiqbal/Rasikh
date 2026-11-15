// Which course (exam) a signed-in page is showing, and that course's learning path. The SAT has a
// hand-built path (content/sat/learning_path.json); every other live course gets one made from
// its outline: a subject per section, a unit per domain. Pure functions, tested in
// courses.test.ts; the React side is components/course.tsx.
import { examName, examShort, learningPath, outlineOf, type LearningPath } from "./catalogue.ts";
import { sectionName } from "./sections.ts";

export const DEFAULT_COURSE = "sat";

/** Which course a lesson, skill or video id belongs to (GRE-..., GM-..., GMAT-...); else the SAT. */
export function examOfId(id: string): string {
  const bare = id.replace(/^LESSON-/, "");
  if (bare.startsWith("GRE-")) return "gre";
  if (bare.startsWith("GM-") || bare.startsWith("GMAT-")) return "gmat";
  return DEFAULT_COURSE;
}

/** The course a page's address names through its lesson or video, or null. */
export function examOfPath(pathname: string): string | null {
  const m = pathname.match(/^\/app\/s\/[^/]+\/(?:lessons|watch|mock\/watch)\/([^/?#]+)/);
  return m ? examOfId(decodeURIComponent(m[1])) : null;
}

/**
 * The course to show: the one the address names (a lesson or video of it, then ?course=), else
 * the one last chosen on this device, else the student's first course. Never a course the
 * student does not have.
 */
export function resolveCourse(enrolled: string[], hints: { path?: string | null; param?: string | null; stored?: string | null }): string {
  const mine = enrolled.length ? enrolled : [DEFAULT_COURSE];
  for (const pick of [hints.path, hints.param, hints.stored]) if (pick && mine.includes(pick)) return pick;
  return mine[0];
}

/** "?exam=gre" for API calls about a course; nothing for the SAT (the API's default). */
export const examQuery = (exam: string, lead: "?" | "&" = "?") => (exam === DEFAULT_COURSE ? "" : `${lead}exam=${exam}`);

/** Short tab label of a section ("Verbal", "Quant", "Reading & Writing"). */
const SHORT: Record<string, string> = {
  math: "Math",
  reading_writing: "Reading & Writing",
  analytical_writing: "Writing",
  verbal_reasoning: "Verbal",
  quantitative_reasoning: "Quant",
  data_insights: "Data Insights",
};
export const sectionShort = (id: string) => SHORT[id] ?? sectionName(id);

const paths = new Map<string, LearningPath>();

/** The learning path of a course. Only the SAT's has foundation videos, unit checks and a guide. */
export function pathFor(exam: string): LearningPath {
  if (exam === DEFAULT_COURSE) return learningPath;
  const cached = paths.get(exam);
  if (cached) return cached;
  const outline = outlineOf(exam);
  const path: LearningPath = {
    version: `outline-${exam}`,
    subjects: (outline?.sections ?? []).map((s) => ({
      id: s.id as LearningPath["subjects"][number]["id"],
      name: sectionName(s.id),
      goal: `${s.domains.map((d) => d.name).join(", ")}.`,
      units: s.domains.map((d, i) => ({
        id: `${exam}-${s.id}-${i + 1}`,
        title: d.name,
        summary: d.skills.map((k) => k.name).join(", "),
        basics: [],
        skills: d.skills.map((k) => k.id),
      })),
    })),
    exam_guide: { title: `The ${examShort(exam)}`, summary: "", units: [] },
  };
  paths.set(exam, path);
  return path;
}

/** Only the SAT's hand-built units have a unit check on the server (unit-check-v1). */
export const hasUnitChecks = (exam: string) => exam === DEFAULT_COURSE;

/** Sections a practice set can be drawn from, for the Quick set picker. Essay sections have none. */
export function practiceSections(exam: string): { value: string; label: string }[] {
  if (exam === DEFAULT_COURSE) {
    return [
      { value: "reading_writing", label: "Reading and Writing" },
      { value: "math", label: "Math" },
    ];
  }
  return (outlineOf(exam)?.sections ?? []).filter((s) => s.questions).map((s) => ({ value: s.id, label: sectionName(s.id) }));
}

export type CourseInfo = { exam: string; name: string; short: string; isSat: boolean };
export const courseInfo = (exam: string): CourseInfo => ({ exam, name: examName(exam), short: examShort(exam), isSat: exam === DEFAULT_COURSE });
