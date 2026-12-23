"use client";

// The teacher copilot (Rasikh 2031 B9, design rule 6): ask for a draft lesson plan, task at
// three levels or family message; edit it and keep it, or throw it away. A set of drafts (a job)
// runs only after the teacher has seen its steps and signed off. Nothing reaches pupils or
// families from here: the teacher copies what they keep into a lesson, a task or a message.
// Below, what pupils asked the AI in this class, for the teacher to read (design rule 7).

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Card, ErrorNote } from "@/components/ui";
import { Btn, LiveStatus, Segmented } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { when } from "@/components/rasikh";
import { SubjectPicker, useSubject } from "@/components/subject-picker";
import { ApiError } from "@/lib/api";
import {
  camelKey, copilotApi, DRAFT_KINDS, JOB_TEMPLATES,
  type Draft, type DraftKind, type Job, type JobTemplate, type PupilQuestion, type TutorLog,
} from "@/lib/ai";

const REASONS = new Set(["not_available", "no_provider", "sensitive_notes", "daily_cap", "not_permitted", "school_off",
  "class_restricted", "under_min_grade"]);

/** A refused or failed draft's reason, in words. */
export function draftReasonKey(reason: string | null): string {
  return reason && REASONS.has(reason) ? `b9.copilot.why.${camelKey(reason)}` : "b9.copilot.why.other";
}

export function CopilotPanel({ classId, names }: { classId: string; names: Map<string, string> }) {
  const t = useT();
  const locale = useLocale();
  const [drafts, setDrafts] = useState<Draft[] | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const load = useCallback(() => {
    copilotApi.drafts(classId).then(setDrafts, () => setError(t("rasikh.loadFailed")));
    copilotApi.jobs(classId).then(setJobs, () => setJobs([]));
  }, [classId, t]);
  useEffect(load, [load]);

  async function act(fn: () => Promise<unknown>, ok: string) {
    setError(null);
    try { await fn(); setStatus(ok); load(); }
    catch (e) { setError(e instanceof ApiError && e.status === 422 ? e.message : t("rasikh.saveFailed")); }
  }

  const proposed = jobs.filter((j) => j.status === "proposed");
  return (
    <div className="flex flex-col gap-8">
      <section aria-labelledby="copilot-ask" className="flex flex-col gap-3">
        <h2 id="copilot-ask" className="text-2xl font-semibold text-heading">{t("b9.copilot.title")}</h2>
        <p className="text-sm text-muted-foreground">{t("b9.copilot.intro")}</p>
        <ErrorNote message={error} />
        <LiveStatus>{status}</LiveStatus>
        <AskForm locale={locale} onDraft={(kind, brief) => act(() => copilotApi.requestDraft(classId, kind, brief), t("b9.copilot.drafted"))}
          onJob={(tpl, brief) => act(() => copilotApi.proposeJob(classId, tpl, brief), t("b9.copilot.proposed"))} />
      </section>

      {proposed.length > 0 && (
        <section aria-labelledby="copilot-jobs" className="flex flex-col gap-3">
          <h2 id="copilot-jobs" className="text-xl font-semibold text-heading">{t("b9.copilot.jobsTitle")}</h2>
          {proposed.map((j) => (
            <Card key={j.id}>
              <p className="font-semibold text-heading">{t(`b9.copilot.template.${camelKey(j.template)}`)}</p>
              <p className="text-sm text-muted-foreground">{t("b9.copilot.jobSteps")}</p>
              <ol className="my-2 list-decimal ps-6 text-sm">
                {j.steps.map((s, i) => <li key={i}>{t(`b9.copilot.kind.${camelKey(s.kind)}`)}</li>)}
              </ol>
              <div className="flex flex-wrap gap-2">
                <Btn onClick={() => act(() => copilotApi.signOff(j.id), t("b9.copilot.signedOff"))}>{t("b9.copilot.signOff")}</Btn>
                <Btn tone="outline" onClick={() => act(() => copilotApi.cancel(j.id), t("b9.copilot.cancelled"))}>{t("b9.copilot.cancel")}</Btn>
              </div>
            </Card>
          ))}
        </section>
      )}

      <section aria-labelledby="copilot-drafts" className="flex flex-col gap-3">
        <h2 id="copilot-drafts" className="text-xl font-semibold text-heading">{t("b9.copilot.draftsTitle")}</h2>
        {!drafts ? <p className="text-muted-foreground">{t("common.loading")}</p>
          : drafts.length === 0 ? <p className="text-muted-foreground">{t("b9.copilot.noDrafts")}</p>
            : drafts.map((d) => (
              <DraftCard key={d.id} d={d} locale={locale}
                onUse={(text) => act(() => copilotApi.use(d.id, text), t("b9.copilot.kept"))}
                onDiscard={() => act(() => copilotApi.discard(d.id), t("b9.copilot.discarded"))} />
            ))}
      </section>

      <PupilAiLog classId={classId} names={names} />
    </div>
  );
}

type Brief = { language: "ar" | "en"; subject: string; standard_ids: string[]; notes: string };

function AskForm({ locale, onDraft, onJob }: {
  locale: string;
  onDraft: (k: DraftKind, b: Brief) => Promise<void>;
  onJob: (tpl: JobTemplate, b: Brief) => Promise<void>;
}) {
  const t = useT();
  const [mode, setMode] = useState<"one" | "set">("one");
  const [kind, setKind] = useState<DraftKind>("lesson_plan");
  const [tpl, setTpl] = useState<JobTemplate>("lesson_and_task");
  const [language, setLanguage] = useState<"ar" | "en">(locale === "en" ? "en" : "ar");
  const [subject, setSubject] = useSubject();
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    const brief = { language, subject, standard_ids: [], notes };
    try { await (mode === "one" ? onDraft(kind, brief) : onJob(tpl, brief)); setNotes(""); }
    finally { setBusy(false); }
  }

  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <Segmented label={t("b9.copilot.mode")} value={mode}
          options={[{ value: "one", label: t("b9.copilot.one") }, { value: "set", label: t("b9.copilot.set") }]}
          onChange={setMode} />
        <div className="flex flex-wrap items-end gap-4">
          {mode === "one" ? (
            <label className="flex flex-col gap-1.5">
              <span className="text-sm font-medium text-heading">{t("b9.copilot.what")}</span>
              <select className="min-h-11 rounded-sm border border-border bg-surface-1 px-3" value={kind} onChange={(e) => setKind(e.target.value as DraftKind)}>
                {DRAFT_KINDS.map((k) => <option key={k} value={k}>{t(`b9.copilot.kind.${camelKey(k)}`)}</option>)}
              </select>
            </label>
          ) : (
            <label className="flex flex-col gap-1.5">
              <span className="text-sm font-medium text-heading">{t("b9.copilot.what")}</span>
              <select className="min-h-11 rounded-sm border border-border bg-surface-1 px-3" value={tpl} onChange={(e) => setTpl(e.target.value as JobTemplate)}>
                {JOB_TEMPLATES.map((k) => <option key={k} value={k}>{t(`b9.copilot.template.${camelKey(k)}`)}</option>)}
              </select>
            </label>
          )}
          <SubjectPicker value={subject} onChange={setSubject} />
          <Segmented label={t("b9.copilot.language")} value={language}
            options={[{ value: "ar", label: t("b9.copilot.arabic") }, { value: "en", label: t("b9.copilot.english") }]}
            onChange={setLanguage} />
        </div>
        <label className="flex flex-col gap-1.5">
          <span className="text-sm font-medium text-heading">{t("b9.copilot.notes")}</span>
          <textarea rows={3} maxLength={2000} value={notes} onChange={(e) => setNotes(e.target.value)}
            className="rounded-sm border border-border bg-background p-3" />
          <span className="text-xs text-muted-foreground">{t("b9.copilot.notesHint")}</span>
        </label>
        <Btn type="submit" disabled={busy} className="w-fit">
          {t(mode === "one" ? "b9.copilot.askDraft" : "b9.copilot.planSet")}
        </Btn>
      </form>
    </Card>
  );
}

function DraftCard({ d, locale, onUse, onDiscard }: { d: Draft; locale: string; onUse: (text: string) => Promise<void>; onDiscard: () => Promise<void> }) {
  const t = useT();
  const [text, setText] = useState(d.final_text ?? d.draft_text ?? "");
  const open = d.status === "draft" || d.status === "used";
  return (
    <Card>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="font-semibold text-heading">{t(`b9.copilot.kind.${camelKey(d.kind)}`)}</p>
        <p className="text-sm text-muted-foreground">
          {t(`b9.copilot.status.${d.status}`)} · {when(d.requested_at, locale)}
        </p>
      </div>
      {(d.status === "refused" || d.status === "failed") && (
        <p className="mt-2 text-sm">{t(draftReasonKey(d.reason))}</p>
      )}
      {open && (
        <>
          {d.notice && <p className="mt-2 text-xs text-muted-foreground">{d.notice}</p>}
          {d.kind === "parent_message" && d.draft?.praise_note !== undefined && (
            <p className="mt-2 text-sm">
              {d.draft.praise_unsure ? t("b9.copilot.praiseUnsure")
                : d.draft.praise_note ? <>{t("b9.copilot.praiseFrom")} <q dir="auto">{d.draft.praise_note}</q></>
                : t("b9.copilot.praiseNone")}
            </p>
          )}
          <label className="mt-3 flex flex-col gap-1.5">
            <span className="sr-only">{t("b9.copilot.editLabel")}</span>
            <textarea dir={d.language === "ar" ? "rtl" : "ltr"} rows={10} value={text} onChange={(e) => setText(e.target.value)}
              className="rounded-sm border border-border bg-background p-3" />
          </label>
          {d.status === "used" && d.edit_share !== null && (
            <p className="mt-1 text-xs text-muted-foreground">{t("b9.copilot.edited", { share: Math.round(d.edit_share * 100) })}</p>
          )}
          <div className="mt-3 flex flex-wrap gap-2">
            <Btn onClick={() => void onUse(text)} disabled={!text.trim()}>{t(d.status === "used" ? "b9.copilot.keepAgain" : "b9.copilot.keep")}</Btn>
            {d.status === "draft" && <Btn tone="outline" onClick={() => void onDiscard()}>{t("b9.copilot.discard")}</Btn>}
            <Btn tone="outline" onClick={() => void navigator.clipboard?.writeText(text)}>{t("b9.copilot.copy")}</Btn>
          </div>
        </>
      )}
    </Card>
  );
}

// ---- what pupils asked the AI in this class --------------------------------------------------

function PupilAiLog({ classId, names }: { classId: string; names: Map<string, string> }) {
  const t = useT();
  const locale = useLocale();
  const [log, setLog] = useState<TutorLog | null>(null);
  const [questions, setQuestions] = useState<PupilQuestion[] | null>(null);
  useEffect(() => {
    copilotApi.tutorLog(classId).then(setLog, () => setLog(null));
    copilotApi.lessonQuestions(classId).then(setQuestions, () => setQuestions(null));
  }, [classId]);
  const name = (p: string) => names.get(p) ?? t("b9.ew.aPupil");
  return (
    <section aria-labelledby="pupil-ai" className="flex flex-col gap-3">
      <h2 id="pupil-ai" className="text-xl font-semibold text-heading">{t("b9.log.title")}</h2>
      <p className="text-sm text-muted-foreground">{t("b9.log.intro")}</p>
      {log && (
        <Card>
          <h3 className="mb-2 font-semibold text-heading">{t("b9.log.hints")}</h3>
          <p className="text-sm">{t("b9.log.levels", { l1: log.pupils_by_top_level["1"] ?? 0, l2: log.pupils_by_top_level["2"] ?? 0, l3: log.pupils_by_top_level["3"] ?? 0 })}</p>
          {log.safety > 0 && <p className="mt-1 text-sm">{t("b9.log.safety", { n: log.safety })}</p>}
          {log.sessions.length === 0 ? <p className="mt-2 text-sm text-muted-foreground">{t("b9.log.noHints")}</p> : (
            <ul className="mt-3 flex flex-col gap-3">
              {log.sessions.slice(0, 30).map((s) => (
                <li key={`${s.assignment_id}-${s.pupil_id}`}>
                  <details>
                    <summary className="cursor-pointer">{t("b9.log.session", { name: name(s.pupil_id), level: s.top_level, at: when(s.last_at, locale) })}</summary>
                    <ol className="mt-2 flex flex-col gap-2 ps-4 text-sm">
                      {s.turns.map((h) => (
                        <li key={h.id}>
                          <span className="font-medium">{t("b9.log.level", { level: h.level })}</span>{" "}
                          {h.note && <span className="text-muted-foreground">“{h.note}” </span>}
                          <span>{h.hint}</span>
                        </li>
                      ))}
                    </ol>
                  </details>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}
      {questions && (
        <Card>
          <h3 className="mb-2 font-semibold text-heading">{t("b9.log.questions")}</h3>
          {questions.length === 0 ? <p className="text-sm text-muted-foreground">{t("b9.log.noQuestions")}</p> : (
            <ul className="flex flex-col gap-3 text-sm">
              {questions.slice(0, 50).map((q) => (
                <li key={q.id}>
                  <p><span className="font-medium">{name(q.pupil_id)}</span>: {q.question}</p>
                  <p className="text-muted-foreground">{q.outcome === "served" ? q.answer : t("b9.log.notAnswered")}</p>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}
    </section>
  );
}
