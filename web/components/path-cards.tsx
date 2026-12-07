"use client";

import { ArrowRight, BookOpen, Check, ChevronDown, ClipboardCheck, PlayCircle } from "lucide-react";
import type { Video } from "@/lib/api";
import type { Step, UnitView } from "@/lib/learning-path";
import { Mastery, Meter, StatusIcon } from "@/components/learn-tracker";
import { minutes } from "@/components/video";
import { useT } from "@/components/i18n-provider";

// Cards shared by the Learn hub (concept units) and the Mock hub (the exam guide).

export function ContinueCard({ step, unit, label }: { step: Step; unit?: UnitView; label?: string }) {
  const started = step.status === "doing";
  const t = useT();
  return (
    <a href={step.href} className="group flex flex-col gap-3 rounded-[var(--radius-lg)] bg-primary p-6 text-primary-foreground sm:flex-row sm:items-center">
      <span aria-hidden className="grid size-14 shrink-0 place-items-center rounded-full bg-primary-foreground text-primary">
        {step.kind === "video" ? <PlayCircle className="size-7" /> : <BookOpen className="size-7" />}
      </span>
      <span className="flex-1">
        <span className="block text-xs font-bold uppercase tracking-wide">{started ? t("path.continue") : (label ?? t("path.upNext"))}{unit ? ` · ${unit.title}` : ""}</span>
        <span className="block font-display text-3xl leading-[0.95]">{step.title}</span>
        <span className="mt-1 block text-sm">{step.kind === "video" ? t("path.video", { time: minutes(step.seconds, t) }) : t(step.videos === 1 ? "path.lessonOne" : "path.lessonN", { n: step.videos })}</span>
      </span>
      <ArrowRight aria-hidden className="size-7 shrink-0 transition-transform group-hover:translate-x-1 rtl:group-hover:-translate-x-1" />
    </a>
  );
}

export function UnitCard({ unit, number, open, checking, onCheck }: { unit: UnitView; number: number; open: boolean; checking: boolean; onCheck: () => void }) {
  const videos = unit.steps.filter((s) => s.kind === "video");
  const t = useT();
  const lessons = unit.steps.filter((s) => s.kind === "lesson");
  const complete = unit.total > 0 && unit.done === unit.total;
  return (
    <details open={open} className={`group rounded-[var(--radius-lg)] bg-card [&_summary::-webkit-details-marker]:hidden ${open ? "ring-2 ring-primary/60" : ""}`}>
      <summary className="flex cursor-pointer list-none items-start gap-4 p-5 sm:p-6">
        <span aria-hidden className={`grid size-12 shrink-0 place-items-center rounded-full font-display text-lg ${complete ? "bg-success text-background" : "bg-muted text-heading"}`}>
          {complete ? <Check className="size-6" strokeWidth={3} /> : number}
        </span>
        <span className="min-w-0 flex-1">
          <span className="eyebrow block text-muted-foreground">{t("path.unit", { n: number, done: unit.done, total: unit.total })}</span>
          <span className="block font-display text-2xl leading-[0.95] text-heading">{unit.title}</span>
          <span className="mt-1 block text-sm text-muted-foreground">{unit.summary}</span>
          <Meter value={unit.done} max={unit.total} label={t("path.progress", { title: unit.title })} className="mt-3" />
        </span>
        <ChevronDown aria-hidden className="mt-3 size-5 shrink-0 text-muted-foreground transition-transform group-open:rotate-180" />
      </summary>
      <div className="flex flex-col gap-4 px-5 pb-5 sm:px-6 sm:pb-6">
      {videos.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="eyebrow text-primary">{unit.subject === "guide" ? t("path.videos") : t("path.foundations")}</p>
          <ol className="grid gap-2 sm:grid-cols-2">
            {videos.map((s) => <StepTile key={s.key} step={s} />)}
          </ol>
        </div>
      )}
      {lessons.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="eyebrow text-primary">{t("path.lessons")}</p>
          <ol className="flex flex-col gap-2">
            {lessons.map((s) => <StepTile key={s.key} step={s} wide />)}
          </ol>
        </div>
      )}
      {unit.check > 0 && (
        <button
          onClick={onCheck}
          disabled={checking}
          className="flex min-h-14 items-center gap-3 rounded-full border-2 border-dashed border-border px-5 text-start hover:border-primary disabled:opacity-50"
        >
          <ClipboardCheck aria-hidden className="size-6 shrink-0 text-primary" />
          <span className="flex-1">
            <span className="block font-semibold text-heading">{checking ? t("path.starting") : t("path.unitCheck")}</span>
            <span className="block text-xs text-muted-foreground">{t("path.checkBlurb", { n: unit.check })}</span>
          </span>
          <ArrowRight aria-hidden className="size-5" />
        </button>
      )}
      </div>
    </details>
  );
}

export function StepTile({ step, wide = false }: { step: Step; wide?: boolean }) {
  const t = useT();
  return (
    <li>
      <a href={step.href} className={`flex min-h-14 items-center gap-3 rounded-[var(--radius-md)] border-2 border-hairline bg-background/40 px-4 py-2 hover:border-primary ${wide ? "" : "h-full"}`}>
        <StatusIcon status={step.status} />
        <span className="min-w-0 flex-1">
          <span className="block font-semibold leading-tight text-heading">{step.title}</span>
          <span className="block text-xs text-muted-foreground">
            {step.kind === "video"
              ? t("path.video", { time: minutes(step.seconds, t) })
              : [
                  t(step.videos === 1 ? "path.videosOne" : "path.videosN", { n: step.videos }) + (step.videosWatched ? ` ${t("path.watched", { n: step.videosWatched })}` : ""),
                  t("path.lessonWord"),
                  t("path.practiceWord"),
                  ...(step.status === "doing" ? [t("path.inProgress")] : []),
                ].join(" · ")}
          </span>
        </span>
        {step.kind === "lesson" ? <Mastery level={step.level} className="h-4" /> : <PlayCircle aria-hidden className="size-5 shrink-0 text-muted-foreground" />}
      </a>
    </li>
  );
}

/** A folding shelf of library videos (trap shorts, app guides). */
export function VideoShelf({ name, blurb, videos, href }: { name: string; blurb: string; videos: Video[]; href: (label: string) => string }) {
  const t = useT();
  if (!videos.length) return null;
  return (
    <details className="group rounded-[var(--radius-lg)] bg-card [&_summary::-webkit-details-marker]:hidden">
      <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-3 px-5 py-3">
        <span>
          <span className="block font-semibold text-heading">{name} ({videos.length})</span>
          <span className="block text-sm text-muted-foreground">{blurb}</span>
        </span>
        <ArrowRight aria-hidden className="size-5 shrink-0 transition-transform group-open:rotate-90 rtl:group-open:-rotate-90" />
      </summary>
      <ul className="grid gap-1 px-3 pb-3 sm:grid-cols-2">
        {videos.map((v) => (
          <li key={v.label}>
            <a href={href(v.label)} className="flex min-h-11 items-center gap-3 rounded-full px-3 text-sm hover:bg-muted">
              <StatusIcon status={v.watched ? "done" : (v.seconds_watched ?? 0) > 0 ? "doing" : "todo"} className="size-4" />
              <span className="min-w-0 flex-1 truncate">{v.title}</span>
              <span className="text-xs text-muted-foreground">{minutes(v.seconds, t)}</span>
            </a>
          </li>
        ))}
      </ul>
    </details>
  );
}

/** A one-line door in the same look as a video shelf, for a page rather than a list of videos. */
export function LinkRow({ href, name, blurb }: { href: string; name: string; blurb: string }) {
  return (
    <a href={href} className="group flex min-h-14 items-center justify-between gap-3 rounded-[var(--radius-lg)] bg-card px-5 py-3 ring-2 ring-transparent hover:ring-primary">
      <span>
        <span className="block font-semibold text-heading">{name}</span>
        <span className="block text-sm text-muted-foreground">{blurb}</span>
      </span>
      <ArrowRight aria-hidden className="size-5 shrink-0 transition-transform group-hover:translate-x-1 rtl:group-hover:-translate-x-1" />
    </a>
  );
}
