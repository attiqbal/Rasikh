"use client";

import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { BookOpen, Check, ChevronDown, CircleDot, ClipboardCheck, ListTree, PlayCircle, X } from "lucide-react";
import { ApiError, get, newKey, post, type LessonList, type PracticeSet, type SkillLevel, type SkillMap } from "@/lib/api";
import { buildPath, findStep, type PathView, type Status, type Step, type UnitView } from "@/lib/learning-path";
import { minutes } from "@/components/video";

// The side tracker for Learn and Practice: the learning path (subjects, units in teaching order,
// each unit's basics videos and lessons, then its unit check) with this student's progress.
// A sticky column on laptops; on phones a bar at the top that opens the same list in a drawer.

/** Lessons + skill map for one student, folded into the learning path. */
export function useLearnData(studentId: string) {
  const [lessons, setLessons] = useState<LessonList | null>(null);
  const [skills, setSkills] = useState<SkillMap | null>(null);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(() => {
    get<LessonList>(`/students/${studentId}/lessons`)
      .then(setLessons)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load lessons."));
    get<SkillMap>(`/students/${studentId}/skills`).then(setSkills).catch(() => setSkills(null));
  }, [studentId]);
  useEffect(load, [load]);
  const view = useMemo(() => buildPath(studentId, lessons, skills), [studentId, lessons, skills]);
  return { lessons, skills, view, error, reload: load };
}

/** Start the unit check of a unit. The server picks the skills and the number of questions. */
export function useUnitCheck(studentId: string) {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  async function start(unitId: string) {
    setBusy(unitId);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${studentId}/practice-sets`, { unit_id: unitId }, newKey("unit"));
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start the unit check.");
      setBusy(null);
    }
  }
  return { busy, error, start };
}

const LEVEL_FILL: Record<SkillLevel, number> = { not_started: 0, building: 1, solid: 2, mastered: 3 };
const LEVEL_LABEL: Record<SkillLevel, string> = { not_started: "Not started", building: "Building", solid: "Solid", mastered: "Mastered" };

/** Three small bars: how practice on this skill is going (skill map level, a study aid). */
export function Mastery({ level, className = "" }: { level: SkillLevel; className?: string }) {
  const fill = LEVEL_FILL[level];
  return (
    <span role="img" aria-label={`Practice: ${LEVEL_LABEL[level]}`} title={LEVEL_LABEL[level]} className={`inline-flex items-end gap-0.5 ${className}`}>
      {[1, 2, 3].map((n) => (
        <span key={n} className={`w-1 rounded-full ${n <= fill ? (fill === 3 ? "bg-success" : "bg-primary") : "bg-muted"}`} style={{ height: 4 + n * 3 }} />
      ))}
    </span>
  );
}

export function StatusIcon({ status, className = "size-5" }: { status: Status; className?: string }) {
  if (status === "done")
    return (
      <span aria-label="Done" role="img" className={`grid shrink-0 place-items-center rounded-full bg-success text-background ${className}`}>
        <Check className="size-3/5" strokeWidth={3} aria-hidden />
      </span>
    );
  if (status === "doing") return <CircleDot role="img" aria-label="In progress" className={`shrink-0 text-primary ${className}`} />;
  return <span role="img" aria-label="Not started" className={`shrink-0 rounded-full border-2 border-border ${className}`} />;
}

export function Meter({ value, max, label, className = "" }: { value: number; max: number; label: string; className?: string }) {
  const pct = max ? Math.round((value / max) * 100) : 0;
  return (
    <span role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={max} aria-valuenow={value} className={`block h-1.5 overflow-hidden rounded-full bg-muted ${className}`}>
      <span className="block h-full rounded-full bg-primary transition-[width] duration-500" style={{ width: `${pct}%` }} />
    </span>
  );
}

const SUBJECT_SHORT: Record<string, string> = { start: "Start", math: "Math", reading_writing: "Reading & Writing", test_day: "Test day" };

/** The tracker list itself, used in the sidebar and in the phone drawer. */
export function PathTracker({ view, studentId, current, onNavigate }: { view: PathView; studentId: string; current?: string; onNavigate?: () => void }) {
  const here = current ? findStep(view, current) : null;
  const initial = here?.unit.subject === "start" ? "math" : (here?.unit.subject ?? (view.next ? (findStep(view, view.next.key)?.unit.subject ?? "math") : "math"));
  const [subject, setSubject] = useState(initial === "start" ? "math" : initial);
  const check = useUnitCheck(studentId);
  const shown = view.subjects.find((s) => s.id === subject) ?? view.subjects[0];
  const firstOpen = shown.units.find((u) => u.done < u.total)?.id;
  return (
    <div className="flex flex-col gap-3">
      <UnitBlock unit={view.start} current={current} open={here?.unit.id === "START" || view.start.done < view.start.total} onNavigate={onNavigate} />
      <div role="tablist" aria-label="Subjects" className="grid grid-cols-3 gap-1 rounded-full bg-background p-1">
        {view.subjects.map((s) => (
          <button
            key={s.id}
            role="tab"
            aria-selected={s.id === shown.id}
            onClick={() => setSubject(s.id)}
            className={`min-h-9 truncate rounded-full px-2 text-xs font-semibold ${s.id === shown.id ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-heading"}`}
          >
            {SUBJECT_SHORT[s.id] ?? s.name}
          </button>
        ))}
      </div>
      <div role="tabpanel" aria-label={shown.name} className="flex flex-col gap-2">
        <div className="flex items-center justify-between gap-2 px-1">
          <p className="text-xs text-muted-foreground">{shown.goal}</p>
        </div>
        <div className="flex items-center gap-2 px-1">
          <Meter value={shown.done} max={shown.total} label={`${shown.name} progress`} className="flex-1" />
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

function UnitBlock({ unit, number, current, open, onNavigate, onCheck, checking }: {
  unit: UnitView; number?: number; current?: string; open: boolean; onNavigate?: () => void; onCheck?: () => void; checking?: boolean;
}) {
  const complete = unit.total > 0 && unit.done === unit.total;
  return (
    <details open={open} className="group rounded-[var(--radius-md)] bg-background/60 ring-1 ring-hairline [&_summary::-webkit-details-marker]:hidden">
      <summary className="flex min-h-12 cursor-pointer list-none items-center gap-3 px-3 py-2">
        <span aria-hidden className={`grid size-7 shrink-0 place-items-center rounded-full font-display text-xs ${complete ? "bg-success text-background" : "bg-muted text-heading"}`}>
          {complete ? <Check className="size-4" strokeWidth={3} /> : (number ?? "★")}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-semibold text-heading">{unit.title}</span>
          <span className="mt-1 flex items-center gap-2">
            <Meter value={unit.done} max={unit.total} label={`${unit.title} progress`} className="flex-1" />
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
              className="mt-1 flex min-h-11 w-full items-center gap-3 rounded-full border border-dashed border-border px-3 text-left text-sm hover:border-primary disabled:opacity-50"
            >
              <ClipboardCheck aria-hidden className="size-5 shrink-0 text-primary" />
              <span className="flex-1 font-semibold text-heading">{checking ? "Starting…" : "Unit check"}</span>
              <span className="text-xs text-muted-foreground">{unit.check} questions</span>
            </button>
          </li>
        )}
      </ol>
    </details>
  );
}

function StepRow({ step, current, onNavigate }: { step: Step; current: boolean; onNavigate?: () => void }) {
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
          <PlayCircle aria-label="Video" className="size-4 shrink-0 text-muted-foreground" />
        ) : (
          <BookOpen aria-label="Lesson" className="size-4 shrink-0 text-muted-foreground" />
        )}
        <span className={`min-w-0 flex-1 leading-tight ${current ? "font-semibold text-heading" : ""}`}>{step.title}</span>
        {step.kind === "lesson" ? <Mastery level={step.level} /> : <span className="text-[11px] text-muted-foreground">{minutes(step.seconds)}</span>}
      </a>
    </li>
  );
}

/**
 * Page frame with the tracker: a sticky left column from `lg`, and on smaller screens a bar
 * under the header that opens the tracker as a drawer.
 */
export function LearnFrame({ studentId, current, view, children }: { studentId: string; current?: string; view: PathView; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const closeRef = useRef<HTMLButtonElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!open) return;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
      opener.current?.focus();
    };
  }, [open]);
  const here = current ? findStep(view, current) : null;
  const all = [view.start, ...view.subjects.flatMap((s) => s.units)];
  const done = all.reduce((n, u) => n + u.done, 0);
  const total = all.reduce((n, u) => n + u.total, 0);
  return (
    <div className="lg:grid lg:grid-cols-[19rem_minmax(0,1fr)] lg:items-start lg:gap-8">
      <aside aria-label="Your learning path" className="sticky top-24 hidden max-h-[calc(100dvh-7rem)] overflow-y-auto rounded-[var(--radius-lg)] bg-card p-3 lg:block">
        <TrackerHeading done={done} total={total} />
        <PathTracker view={view} studentId={studentId} current={current} />
      </aside>
      <div className="min-w-0">
        <button
          ref={opener}
          onClick={() => setOpen(true)}
          aria-expanded={open}
          aria-controls="path-drawer"
          className="mb-4 flex min-h-12 w-full items-center gap-3 rounded-full bg-card px-4 text-left lg:hidden"
        >
          <ListTree aria-hidden className="size-5 shrink-0 text-primary" />
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-semibold text-heading">{here ? here.unit.title : "Your learning path"}</span>
            <span className="block text-xs text-muted-foreground">{here ? `Step ${here.index + 1} of ${here.unit.total}` : `${done} of ${total} steps done`}</span>
          </span>
          <Meter value={done} max={total} label="Path progress" className="w-16" />
        </button>
        {children}
      </div>
      {open && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button aria-label="Close" tabIndex={-1} className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
          <div id="path-drawer" role="dialog" aria-modal="true" aria-label="Your learning path" className="animate-rise absolute inset-y-0 left-0 flex w-[min(24rem,92vw)] flex-col bg-card">
            <div className="flex items-center justify-between gap-2 p-3 pb-0">
              <TrackerHeading done={done} total={total} />
              <button ref={closeRef} onClick={() => setOpen(false)} aria-label="Close the path" className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-muted">
                <X aria-hidden className="size-5" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-3 pb-8">
              <PathTracker view={view} studentId={studentId} current={current} onNavigate={() => setOpen(false)} />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function TrackerHeading({ done, total }: { done: number; total: number }) {
  return (
    <div className="mb-3 flex items-baseline justify-between gap-2 px-1">
      <p className="font-display text-xl text-heading">Your path</p>
      <p className="text-xs tabular-nums text-muted-foreground">{done} of {total} done</p>
    </div>
  );
}
