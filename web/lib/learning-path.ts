// The learning path with one student's progress laid over it: which videos are watched and
// which lessons are done or under way, per unit and per subject. Two areas use it: Learn (the
// concept units of Math and Reading and Writing) and Mock (the exam guide: how the digital SAT
// works and test-day skills). Pure functions, tested in learning-path.test.ts.
import type { LessonList, SkillLevel, SkillMap, Video } from "./api.ts";
import { learningPath, skillInfo, type LearningPath, type PathUnit } from "./catalogue.ts";

export type Status = "done" | "doing" | "todo";
export type Area = "learn" | "mock";

export type VideoStep = {
  kind: "video";
  key: string;
  label: string;
  title: string;
  seconds: number;
  status: Status;
  href: string;
};
export type LessonStep = {
  kind: "lesson";
  key: string;
  skillId: string;
  lessonId: string;
  title: string;
  status: Status;
  level: SkillLevel;
  videos: number;
  videosWatched: number;
  href: string;
};
export type Step = VideoStep | LessonStep;

export type UnitView = {
  id: string;
  subject: string;
  title: string;
  summary: string;
  steps: Step[];
  done: number;
  total: number;
  /** Questions in the unit check (server decides; same rule as unit-check-v1), 0 if none. */
  check: number;
};
export type SubjectView = { id: string; name: string; goal: string; units: UnitView[]; done: number; total: number };
export type GuideView = { title: string; summary: string; units: UnitView[]; done: number; total: number };
export type PathView = {
  /** Learn: concept units per subject. */
  subjects: SubjectView[];
  /** Mock: the exam guide. */
  guide: GuideView;
  /** Next Learn step (started first, else the first not done). */
  next: Step | null;
  /** Next exam-guide video. */
  guideNext: Step | null;
};

/** Same rule as backend learning_path.unit_check_plan: about 10, at least 2 per skill, at most 20. */
export function unitCheckSize(skills: number): number {
  if (!skills) return 0;
  const per = Math.min(Math.max(2, Math.ceil(10 / skills)), Math.floor(20 / skills));
  return per * skills;
}

const videoStatus = (v: Video | undefined): Status =>
  v?.watched ? "done" : v && (v.seconds_watched ?? 0) > 0 ? "doing" : "todo";

/** Where a video plays: exam-guide videos on the Mock tab, everything else on Learn. */
export const watchHref = (studentId: string, label: string, area: Area = "learn") =>
  area === "mock" ? `/app/s/${studentId}/mock/watch/${label}` : `/app/s/${studentId}/watch/${label}`;
/** Which course a video belongs to, from its label (GRE-..., GM-..., GMAT-...); anything else is SAT. */
export const examOfLabel = (label: string): string => (label.startsWith("GRE-") ? "gre" : label.startsWith("GM") ? "gmat" : "sat");
export const lessonHref = (studentId: string, lessonId: string) => `/app/s/${studentId}/lessons/${lessonId}`;

const sum = (units: UnitView[], k: "done" | "total") => units.reduce((n, u) => n + u[k], 0);
const firstOpen = (units: UnitView[]) => {
  const steps = units.flatMap((u) => u.steps);
  return steps.find((s) => s.status === "doing") ?? steps.find((s) => s.status === "todo") ?? null;
};

export function buildPath(
  studentId: string,
  lessons: LessonList | null,
  skills: SkillMap | null,
  path: LearningPath = learningPath,
): PathView {
  const videos = new Map<string, Video>();
  for (const v of lessons?.orientation ?? []) videos.set(v.label, v);
  for (const list of Object.values(lessons?.library ?? {})) for (const v of list) videos.set(v.label, v);
  const lessonOf = new Map((lessons?.lessons ?? []).map((l) => [l.skill_id, l]));
  const levelOf = new Map((skills?.skills ?? []).map((s) => [s.skill_id, s.level]));

  const videoStep = (p: { label: string; title: string; seconds: number }, area: Area): VideoStep => ({
    kind: "video",
    key: p.label,
    label: p.label,
    title: p.title,
    seconds: p.seconds,
    status: videoStatus(videos.get(p.label)),
    href: watchHref(studentId, p.label, area),
  });
  const lessonStep = (skillId: string): LessonStep => {
    const l = lessonOf.get(skillId);
    const info = skillInfo(skillId);
    const lessonId = l?.lesson_id ?? `LESSON-${skillId}`;
    const watched = l?.videos_watched ?? 0;
    return {
      kind: "lesson",
      key: skillId,
      skillId,
      lessonId,
      title: info?.name ?? l?.title ?? skillId,
      status: l?.completed ? "done" : l && (l.furthest_block > 0 || watched > 0) ? "doing" : "todo",
      level: levelOf.get(skillId) ?? "not_started",
      videos: l?.videos ?? info?.videos ?? 0,
      videosWatched: watched,
      href: lessonHref(studentId, lessonId),
    };
  };
  const unitView = (u: PathUnit, subject: string, area: Area): UnitView => {
    const steps: Step[] = [...u.basics.map((b) => videoStep(b, area)), ...u.skills.map(lessonStep)];
    return {
      id: u.id,
      subject,
      title: u.title,
      summary: u.summary,
      steps,
      done: steps.filter((s) => s.status === "done").length,
      total: steps.length,
      // Unit checks exist on the server for hand-built paths only, and not for an essay unit.
      check: !path.version.startsWith("outline-") && u.check !== false ? unitCheckSize(u.skills.length) : 0,
    };
  };

  const subjects = path.subjects.map((s) => {
    const units = s.units.map((u) => unitView(u, s.id, "learn"));
    return { id: s.id, name: s.name, goal: s.goal, units, done: sum(units, "done"), total: sum(units, "total") };
  });
  const guideUnits = path.exam_guide.units.map((u) => unitView(u, "guide", "mock"));
  const guide = { title: path.exam_guide.title, summary: path.exam_guide.summary, units: guideUnits, done: sum(guideUnits, "done"), total: sum(guideUnits, "total") };
  return { subjects, guide, next: firstOpen(subjects.flatMap((s) => s.units)), guideNext: firstOpen(guideUnits) };
}

const unitsOf = (view: PathView, area: Area) => (area === "mock" ? view.guide.units : view.subjects.flatMap((s) => s.units));

/** The unit holding a step (a video label or a skill id), with the step's place in it. */
export function findStep(view: PathView, key: string): { unit: UnitView; index: number; area: Area } | null {
  for (const area of ["learn", "mock"] as const) {
    for (const unit of unitsOf(view, area)) {
      const index = unit.steps.findIndex((s) => s.key === key);
      if (index !== -1) return { unit, index, area };
    }
  }
  return null;
}

/** The step after this one in teaching order, within the same area, for "Up next" links. */
export function stepAfter(view: PathView, key: string): Step | null {
  const found = findStep(view, key);
  if (!found) return null;
  const all = unitsOf(view, found.area).flatMap((u) => u.steps);
  const i = all.findIndex((s) => s.key === key);
  return all[i + 1] ?? null;
}
