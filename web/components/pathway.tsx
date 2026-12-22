"use client";

// A learner pathway (one pupil, one class, one subject): progress by mastery, the next steps,
// and every step on the route with what to do next and where to learn it (in class or
// anywhere). Shared by the pupil's, the parent's and the teacher's views. No marks, no ranks,
// no comparison with other pupils. "Later" never locks a step.

import type { ReactNode } from "react";
import { useLocale, useT } from "@/components/i18n-provider";
import { Note, StandardName, day } from "@/components/rasikh";
import { Surface } from "@/components/ui/primitives";
import { hhmm } from "@/lib/continuity";
import type { Pathway, Skills, Step, StepStatus } from "@/lib/pathways";
import { PATHWAY_SUBJECTS } from "@/lib/pathways";

const STATUS_TONE: Record<StepStatus, string> = {
  secure: "border-primary bg-primary/10",
  slipping: "border-primary border-dashed",
  working: "border-heading",
  ready: "border-hairline",
  later: "border-hairline opacity-70",
  skipped: "border-hairline opacity-50",
};

export function SubjectPicker({ value, onChange }: { value: string; onChange: (s: string) => void }) {
  const t = useT();
  return (
    <label className="flex w-fit items-center gap-2">
      <span>{t("pathways.subject")}</span>
      <select className="min-h-11 rounded-sm border border-border bg-surface-1 px-3" value={value} onChange={(e) => onChange(e.target.value)}>
        {PATHWAY_SUBJECTS.map((s) => <option key={s} value={s}>{t(`b7.subjects.${s}`)}</option>)}
      </select>
    </label>
  );
}

type Join = (meetingId: string) => void;

function StepCard({ p, step, actions, onJoin }: { p: Pathway; step: Step; actions?: (s: Step) => ReactNode; onJoin?: Join }) {
  const t = useT();
  const locale = useLocale();
  const m = step.mastery;
  return (
    <li className={`rounded-[var(--radius-md)] border-2 p-4 ${STATUS_TONE[step.status]}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <StandardName labels={p.labels} id={step.standard_id} />
        <span className="text-sm font-semibold">{t(`pathways.status.${step.status}`)}</span>
      </div>
      {step.catch_up_for && <p className="mt-1 text-sm text-muted-foreground">{t("pathways.catchUp")}</p>}
      {step.pinned && <p className="mt-1 text-sm font-semibold">{t("pathways.pinned")}</p>}
      <p className="mt-2">{locale === "ar" ? step.activity_ar : step.activity_en}</p>
      {step.status === "later" && step.waiting_on.length > 0 && (
        <p className="mt-1 text-sm text-muted-foreground">{t("pathways.waitingOn", { n: step.waiting_on.length })}</p>
      )}
      <p className="mt-2 text-sm text-muted-foreground">
        {t("pathways.evidence", { checked: m.reported_results, practice: m.practice_results })}
        {m.teacher_confirmed && ` · ${t("pathways.confirmed")}`}
        {m.last_evidence_at && ` · ${t("pathways.lastSeen", { date: day(m.last_evidence_at, locale) })}`}
      </p>
      {step.materials && step.materials.length > 0 && (
        <ul className="mt-2 flex flex-col gap-1 text-sm">
          {step.materials.map((mat, i) => (
            <li key={`${mat.kind}-${mat.plan_id ?? i}`}>
              <span className="font-medium">{t(mat.mode === "in_class" ? "pathways.mode.inClass" : "pathways.mode.anywhere")}</span>
              {": "}
              {mat.kind === "lesson" ? (mat.title ?? t("pathways.lesson")) : t("pathways.adaptivePractice")}
              {mat.planned_for && ` · ${day(mat.planned_for, locale)}`}
              {(mat.live ?? []).map((lv) => (
                <span key={lv.meeting_id} className="ms-2 inline-flex flex-wrap items-center gap-2">
                  <span className="font-semibold">{t("pathways.liveAt", { time: hhmm(lv.starts_at, locale) })}</span>
                  {onJoin && (
                    <button type="button" className="target underline" onClick={() => onJoin(lv.meeting_id)}>
                      {t("pathways.joinLive")}
                    </button>
                  )}
                </span>
              ))}
            </li>
          ))}
        </ul>
      )}
      {actions?.(step)}
    </li>
  );
}

/** `onJoin` is passed only on the pupil's own view: pupils join a live lesson through B8. */
export function PathwayView({ p, actions, onJoin }: { p: Pathway; actions?: (s: Step) => ReactNode; onJoin?: Join }) {
  const t = useT();
  const locale = useLocale();
  const next = p.steps.filter((s) => p.next_steps.includes(s.standard_id));
  const pct = p.progress.on_route ? Math.round((100 * p.progress.secure) / p.progress.on_route) : 0;
  return (
    <div className="flex flex-col gap-6">
      <Surface className="p-5">
        <h2 className="text-xl font-semibold text-heading">{t("pathways.progress", { secure: p.progress.secure, total: p.progress.on_route })}</h2>
        <div className="mt-3 h-3 w-full overflow-hidden rounded-full bg-surface-1" role="progressbar" aria-label={t("pathways.progress", { secure: p.progress.secure, total: p.progress.on_route })} aria-valuemin={0} aria-valuemax={p.progress.on_route} aria-valuenow={p.progress.secure}>
          <div className="h-full bg-primary" style={{ width: `${pct}%` }} />
        </div>
        <p className="mt-2 text-sm text-muted-foreground">{t("pathways.live", { time: new Date(p.as_of).toLocaleTimeString(locale === "ar" ? "ar-QA" : "en-GB", { timeStyle: "short" }) })}</p>
      </Surface>
      <section className="flex flex-col gap-3">
        <h2 className="text-xl font-semibold text-heading">{t("pathways.nextSteps")}</h2>
        {next.length === 0 ? <p className="text-muted-foreground">{t("pathways.allSecure")}</p> : (
          <ol className="flex flex-col gap-3">{next.map((s) => <StepCard key={s.standard_id} p={p} step={s} actions={actions} onJoin={onJoin} />)}</ol>
        )}
      </section>
      <section className="flex flex-col gap-3">
        <h2 className="text-xl font-semibold text-heading">{t("pathways.route")}</h2>
        <ol className="flex flex-col gap-3">{p.steps.map((s) => <StepCard key={`${s.standard_id}-${s.catch_up_for ?? ""}`} p={p} step={s} actions={actions} onJoin={onJoin} />)}</ol>
      </section>
      <Note>{t("pathways.rule", { percent: p.rules.secure_percent, n: p.rules.min_reported_results })}</Note>
      {p.framework.provenance !== "official" && <Note tone="warn">{t("pathways.placeholder")}</Note>}
    </div>
  );
}

export function SkillsView({ s }: { s: Skills }) {
  const t = useT();
  const locale = useLocale();
  const subjects = Object.entries(s.subjects);
  return (
    <Surface className="p-5">
      <h2 className="text-xl font-semibold text-heading">{t("pathways.skills.title")}</h2>
      {subjects.length === 0 ? <p className="mt-2 text-muted-foreground">{t("pathways.skills.none")}</p> : (
        <div className="mt-3 flex flex-col gap-4">
          {subjects.map(([subject, skills]) => (
            <div key={subject}>
              <h3 className="font-medium">{t(`b7.subjects.${subject}`)}</h3>
              <ul className="mt-1 flex flex-col gap-1">
                {skills.map((k) => (
                  <li key={k.standard_id}>
                    <StandardName labels={s.labels} id={k.standard_id} />
                    <span className="text-sm text-muted-foreground">
                      {" · "}{k.evidence.map((e) => t(`pathways.skills.source.${e}`)).join(", ")}
                      {k.last_shown_on && ` · ${day(k.last_shown_on, locale)}`}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
      <p className="mt-3 text-sm text-muted-foreground">{t("pathways.skills.note")}</p>
    </Surface>
  );
}
