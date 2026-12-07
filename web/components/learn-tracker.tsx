"use client";

import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { BookOpen, Check, ChevronDown, CircleDot, ClipboardCheck, Gauge, ListTree, MonitorPlay, PlayCircle, Timer, X } from "lucide-react";
import { ApiError, get, newKey, post, type LessonList, type Pace, type PracticeSet, type SkillLevel, type SkillMap, type SkillRow, type Video } from "@/lib/api";
import { buildPath, findStep, type PathView, type Status, type Step, type UnitView } from "@/lib/learning-path";
import type { LearningPath } from "@/lib/catalogue";
import { examQuery, hasUnitChecks, pathFor, sectionShort } from "@/lib/courses";
import { useCourse } from "@/components/course";
import { minutes } from "@/components/video";
import { useT } from "@/components/i18n-provider";

// Side trackers, one per tab, each about that tab's job:
// - Learn: concept units of Math and Reading and Writing (basics videos, lessons, unit check).
// - Practice: speed and accuracy per skill against the test's pace, with timed sets.
// - Mock: the exam guide (how the digital SAT works, answering smart, test day).
// A sticky column on laptops; on phones a bar at the top that opens the same list in a drawer.

/** Lessons + skill map for one student, folded into the learning path of the course on show. */
export function useLearnData(studentId: string, examOverride?: string) {
  const t = useT();
  const course = useCourse();
  const exam = examOverride ?? course.exam;
  const [lessons, setLessons] = useState<LessonList | null>(null);
  const [skills, setSkills] = useState<SkillMap | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(() => {
    const q = examQuery(exam);
    get<LessonList>(`/students/${studentId}/lessons${q}`)
      .then(setLessons)
      .catch((e) => setError(e instanceof ApiError ? e.message : t("tracker.loadFailed")));
    get<SkillMap>(`/students/${studentId}/skills${q}`).then(setSkills).catch(() => setSkills(null));
  }, [studentId, exam]);
  useEffect(load, [load]);
  const view = useMemo(() => buildPath(studentId, lessons, skills, pathFor(exam)), [studentId, lessons, skills, exam]);
  /** Fold a video's new watch progress in, so the tracker ticks it off straight away. */
  const markVideo = useCallback((v: Video) => {
    const swap = (list: Video[]) => list.map((x) => (x.label === v.label ? { ...x, watched: v.watched, seconds_watched: v.seconds_watched } : x));
    setLessons((l) => l && {
      ...l,
      orientation: swap(l.orientation),
      library: Object.fromEntries(Object.entries(l.library).map(([g, list]) => [g, swap(list)])) as LessonList["library"],
    });
  }, []);
  return { lessons, skills, view, error, reload: load, markVideo };
}

/** Start the unit check of a unit. The server picks the skills and the number of questions. */
export function useUnitCheck(studentId: string) {
  const t = useT();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  async function start(unitId: string) {
    setBusy(unitId);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${studentId}/practice-sets`, { unit_id: unitId }, newKey("unit"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("tracker.checkFailed"));
      setBusy(null);
    }
  }
  return { busy, error, start };
}

const LEVEL_FILL: Record<SkillLevel, number> = { not_started: 0, building: 1, solid: 2, mastered: 3 };
const LEVEL_KEY: Record<SkillLevel, string> = { not_started: "notStarted", building: "building", solid: "solid", mastered: "mastered" };

/** Three small bars: how practice on this skill is going (skill map level, a study aid). */
export function Mastery({ level, className = "" }: { level: SkillLevel; className?: string }) {
  const t = useT();
  const fill = LEVEL_FILL[level];
  return (
    <span role="img" aria-label={t("tracker.practiceLevel", { level: t(`skills.level.${LEVEL_KEY[level]}`) })} title={t(`skills.level.${LEVEL_KEY[level]}`)} className={`inline-flex items-end gap-0.5 ${className}`}>
      {[1, 2, 3].map((n) => (
        <span key={n} className={`w-1 rounded-full ${n <= fill ? (fill === 3 ? "bg-success" : "bg-primary") : "bg-muted"}`} style={{ height: 4 + n * 3 }} />
      ))}
    </span>
  );
}

export function StatusIcon({ status, className = "size-5" }: { status: Status; className?: string }) {
  const t = useT();
  if (status === "done")
    return (
      <span aria-label={t("tracker.done")} role="img" className={`grid shrink-0 place-items-center rounded-full bg-success text-background ${className}`}>
        <Check className="size-3/5" strokeWidth={3} aria-hidden />
      </span>
    );
  if (status === "doing") return <CircleDot role="img" aria-label={t("path.inProgress")} className={`shrink-0 text-primary ${className}`} />;
  return <span role="img" aria-label={t("skills.level.notStarted")} className={`shrink-0 rounded-full border-2 border-border ${className}`} />;
}

export function Meter({ value, max, label, className = "" }: { value: number; max: number; label: string; className?: string }) {
  const pct = max ? Math.round((value / max) * 100) : 0;
  return (
    <span role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={max} aria-valuenow={value} className={`block h-1.5 overflow-hidden rounded-full bg-muted ${className}`}>
      <span className="block h-full rounded-full bg-primary transition-[width] duration-500" style={{ width: `${pct}%` }} />
    </span>
  );
}


type Tr = (key: string, vars?: Record<string, string | number>) => string;

/** "about 71 s a question in Reading & Writing, 95 s in Math" for the course on show. */
export function paceLine(path: LearningPath, targets: Record<string, number> | undefined, t: Tr, about = true): string {
  const parts = path.subjects
    .filter((s) => targets?.[s.id])
    .map((s, i) => t(i === 0 ? "tracker.paceFirst" : "tracker.paceMore", { s: targets![s.id], section: sectionShort(s.id) }));
  if (!parts.length) return t("tracker.paceUnset");
  const list = parts.join(t("tracker.listJoin"));
  return about ? t("tracker.paceAbout", { list }) : list;
}

function SubjectTabs({ subjects, value, onChange }: { subjects: { id: string; name: string }[]; value: string; onChange: (id: string) => void }) {
  const t = useT();
  if (subjects.length < 2) return null;
  return (
    <div role="tablist" aria-label={t("tracker.subjects")} className="grid auto-cols-fr grid-flow-col gap-1 rounded-full bg-background p-1">
      {subjects.map((s) => (
        <button
          key={s.id}
          role="tab"
          aria-selected={s.id === value}
          onClick={() => onChange(s.id)}
          className={`min-h-9 truncate rounded-full px-2 text-xs font-semibold ${s.id === value ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-heading"}`}
        >
          {sectionShort(s.id)}
        </button>
      ))}
    </div>
  );
}

/** Learn: the concept units of each subject, with lesson and video progress. */
export function PathTracker({ view, studentId, current, onNavigate }: { view: PathView; studentId: string; current?: string; onNavigate?: () => void }) {
  const t = useT();
  const here = current ? findStep(view, current) : null;
  const nextSubject = view.next ? findStep(view, view.next.key)?.unit.subject : undefined;
  const [subject, setSubject] = useState(here?.area === "learn" ? here.unit.subject : (nextSubject ?? view.subjects[0]?.id ?? ""));
  const check = useUnitCheck(studentId);
  const shown = view.subjects.find((s) => s.id === subject) ?? view.subjects[0];
  if (!shown) return null;
  const firstOpen = shown.units.find((u) => u.done < u.total)?.id;
  return (
    <div className="flex flex-col gap-3">
      <SubjectTabs subjects={view.subjects} value={shown.id} onChange={setSubject} />
      <div role="tabpanel" aria-label={shown.name} className="flex flex-col gap-2">
        <p className="px-1 text-xs text-muted-foreground">{shown.goal}</p>
        <div className="flex items-center gap-2 px-1">
          <Meter value={shown.done} max={shown.total} label={t("path.progress", { title: shown.name })} className="flex-1" />
          <span className="text-xs font-semibold tabular-nums text-heading">{shown.done}/{shown.total}</span>
        </div>
        {shown.units.map((u, i) => (
          <UnitBlock
            key={u.id}
            unit={u}
            number={i + 1}
            current={current}
            open={here ? here.unit.id === u.id : u.id === firstOpen}
            onNavigate={onNavigate}
            onCheck={u.check ? () => check.start(u.id) : undefined}
            checking={check.busy === u.id}
          />
        ))}
        {check.error && <p role="alert" className="px-1 text-xs text-danger">{check.error}</p>}
      </div>
    </div>
  );
}

/** Mock: the exam guide, so the test feels familiar before a mock. */
export function GuideTracker({ view, current, onNavigate }: { view: PathView; current?: string; onNavigate?: () => void }) {
  const here = current ? findStep(view, current) : null;
  const firstOpen = view.guide.units.find((u) => u.done < u.total)?.id;
  return (
    <div className="flex flex-col gap-2">
      <p className="px-1 text-xs text-muted-foreground">{view.guide.summary}</p>
      {view.guide.units.map((u, i) => (
        <UnitBlock key={u.id} unit={u} number={i + 1} current={current} open={here ? here.unit.id === u.id : u.id === firstOpen} onNavigate={onNavigate} />
      ))}
    </div>
  );
}

/** Seconds per question by skill and the test's pace, for the Practice tracker. */
export function usePace(studentId: string) {
  const { q } = useCourse();
  const [pace, setPace] = useState<Pace | null>(null);
  const [skills, setSkills] = useState<SkillMap | null>(null);
  useEffect(() => {
    get<Pace>(`/students/${studentId}/pace${q}`).then(setPace).catch(() => setPace(null));
    get<SkillMap>(`/students/${studentId}/skills${q}`).then(setSkills).catch(() => setSkills(null));
  }, [studentId, q]);
  return { pace, skills };
}

/** Start a timed set (a clock at test pace on each question) on one skill or a whole section. */
export function useTimedSet(studentId: string) {
  const t = useT();
  const { exam } = useCourse();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  async function start(key: string, body: Record<string, unknown>) {
    setBusy(key);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${studentId}/practice-sets`, { count: 10, exam, ...body, timed: true }, newKey("timed"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("skills.startFailed"));
      setBusy(null);
    }
  }
  return { busy, error, start };
}

/** "48 s" against the test pace: green at or under it, amber up to a quarter over, red beyond. */
export function PaceChip({ seconds, target, className = "" }: { seconds: number | null | undefined; target: number; className?: string }) {
  const t = useT();
  if (seconds == null) {
    return (
      <span className={`text-[11px] text-muted-foreground ${className}`} title={t("tracker.noTimed")}>
        <span aria-hidden>{t("tracker.secondsNone")}</span>
        <span className="sr-only">{t("tracker.noTimed")}</span>
      </span>
    );
  }
  const tone = seconds <= target ? "bg-success/15 text-success" : seconds <= target * 1.25 ? "bg-warning/15 text-warning" : "bg-danger/15 text-danger";
  return (
    <span title={t("tracker.medianTitle", { s: target })} className={`rounded-full px-2 py-0.5 text-[11px] font-semibold tabular-nums ${tone} ${className}`}>
      {t("tracker.seconds", { s: seconds })}
    </span>
  );
}

/** Practice: how fast and how well each skill is going, unit by unit, with a timed set per skill. */
export function PracticeTracker({ studentId, pace, skills }: { studentId: string; pace: Pace | null; skills: SkillMap | null }) {
  const t = useT();
  const course = useCourse();
  const subjects = course.path.subjects.filter((s) => !pace || pace.targets[s.id]);
  const [subject, setSubject] = useState("");
  const timed = useTimedSet(studentId);
  const check = useUnitCheck(studentId);
  const shown = subjects.find((s) => s.id === subject) ?? subjects[0];
  if (!shown) return null;
  const target = pace?.targets[shown.id] ?? (shown.id === "math" ? 95 : 71);
  const row = new Map((skills?.skills ?? []).map((s) => [s.skill_id, s]));
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-3 rounded-[var(--radius-md)] bg-background/60 px-3 py-2 ring-1 ring-hairline">
        <Gauge aria-hidden className="size-5 shrink-0 text-primary" />
        <p className="text-xs leading-snug">
          <span className="font-semibold text-heading">{t("tracker.testPace")}</span> {paceLine(course.path, pace?.targets, t)}.
        </p>
      </div>
      <SubjectTabs subjects={subjects} value={shown.id} onChange={setSubject} />
      {shown.units.map((u, i) => {
        const rows = u.skills.map((id) => row.get(id)).filter((r): r is SkillRow => !!r);
        const solid = rows.filter((r) => r.level === "solid" || r.level === "mastered").length;
        return (
          <details key={u.id} open={i === 0 || rows.some((r) => r.answered > 0)} className="group rounded-[var(--radius-md)] bg-background/60 ring-1 ring-hairline [&_summary::-webkit-details-marker]:hidden">
            <summary className="flex min-h-12 cursor-pointer list-none items-center gap-3 px-3 py-2">
              <span aria-hidden className="grid size-7 shrink-0 place-items-center rounded-full bg-muted font-display text-xs text-heading">{i + 1}</span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-sm font-semibold text-heading">{u.title}</span>
                <span className="block text-[11px] text-muted-foreground">{t("tracker.skillsSolid", { solid, total: u.skills.length })}</span>
              </span>
              <ChevronDown aria-hidden className="size-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-180" />
            </summary>
            <ul className="flex flex-col gap-0.5 px-2 pb-2">
              {u.skills.map((id) => {
                const r = row.get(id);
                const p = pace?.skills[id];
                return (
                  <li key={id}>
                    <button
                      onClick={() => timed.start(id, { skill_id: id })}
                      disabled={timed.busy !== null}
                      aria-label={t("tracker.startTimed", { name: r?.name ?? id })}
                      className="flex min-h-11 w-full items-center gap-2 rounded-full px-3 py-1.5 text-start text-sm hover:bg-muted disabled:opacity-50"
                    >
                      <Timer aria-hidden className="size-4 shrink-0 text-muted-foreground" />
                      <span className="min-w-0 flex-1 leading-tight">{timed.busy === id ? t("path.starting") : (r?.name ?? id)}</span>
                      <PaceChip seconds={p?.median_seconds} target={target} />
                      <Mastery level={r?.level ?? "not_started"} />
                    </button>
                  </li>
                );
              })}
              {hasUnitChecks(course.exam) && (
                <li>
                  <button
                    onClick={() => check.start(u.id)}
                    disabled={check.busy !== null}
                    className="mt-1 flex min-h-11 w-full items-center gap-3 rounded-full border border-dashed border-border px-3 text-start text-sm hover:border-primary disabled:opacity-50"
                  >
                    <ClipboardCheck aria-hidden className="size-5 shrink-0 text-primary" />
                    <span className="flex-1 font-semibold text-heading">{check.busy === u.id ? t("path.starting") : t("path.unitCheck")}</span>
                    <span className="text-xs text-muted-foreground">{t("tracker.mixedSet")}</span>
                  </button>
                </li>
              )}
            </ul>
          </details>
        );
      })}
      {(timed.error || check.error) && <p role="alert" className="px-1 text-xs text-danger">{timed.error ?? check.error}</p>}
      <p className="px-1 text-[11px] text-muted-foreground">{t("tracker.tapSkill")}</p>
    </div>
  );
}

function UnitBlock({ unit, number, current, open, onNavigate, onCheck, checking }: {
  unit: UnitView; number?: number; current?: string; open: boolean; onNavigate?: () => void; onCheck?: () => void; checking?: boolean;
}) {
  const complete = unit.total > 0 && unit.done === unit.total;
  const t = useT();
  return (
    <details open={open} className="group rounded-[var(--radius-md)] bg-background/60 ring-1 ring-hairline [&_summary::-webkit-details-marker]:hidden">
      <summary className="flex min-h-12 cursor-pointer list-none items-center gap-3 px-3 py-2">
        <span aria-hidden className={`grid size-7 shrink-0 place-items-center rounded-full font-display text-xs ${complete ? "bg-success text-background" : "bg-muted text-heading"}`}>
          {complete ? <Check className="size-4" strokeWidth={3} /> : (number ?? "★")}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-semibold text-heading">{unit.title}</span>
          <span className="mt-1 flex items-center gap-2">
            <Meter value={unit.done} max={unit.total} label={t("path.progress", { title: unit.title })} className="flex-1" />
            <span className="text-[11px] tabular-nums text-muted-foreground">{unit.done}/{unit.total}</span>
          </span>
        </span>
        <ChevronDown aria-hidden className="size-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-180" />
      </summary>
      <ol className="flex flex-col gap-0.5 px-2 pb-2">
        {unit.steps.map((s) => <StepRow key={s.key} step={s} current={current === s.key} onNavigate={onNavigate} />)}
        {onCheck && (
          <li>
            <button
              onClick={onCheck}
              disabled={checking}
              className="mt-1 flex min-h-11 w-full items-center gap-3 rounded-full border border-dashed border-border px-3 text-start text-sm hover:border-primary disabled:opacity-50"
            >
              <ClipboardCheck aria-hidden className="size-5 shrink-0 text-primary" />
              <span className="flex-1 font-semibold text-heading">{checking ? t("path.starting") : t("path.unitCheck")}</span>
              <span className="text-xs text-muted-foreground">{t("tracker.nQuestions", { n: unit.check })}</span>
            </button>
          </li>
        )}
      </ol>
    </details>
  );
}

function StepRow({ step, current, onNavigate }: { step: Step; current: boolean; onNavigate?: () => void }) {
  const t = useT();
  return (
    <li>
      <a
        href={step.href}
        onClick={onNavigate}
        aria-current={current ? "page" : undefined}
        className={`flex min-h-11 items-center gap-3 rounded-full px-3 py-1.5 text-sm ${current ? "bg-primary/15 ring-1 ring-primary" : "hover:bg-muted"}`}
      >
        <StatusIcon status={step.status} />
        {step.kind === "video" ? (
          <PlayCircle aria-label={t("tracker.video")} className="size-4 shrink-0 text-muted-foreground" />
        ) : (
          <BookOpen aria-label={t("skills.lesson")} className="size-4 shrink-0 text-muted-foreground" />
        )}
        <span className={`min-w-0 flex-1 leading-tight ${current ? "font-semibold text-heading" : ""}`}>{step.title}</span>
        {step.kind === "lesson" ? <Mastery level={step.level} /> : <span className="text-[11px] text-muted-foreground">{minutes(step.seconds, t)}</span>}
      </a>
    </li>
  );
}

/**
 * Page frame with a tracker: a sticky left column from `lg`, and on smaller screens a bar under
 * the header that opens the tracker as a drawer.
 */
export function SideFrame({ title, detail, barTitle, barDetail, done, total, icon = "path", tracker, children }: {
  title: string;
  detail: string;
  barTitle: string;
  barDetail: string;
  done?: number;
  total?: number;
  icon?: "path" | "pace" | "guide";
  tracker: (onNavigate?: () => void) => ReactNode;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const t = useT();
  const closeRef = useRef<HTMLButtonElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    const back = opener.current;
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
      back?.focus();
    };
  }, [open]);
  const Icon = icon === "pace" ? Gauge : icon === "guide" ? MonitorPlay : ListTree;
  const heading = (
    <div className="mb-3 flex items-baseline justify-between gap-2 px-1">
      <p className="font-display text-xl text-heading">{title}</p>
      <p className="text-xs tabular-nums text-muted-foreground">{detail}</p>
    </div>
  );
  return (
    <div className="lg:grid lg:grid-cols-[19rem_minmax(0,1fr)] lg:items-start lg:gap-8">
      <aside aria-label={title} className="sticky top-24 hidden max-h-[calc(100dvh-7rem)] overflow-y-auto rounded-[var(--radius-lg)] bg-card p-3 lg:block">
        {heading}
        {tracker()}
      </aside>
      <div className="min-w-0">
        <button
          ref={opener}
          onClick={() => setOpen(true)}
          aria-expanded={open}
          aria-controls="side-drawer"
          className="mb-4 flex min-h-12 w-full items-center gap-3 rounded-full bg-card px-4 text-start lg:hidden"
        >
          <Icon aria-hidden className="size-5 shrink-0 text-primary" />
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-semibold text-heading">{barTitle}</span>
            <span className="block truncate text-xs text-muted-foreground">{barDetail}</span>
          </span>
          {total ? <Meter value={done ?? 0} max={total} label={t("path.progress", { title })} className="w-16" /> : <ChevronDown aria-hidden className="size-4 text-muted-foreground" />}
        </button>
        {children}
      </div>
      {open && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button aria-label={t("calc.close")} tabIndex={-1} className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
          <div id="side-drawer" role="dialog" aria-modal="true" aria-label={title} className="animate-rise absolute inset-y-0 start-0 flex w-[min(24rem,92vw)] flex-col bg-card">
            <div className="flex items-center justify-between gap-2 p-3 pb-0">
              <div className="flex-1">{heading}</div>
              <button ref={closeRef} onClick={() => setOpen(false)} aria-label={t("calc.close")} className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-muted">
                <X aria-hidden className="size-5" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-3 pb-8">{tracker(() => setOpen(false))}</div>
          </div>
        </div>
      )}
    </div>
  );
}

/** Learn pages: the concept path. */
export function LearnFrame({ studentId, current, view, children }: { studentId: string; current?: string; view: PathView; children: ReactNode }) {
  const t = useT();
  const here = current ? findStep(view, current) : null;
  const done = view.subjects.reduce((n, s) => n + s.done, 0);
  const total = view.subjects.reduce((n, s) => n + s.total, 0);
  return (
    <SideFrame
      title={t("tracker.topics")}
      detail={t("tracker.doneOf", { done, total })}
      barTitle={here?.area === "learn" ? here.unit.title : t("tracker.topics")}
      barDetail={here?.area === "learn" ? t("tracker.stepOf", { n: here.index + 1, total: here.unit.total }) : t("learn.stepsDone", { done, total })}
      done={done}
      total={total}
      tracker={(nav) => <PathTracker view={view} studentId={studentId} current={current} onNavigate={nav} />}
    >
      {children}
    </SideFrame>
  );
}

/** Mock pages: the exam guide. */
export function GuideFrame({ current, view, children }: { current?: string; view: PathView; children: ReactNode }) {
  const t = useT();
  const here = current ? findStep(view, current) : null;
  return (
    <SideFrame
      title={view.guide.title}
      detail={t("tracker.watchedOf", { done: view.guide.done, total: view.guide.total })}
      barTitle={here?.area === "mock" ? here.unit.title : view.guide.title}
      barDetail={here?.area === "mock" ? t("tracker.videoOf", { n: here.index + 1, total: here.unit.total }) : t("tracker.videosWatched", { done: view.guide.done, total: view.guide.total })}
      done={view.guide.done}
      total={view.guide.total}
      icon="guide"
      tracker={(nav) => <GuideTracker view={view} current={current} onNavigate={nav} />}
    >
      {children}
    </SideFrame>
  );
}

/** Practice pages: speed and accuracy. */
export function PracticeFrame({ studentId, children }: { studentId: string; children: ReactNode }) {
  const t = useT();
  const { pace, skills } = usePace(studentId);
  const course = useCourse();
  const timedSkills = Object.values(pace?.skills ?? {}).filter((s) => s.timed > 0).length;
  return (
    <SideFrame
      title={t("tracker.speed")}
      detail={t("tracker.skillsTimed", { n: timedSkills })}
      barTitle={t("tracker.speed")}
      barDetail={`${t("tracker.testPace")} ${paceLine(course.path, pace?.targets, t, false)}`}
      icon="pace"
      tracker={() => <PracticeTracker studentId={studentId} pace={pace} skills={skills} />}
    >
      {children}
    </SideFrame>
  );
}
