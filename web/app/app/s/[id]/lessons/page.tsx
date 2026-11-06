"use client";

import { use } from "react";
import { ArrowRight, BookOpen, Check, ChevronDown, ClipboardCheck, PlayCircle } from "lucide-react";
import type { Video } from "@/lib/api";
import { watchHref, type Step, type SubjectView, type UnitView } from "@/lib/learning-path";
import { LearnFrame, Mastery, Meter, StatusIcon, useLearnData, useUnitCheck } from "@/components/learn-tracker";
import { minutes } from "@/components/video";
import { ErrorNote } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";

const LIBRARY = [
  { key: "trap", name: "Trap shorts", blurb: "75-second films on the tricky answers that catch people." },
  { key: "app", name: "How to use Examutor", blurb: "Short guides to every part of the app." },
  { key: "promo", name: "About Examutor", blurb: "What Examutor is and who it is for." },
] as const;

// The Learn hub, laid out as the learning path: Start here, then each subject's units in
// teaching order (foundation videos, then lessons, then a unit check). The side tracker shows
// the same path with progress; this page shows each unit in full.
export default function Lessons({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { lessons, view, error } = useLearnData(id);
  const check = useUnitCheck(id);

  if (error && !lessons) return <ErrorNote message={error} />;
  if (!lessons) return <p>Loading…</p>;
  const units = [view.start, ...view.subjects.flatMap((s) => s.units)];
  const done = units.reduce((n, u) => n + u.done, 0);
  const total = units.reduce((n, u) => n + u.total, 0);
  const next = view.next;
  return (
    <LearnFrame studentId={id} view={view}>
      <div className="flex flex-col gap-8">
        <PageTitle title="Learn">
          Every topic in the order that builds a strong base: foundations first, then lessons, with a
          short check after each unit. {done} of {total} steps done.
        </PageTitle>

        {next && <ContinueCard step={next} unit={units.find((u) => u.steps.includes(next))} />}

        <ErrorNote message={check.error} />
        <section aria-labelledby="start-here" className="flex flex-col gap-3">
          <h2 id="start-here" className="font-display text-3xl">{view.start.title}</h2>
          <p className="text-sm text-muted-foreground">{view.start.summary}</p>
          <ol className="grid gap-2 sm:grid-cols-2">
            {view.start.steps.map((s) => <StepTile key={s.key} step={s} />)}
          </ol>
        </section>

        {view.subjects.map((s) => (
          <Subject key={s.id} subject={s} nextKey={next?.key} checking={check.busy} onCheck={check.start} />
        ))}

        <section aria-labelledby="library" className="flex flex-col gap-3">
          <h2 id="library" className="font-display text-3xl">More videos</h2>
          {LIBRARY.map((g) => {
            const vids: Video[] = lessons.library?.[g.key] ?? [];
            if (!vids.length) return null;
            return (
              <details key={g.key} className="group rounded-[var(--radius-lg)] bg-card [&_summary::-webkit-details-marker]:hidden">
                <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-3 px-5 py-3">
                  <span>
                    <span className="block font-semibold text-heading">{g.name} ({vids.length})</span>
                    <span className="block text-sm text-muted-foreground">{g.blurb}</span>
                  </span>
                  <ArrowRight aria-hidden className="size-5 shrink-0 transition-transform group-open:rotate-90" />
                </summary>
                <ul className="grid gap-1 px-3 pb-3 sm:grid-cols-2">
                  {vids.map((v) => (
                    <li key={v.label}>
                      <a href={watchHref(id, v.label)} className="flex min-h-11 items-center gap-3 rounded-full px-3 text-sm hover:bg-muted">
                        <StatusIcon status={v.watched ? "done" : (v.seconds_watched ?? 0) > 0 ? "doing" : "todo"} className="size-4" />
                        <span className="min-w-0 flex-1 truncate">{v.title}</span>
                        <span className="text-xs text-muted-foreground">{minutes(v.seconds)}</span>
                      </a>
                    </li>
                  ))}
                </ul>
              </details>
            );
          })}
        </section>
      </div>
    </LearnFrame>
  );
}

function ContinueCard({ step, unit }: { step: Step; unit?: UnitView }) {
  const started = step.status === "doing";
  return (
    <a href={step.href} className="group flex flex-col gap-3 rounded-[var(--radius-lg)] bg-primary p-6 text-primary-foreground sm:flex-row sm:items-center">
      <span aria-hidden className="grid size-14 shrink-0 place-items-center rounded-full bg-primary-foreground text-primary">
        {step.kind === "video" ? <PlayCircle className="size-7" /> : <BookOpen className="size-7" />}
      </span>
      <span className="flex-1">
        <span className="block text-xs font-bold uppercase tracking-wide">{started ? "Continue where you left off" : "Up next"}{unit ? ` · ${unit.title}` : ""}</span>
        <span className="block font-display text-3xl leading-[0.95]">{step.title}</span>
        <span className="mt-1 block text-sm">{step.kind === "video" ? `Video · ${minutes(step.seconds)}` : `Lesson · ${step.videos} videos and practice`}</span>
      </span>
      <ArrowRight aria-hidden className="size-7 shrink-0 transition-transform group-hover:translate-x-1" />
    </a>
  );
}

function Subject({ subject, nextKey, checking, onCheck }: { subject: SubjectView; nextKey?: string; checking: string | null; onCheck: (unitId: string) => void }) {
  return (
    <section aria-labelledby={`subject-${subject.id}`} className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <div className="flex items-baseline justify-between gap-3">
          <h2 id={`subject-${subject.id}`} className="font-display text-4xl uppercase leading-[0.85] tracking-[-0.04em]">{subject.name}</h2>
          <span className="text-sm font-semibold tabular-nums text-heading">{subject.done}/{subject.total}</span>
        </div>
        <p className="text-sm text-muted-foreground">{subject.goal}</p>
        <Meter value={subject.done} max={subject.total} label={`${subject.name} progress`} />
      </div>
      <ol className="flex flex-col gap-4">
        {subject.units.map((u, i) => (
          <li key={u.id}>
            <UnitCard
              unit={u}
              number={i + 1}
              // Open the unit being worked on; finished and later units fold to their header.
              open={u.steps.some((st) => st.key === nextKey) || (u.done > 0 && u.done < u.total)}
              checking={checking === u.id}
              onCheck={() => onCheck(u.id)}
            />
          </li>
        ))}
      </ol>
    </section>
  );
}

function UnitCard({ unit, number, open, checking, onCheck }: { unit: UnitView; number: number; open: boolean; checking: boolean; onCheck: () => void }) {
  const videos = unit.steps.filter((s) => s.kind === "video");
  const lessons = unit.steps.filter((s) => s.kind === "lesson");
  const complete = unit.total > 0 && unit.done === unit.total;
  return (
    <details open={open} className={`group rounded-[var(--radius-lg)] bg-card [&_summary::-webkit-details-marker]:hidden ${open ? "ring-2 ring-primary/60" : ""}`}>
      <summary className="flex cursor-pointer list-none items-start gap-4 p-5 sm:p-6">
        <span aria-hidden className={`grid size-12 shrink-0 place-items-center rounded-full font-display text-lg ${complete ? "bg-success text-background" : "bg-muted text-heading"}`}>
          {complete ? <Check className="size-6" strokeWidth={3} /> : number}
        </span>
        <span className="min-w-0 flex-1">
          <span className="eyebrow block text-muted-foreground">Unit {number} · {unit.done} of {unit.total} done</span>
          <span className="block font-display text-2xl leading-[0.95] text-heading">{unit.title}</span>
          <span className="mt-1 block text-sm text-muted-foreground">{unit.summary}</span>
          <Meter value={unit.done} max={unit.total} label={`${unit.title} progress`} className="mt-3" />
        </span>
        <ChevronDown aria-hidden className="mt-3 size-5 shrink-0 text-muted-foreground transition-transform group-open:rotate-180" />
      </summary>
      <div className="flex flex-col gap-4 px-5 pb-5 sm:px-6 sm:pb-6">
      {videos.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="eyebrow text-primary">Foundations</p>
          <ol className="grid gap-2 sm:grid-cols-2">
            {videos.map((s) => <StepTile key={s.key} step={s} />)}
          </ol>
        </div>
      )}
      {lessons.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="eyebrow text-primary">Lessons</p>
          <ol className="flex flex-col gap-2">
            {lessons.map((s) => <StepTile key={s.key} step={s} wide />)}
          </ol>
        </div>
      )}
      {unit.check > 0 && (
        <button
          onClick={onCheck}
          disabled={checking}
          className="flex min-h-14 items-center gap-3 rounded-full border-2 border-dashed border-border px-5 text-left hover:border-primary disabled:opacity-50"
        >
          <ClipboardCheck aria-hidden className="size-6 shrink-0 text-primary" />
          <span className="flex-1">
            <span className="block font-semibold text-heading">{checking ? "Starting…" : "Unit check"}</span>
            <span className="block text-xs text-muted-foreground">{unit.check} mixed questions across this unit, to lock it in</span>
          </span>
          <ArrowRight aria-hidden className="size-5" />
        </button>
      )}
      </div>
    </details>
  );
}

function StepTile({ step, wide = false }: { step: Step; wide?: boolean }) {
  return (
    <li>
      <a href={step.href} className={`flex min-h-14 items-center gap-3 rounded-[var(--radius-md)] border-2 border-hairline bg-background/40 px-4 py-2 hover:border-primary ${wide ? "" : "h-full"}`}>
        <StatusIcon status={step.status} />
        <span className="min-w-0 flex-1">
          <span className="block font-semibold leading-tight text-heading">{step.title}</span>
          <span className="block text-xs text-muted-foreground">
            {step.kind === "video"
              ? `Video · ${minutes(step.seconds)}`
              : `${step.videos} videos${step.videosWatched ? ` (${step.videosWatched} watched)` : ""} · lesson · practice${step.status === "doing" ? " · in progress" : ""}`}
          </span>
        </span>
        {step.kind === "lesson" ? <Mastery level={step.level} className="h-4" /> : <PlayCircle aria-hidden className="size-5 shrink-0 text-muted-foreground" />}
      </a>
    </li>
  );
}
