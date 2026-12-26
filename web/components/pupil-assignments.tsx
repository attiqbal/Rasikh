"use client";

// A pupil's assignments for one class (Rasikh B3): what is set, a typed answer saved as a draft
// and handed in, feedback with next steps to act on (points show only after the next steps are
// answered, where the school chose that), and their own knowledge map: states, never numbers,
// never compared with anyone. Answers come by pen (B12's ink canvas, read on the device and
// confirmed by the pupil, never marked by it), keyboard or voice, as the teacher allows.

import { useCallback, useEffect, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { TaskHints } from "@/components/ai-pupil";
import { Btn, Surface } from "@/components/ui/primitives";
import { InkAnswer, type InkAnswerValue } from "@/components/ui/ink-answer";
import { useInkDraft } from "@/components/ui/ink-canvas";
import { INK_CONTENT_TYPE, newInkDocument, serialiseInk, visibleStrokes } from "@/lib/ink";
import { useLocale, useT } from "@/components/i18n-provider";
import { StandardName, when } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { b3Api, type Feedback, type KnowledgeMap, type MyAssignment } from "@/lib/assignments";
import { OpenFile, TeacherMedia } from "@/components/handed-in";
import { Criteria } from "@/components/rubrics";
import { OwnMarks } from "@/components/own-marks";
import { camel, type Labels } from "@/lib/rasikh";

export function PupilAssignments({ classId }: { classId: string }) {
  const t = useT();
  const [list, setList] = useState<MyAssignment[] | null>(null);
  const [map, setMap] = useState<KnowledgeMap | null>(null);
  const [labels, setLabels] = useState<Labels>({});
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [items, m] = await Promise.all([b3Api.mine(classId), b3Api.myMap(classId).catch(() => null)]);
      setList(items);
      setMap(m);
      const ids = [...items.flatMap((a) => a.standard_ids), ...(m?.standards.map((s) => s.standard_id) ?? [])];
      if (ids.length) setLabels(await b3Api.labels(ids));
    } catch { setError(t("b3.loadFailed")); }
  }, [classId, t]);
  useEffect(() => { void load(); }, [load]);

  return (
    <>
      <Surface className="p-5">
        <h3 className="mb-3 font-semibold text-heading">{t("b3.pupil.title")}</h3>
        <ErrorNote message={error} />
        {!list ? <p className="text-muted-foreground">{t("common.loading")}</p> : list.length === 0 ? (
          <p className="text-muted-foreground">{t("b3.pupil.none")}</p>
        ) : (
          <ul className="flex flex-col gap-4">
            {list.map((a) => <Task key={a.id} task={a} labels={labels} onChange={load} />)}
          </ul>
        )}
      </Surface>
      <OwnMarks classId={classId} />
      {map && <KnowledgeMapCard map={map} labels={labels} />}
    </>
  );
}

export function KnowledgeMapCard({ map, labels, title }: { map: KnowledgeMap; labels: Labels; title?: string }) {
  const t = useT();
  if (map.standards.length === 0) return null;
  return (
    <Surface className="p-5">
      <h3 className="mb-1 font-semibold text-heading">{title ?? t("b3.map.title")}</h3>
      <p className="mb-3 text-sm text-muted-foreground">{t("b3.map.secure", { n: map.secure })}</p>
      <ul className="flex flex-col gap-2">
        {map.standards.map((s) => (
          <li key={s.standard_id} className="flex flex-wrap items-center justify-between gap-2">
            <StandardName labels={labels} id={s.standard_id} />
            <span className="rounded-full border border-border px-3 py-1 text-sm">{t(`b3.map.state.${camel(s.state)}`)}</span>
          </li>
        ))}
      </ul>
    </Surface>
  );
}

/** A parent's view of their child's map: nothing is shown where the school keeps it to itself. */
export function ChildKnowledgeMap({ classId, pupil }: { classId: string; pupil: string }) {
  const t = useT();
  const [state, setState] = useState<{ map: KnowledgeMap; labels: Labels } | null>(null);
  useEffect(() => {
    void (async () => {
      try {
        const map = await b3Api.childMap(classId, pupil);
        setState({ map, labels: map.standards.length ? await b3Api.labels(map.standards.map((s) => s.standard_id)) : {} });
      } catch { setState(null); }
    })();
  }, [classId, pupil]);
  return state && <KnowledgeMapCard map={state.map} labels={state.labels} title={t("b3.map.childTitle")} />;
}

function Task({ task, labels, onChange }: { task: MyAssignment; labels: Labels; onChange: () => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const lang = locale === "en" ? "en" : "ar";
  const [ink, setInk] = useInkDraft(`b3.${task.id}`, () => newInkDocument({
    id: crypto.randomUUID(), width: 1000, height: 1400, dir: lang === "ar" ? "rtl" : "ltr", lang,
    background: lang === "ar" ? "arabicLines" : "lines" }));
  const [answer, setAnswer] = useState<Omit<InkAnswerValue, "ink">>({ text: task.submission?.text ?? "", transcript: null });
  const value: InkAnswerValue = { ...answer, ink };
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<Feedback[] | null>(null);
  const handedIn = task.submission?.status === "submitted" || task.submission?.status === "returned";
  // After feedback the pupil can improve the work and hand it in again: a second round.
  const [again, setAgain] = useState(false);
  // The answer area (a page to write on, files, hints) opens when the pupil starts. Shown for
  // every open task at once it made the home page many screens long before the first one.
  const [working, setWorking] = useState(false);
  const only = task.required_input;
  const inputs = {
    ink: task.response_types.includes("ink") && (!only || only === "ink"),
    keyboard: task.response_types.includes("text") && (!only || only === "text"),
    voice: task.response_types.includes("text") && (!only || only === "text"),
  };
  const canAnswer = inputs.ink || inputs.keyboard;

  async function save() {
    if (inputs.ink && visibleStrokes(ink).length > 0) {
      await b3Api.saveInk(task.id, serialiseInk(ink), INK_CONTENT_TYPE, {
        confirmedText: answer.transcript?.text, replaces: task.submission?.ink_ids.at(-1) });
    }
    if (inputs.keyboard || answer.transcript) await b3Api.saveDraft(task.id, answer.text);
  }

  const loadFeedback = useCallback(() => b3Api.myFeedback(task.id).then(setFeedback, () => setFeedback([])), [task.id]);
  useEffect(() => { if (handedIn) void loadFeedback(); }, [handedIn, loadFeedback]);

  async function act(fn: () => Promise<unknown>, ok: string) {
    setError(null);
    setNote(null);
    try { await fn(); setNote(ok); await onChange(); }
    catch (e) { setError(e instanceof ApiError ? String(e.message) : t("b3.saveFailed")); }
  }

  return (
    <li className="flex flex-col gap-2 border-b border-border pb-4 last:border-0">
      <p>
        <span className="font-semibold text-heading">{task.title}</span>{" "}
        <span className="text-sm text-muted-foreground">
          {t(`b3.kind.${task.kind}`)} · {t("b3.work.due", { when: when(task.due_at, locale) })} · {t("b3.pupil.minutes", { n: task.estimated_minutes })}
        </span>
      </p>
      <p className="whitespace-pre-wrap">{task.instructions}</p>
      <ul className="flex flex-col gap-1 text-sm">
        {task.standard_ids.map((s) => <li key={s}><StandardName labels={labels} id={s} /></li>)}
      </ul>
      {task.criteria && <Criteria criteria={task.criteria} levels={feedback?.at(-1)?.levels ?? null} />}
      {task.required_input && <p className="text-sm text-muted-foreground">{t("b3.pupil.required", { input: t(`b3.input.${task.required_input}`) })}</p>}
      <ErrorNote message={error} />
      {note && !(handedIn && !again && note === t("b3.pupil.handedIn")) && <p role="status" className="text-sm">{note}</p>}
      {handedIn && !again ? (
        <>
          <p className="text-sm text-muted-foreground">{task.submission?.late ? t("b3.pupil.handedInLate") : t("b3.pupil.handedIn")}</p>
          {feedback?.map((f) => <FeedbackView key={f.id} feedback={f} onAnswered={loadFeedback} />)}
          {task.submission?.status === "returned" && task.accepting && <Btn tone="outline" className="self-start" onClick={() => setAgain(true)}>{t("handed.again")}</Btn>}
        </>
      ) : !task.accepting ? (
        <p className="text-sm text-muted-foreground">{t("b3.pupil.closed")}</p>
      ) : !working && !again ? (
        <Btn className="self-start" onClick={() => setWorking(true)}>
          {task.submission || visibleStrokes(ink).length > 0 ? t("b3.pupil.carryOn") : t("b3.pupil.begin")}
        </Btn>
      ) : (
        <>
          {canAnswer && (
            <InkAnswer label={t("b3.pupil.answer")} value={value} lang={lang} inputs={inputs}
              onChange={(v) => { setInk(v.ink); setAnswer({ text: v.text, transcript: v.transcript }); }} />
          )}
          {task.response_types.includes("file") && (!only || only === "file") && (
            <label className="block">
              <span className="mb-1.5 block text-sm font-medium text-heading">{t("b3.pupil.addFile")}</span>
              <input type="file" accept="image/jpeg,image/png,image/heic,application/pdf,.docx"
                className="block min-h-11 text-sm"
                onChange={(e) => { const f = e.target.files?.[0]; if (f) void act(() => b3Api.attachFile(task.id, f), t("b3.pupil.fileAdded")); e.target.value = ""; }} />
              {(task.submission?.file_ids.length ?? 0) > 0 && (
                <span className="mt-1 block text-sm text-muted-foreground">{t("b3.pupil.files", { n: task.submission?.file_ids.length ?? 0 })}</span>
              )}
            </label>
          )}
          {task.submission && task.submission.file_ids.length > 0 && (
            <ul className="flex flex-wrap gap-3">
              {task.submission.file_ids.map((f, i) => (
                <li key={f} className="flex items-center gap-2">
                  <OpenFile assignmentId={task.id} pupil={task.submission!.pupil_id} file={f} n={i + 1} />
                  <button type="button" className="min-h-11 text-sm underline" aria-label={t("handed.removeFile", { n: i + 1 })} onClick={() => act(() => b3Api.removeFile(task.id, f), t("handed.removed"))}>{t("handed.remove")}</button>
                </li>
              ))}
            </ul>
          )}
          <TaskHints taskId={task.id} />
          {task.late_now && <p className="text-sm text-muted-foreground">{t("b3.pupil.lateNow")}</p>}
          <span className="flex flex-wrap gap-2">
            {canAnswer && <Btn tone="outline" onClick={() => act(save, t("b3.pupil.saved"))}>{t("b3.pupil.save")}</Btn>}
            <Btn onClick={() => act(async () => { await save(); await b3Api.submit(task.id); setAgain(false); }, t("b3.pupil.submitted"))}>
              {t("b3.pupil.handIn")}
            </Btn>
            {!again && <button type="button" className="min-h-11 px-2 text-sm underline" onClick={() => setWorking(false)}>{t("b3.pupil.putAway")}</button>}
          </span>
        </>
      )}
    </li>
  );
}

function FeedbackView({ feedback, onAnswered }: { feedback: Feedback; onAnswered: () => Promise<unknown> }) {
  const t = useT();
  const [drafts, setDrafts] = useState<Record<number, string>>({});
  const [error, setError] = useState<string | null>(null);

  async function answer(step: number) {
    setError(null);
    try { await b3Api.respond(feedback.id, step, drafts[step] ?? ""); await onAnswered(); }
    catch (e) { setError(e instanceof ApiError ? String(e.message) : t("b3.saveFailed")); }
  }

  return (
    <div className="flex flex-col gap-2 rounded-md border border-border p-3">
      <p className="font-medium text-heading">{t("b3.pupil.feedback")}</p>
      {feedback.comment && <p className="whitespace-pre-wrap">{feedback.comment}</p>}
      <TeacherMedia feedback={feedback} />
      <ol className="ms-5 flex list-decimal flex-col gap-2">
        {feedback.next_steps.map((s) => (
          <li key={s.step}>
            <p>{s.text}</p>
            {s.response ? <p className="text-sm text-muted-foreground">{t("b3.feedback.answer", { text: s.response })}</p> : (
              <span className="mt-1 flex flex-wrap gap-2">
                <input aria-label={t("b3.pupil.stepAnswer", { n: s.step + 1 })} value={drafts[s.step] ?? ""} maxLength={2000}
                  onChange={(e) => setDrafts({ ...drafts, [s.step]: e.target.value })}
                  className="min-h-11 flex-1 rounded-sm border border-border bg-background px-3" />
                <Btn tone="outline" disabled={!(drafts[s.step] ?? "").trim()} onClick={() => answer(s.step)}>{t("b3.pupil.send")}</Btn>
              </span>
            )}
          </li>
        ))}
      </ol>
      <ErrorNote message={error} />
      {feedback.points_hidden ? <p className="text-sm text-muted-foreground">{t("b3.pupil.pointsAfterSteps")}</p>
        : feedback.points !== null && feedback.max_points ? <p className="text-sm" dir="ltr">{feedback.points}/{feedback.max_points}</p> : null}
    </div>
  );
}
