"use client";

// A pupil's assignments for one class (Rasikh B3): what is set, a typed answer saved as a draft
// and handed in, feedback with next steps to act on (points show only after the next steps are
// answered, where the school chose that), and their own knowledge map: states, never numbers,
// never compared with anyone. Writing with a pen uses B12's ink canvas when it lands.

import { useCallback, useEffect, useState } from "react";
import { Button, Card, ErrorNote } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { StandardName, when } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { b3Api, type Feedback, type KnowledgeMap, type MyAssignment } from "@/lib/assignments";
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
      <Card>
        <h3 className="mb-3 font-semibold text-heading">{t("b3.pupil.title")}</h3>
        <ErrorNote message={error} />
        {!list ? <p className="text-muted-foreground">{t("common.loading")}</p> : list.length === 0 ? (
          <p className="text-muted-foreground">{t("b3.pupil.none")}</p>
        ) : (
          <ul className="flex flex-col gap-4">
            {list.map((a) => <Task key={a.id} task={a} labels={labels} onChange={load} />)}
          </ul>
        )}
      </Card>
      {map && map.standards.length > 0 && (
        <Card>
          <h3 className="mb-1 font-semibold text-heading">{t("b3.map.title")}</h3>
          <p className="mb-3 text-sm text-muted-foreground">{t("b3.map.secure", { n: map.secure })}</p>
          <ul className="flex flex-col gap-2">
            {map.standards.map((s) => (
              <li key={s.standard_id} className="flex flex-wrap items-center justify-between gap-2">
                <StandardName labels={labels} id={s.standard_id} />
                <span className="rounded-full border border-border px-3 py-1 text-sm">{t(`b3.map.state.${camel(s.state)}`)}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </>
  );
}

function Task({ task, labels, onChange }: { task: MyAssignment; labels: Labels; onChange: () => Promise<void> }) {
  const t = useT();
  const locale = useLocale();
  const [text, setText] = useState(task.submission?.text ?? "");
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<Feedback[] | null>(null);
  const handedIn = task.submission?.status === "submitted" || task.submission?.status === "returned";
  const canType = task.response_types.includes("text");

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
      {task.required_input && <p className="text-sm text-muted-foreground">{t("b3.pupil.required", { input: t(`b3.input.${task.required_input}`) })}</p>}
      <ErrorNote message={error} />
      {note && <p role="status" className="text-sm">{note}</p>}
      {handedIn ? (
        <>
          <p className="text-sm text-muted-foreground">{task.submission?.late ? t("b3.pupil.handedInLate") : t("b3.pupil.handedIn")}</p>
          {feedback?.map((f) => <FeedbackView key={f.id} feedback={f} onAnswered={loadFeedback} />)}
        </>
      ) : !task.accepting ? (
        <p className="text-sm text-muted-foreground">{t("b3.pupil.closed")}</p>
      ) : (
        <>
          {canType && (
            <label className="block">
              <span className="mb-1.5 block text-sm font-medium text-heading">{t("b3.pupil.answer")}</span>
              <textarea value={text} onChange={(e) => setText(e.target.value)} rows={5} className="w-full rounded-sm border border-border bg-background p-3 text-base" />
            </label>
          )}
          {task.response_types.includes("ink") && <p className="text-sm text-muted-foreground">{t("b3.pupil.inkSoon")}</p>}
          {task.late_now && <p className="text-sm text-muted-foreground">{t("b3.pupil.lateNow")}</p>}
          <span className="flex flex-wrap gap-2">
            {canType && <Button variant="ghost" onClick={() => act(() => b3Api.saveDraft(task.id, text), t("b3.pupil.saved"))}>{t("b3.pupil.save")}</Button>}
            <Button onClick={() => act(async () => { if (canType) await b3Api.saveDraft(task.id, text); await b3Api.submit(task.id); }, t("b3.pupil.submitted"))}>
              {t("b3.pupil.handIn")}
            </Button>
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
    <div className="flex flex-col gap-2 rounded-sm border border-border p-3">
      <p className="font-medium text-heading">{t("b3.pupil.feedback")}</p>
      {feedback.comment && <p className="whitespace-pre-wrap">{feedback.comment}</p>}
      {feedback.has_voice && <p className="text-sm text-muted-foreground">{t("b3.pupil.voice")}</p>}
      <ol className="ms-5 flex list-decimal flex-col gap-2">
        {feedback.next_steps.map((s) => (
          <li key={s.step}>
            <p>{s.text}</p>
            {s.response ? <p className="text-sm text-muted-foreground">{t("b3.feedback.answer", { text: s.response })}</p> : (
              <span className="mt-1 flex flex-wrap gap-2">
                <input aria-label={t("b3.pupil.stepAnswer", { n: s.step + 1 })} value={drafts[s.step] ?? ""} maxLength={2000}
                  onChange={(e) => setDrafts({ ...drafts, [s.step]: e.target.value })}
                  className="min-h-11 flex-1 rounded-sm border border-border bg-background px-3" />
                <Button variant="ghost" disabled={!(drafts[s.step] ?? "").trim()} onClick={() => answer(s.step)}>{t("b3.pupil.send")}</Button>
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
