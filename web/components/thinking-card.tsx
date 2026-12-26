"use client";

// A pupil's thinking card (Rasikh WS12), one per class: a two-tap plan before practice and a
// two-tap review after it, how well their "sure / think / guess" matches their results, and
// the standards due back for spaced recall. Always skippable; never a score or a comparison.
// Typed notes appear only where the school allows them for the pupil's grade.

import { useCallback, useEffect, useState } from "react";
import { Button, Card, ErrorNote } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { bi, thinkingApi, type Choice, type MyThinking, type Reflection } from "@/lib/thinking";

export function ThinkingCard({ classId }: { classId: string }) {
  const t = useT();
  const [data, setData] = useState<MyThinking | null>(null);
  const [hidden, setHidden] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);
  const load = useCallback(async () => {
    try { setData(await thinkingApi.mine(classId)); } catch { setHidden(true); }
  }, [classId]);
  useEffect(() => { void load(); }, [load]);
  if (hidden || !data) return null;

  async function run(action: () => Promise<unknown>, ok: string) {
    setError(null);
    setSaved(null);
    try { await action(); setSaved(ok); await load(); } catch (e) { setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed")); }
  }

  const p = data.prompts;
  const nothing = !p.offer_plan && !p.review_plan_id && !data.calibration && !(data.recall && data.recall.due.length);
  if (nothing && !saved) return null;
  return (
    <Card>
      <h3 className="mb-1 font-semibold text-heading">{t("rasikh.thinking.cardTitle")}</h3>
      <p className="mb-4 text-sm text-muted-foreground">{t("rasikh.thinking.cardIntro")}</p>
      <div className="flex flex-col gap-6">
        <ErrorNote message={error} />
        {saved && <p role="status" className="text-sm text-heading">{saved}</p>}
        {(p.review_plan_id || p.offer_plan) && (
          // The plan and the look back are optional and long, so they stay folded until the
          // pupil opens them. What is due for recall below is short and always shown.
          <details className="group rounded-sm border border-border">
            <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-3 px-3 [&::-webkit-details-marker]:hidden">
              <span className="font-medium text-heading">{p.review_plan_id ? t("rasikh.thinking.reviewTitle") : t("rasikh.thinking.planTitle")}</span>
              <span className="shrink-0 text-sm underline group-open:hidden">{t("rasikh.thinking.open")}</span>
            </summary>
            <div className="border-t border-border p-3">
              {p.review_plan_id ? (
                <ReviewForm data={data} onSave={(body) => run(() => thinkingApi.review(classId, p.review_plan_id as string, body), t("rasikh.thinking.reviewSaved"))} />
              ) : (
                <PlanForm data={data} onSave={(body) => run(() => thinkingApi.plan(classId, body), t("rasikh.thinking.planSaved"))} />
              )}
            </div>
          </details>
        )}
        {data.calibration && <CalibrationNote data={data} />}
        {data.recall && data.recall.due.length > 0 && <RecallList data={data} />}
      </div>
    </Card>
  );
}

function Pick({ legend, name, options, value, onChange }: {
  legend: string; name: string; options: Choice[]; value: string; onChange: (v: string) => void;
}) {
  const locale = useLocale();
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1 text-sm font-medium text-heading">{legend}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => (
          <label key={o.code} className={`inline-flex min-h-11 cursor-pointer items-center rounded-full border px-4 text-sm ${value === o.code ? "border-primary bg-primary text-primary-foreground" : "border-border"}`}>
            <input type="radio" name={name} value={o.code} checked={value === o.code} onChange={() => onChange(o.code)} className="sr-only" />
            {bi(o, locale)}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function NoteBox({ data, value, onChange }: { data: MyThinking; value: string; onChange: (v: string) => void }) {
  const t = useT();
  if (!data.prompts.notes_allowed) return null;
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-medium text-heading">{t("rasikh.thinking.noteLabel")}</span>
      <textarea value={value} onChange={(e) => onChange(e.target.value)} maxLength={data.prompts.note_max} rows={2}
        className="w-full rounded-sm border border-border bg-background p-3 text-base text-heading focus:border-primary" />
      <span className="mt-1 block text-xs text-muted-foreground">{t("rasikh.thinking.noteHint", { n: data.prompts.note_max })}</span>
    </label>
  );
}

function PlanForm({ data, onSave }: { data: MyThinking; onSave: (b: { goal: string; strategy: string; note?: string }) => void }) {
  const t = useT();
  const [goal, setGoal] = useState("");
  const [strategy, setStrategy] = useState("");
  const [note, setNote] = useState("");
  return (
    <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); onSave({ goal, strategy, ...(note.trim() ? { note } : {}) }); }}>
      <Pick legend={t("rasikh.thinking.goalLegend")} name="goal" options={data.prompts.goals} value={goal} onChange={setGoal} />
      <Pick legend={t("rasikh.thinking.strategyLegend")} name="strategy" options={data.prompts.strategies} value={strategy} onChange={setStrategy} />
      <NoteBox data={data} value={note} onChange={setNote} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={!goal || !strategy}>{t("rasikh.thinking.savePlan")}</Button>
        <span className="self-center text-sm text-muted-foreground">{t("rasikh.thinking.optional")}</span>
      </div>
    </form>
  );
}

function ReviewForm({ data, onSave }: { data: MyThinking; onSave: (b: { outcome: string; next?: string; note?: string }) => void }) {
  const t = useT();
  const [outcome, setOutcome] = useState("");
  const [next, setNext] = useState("");
  const [note, setNote] = useState("");
  return (
    <form className="flex flex-col gap-4" onSubmit={(e) => { e.preventDefault(); onSave({ outcome, ...(next ? { next } : {}), ...(note.trim() ? { note } : {}) }); }}>
      <Pick legend={t("rasikh.thinking.outcomeLegend")} name="outcome" options={data.prompts.outcomes} value={outcome} onChange={setOutcome} />
      <Pick legend={t("rasikh.thinking.nextLegend")} name="next" options={data.prompts.next} value={next} onChange={setNext} />
      <NoteBox data={data} value={note} onChange={setNote} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={!outcome}>{t("rasikh.thinking.saveReview")}</Button>
        <span className="self-center text-sm text-muted-foreground">{t("rasikh.thinking.optional")}</span>
      </div>
    </form>
  );
}

function CalibrationNote({ data }: { data: MyThinking }) {
  const t = useT();
  const locale = useLocale();
  const c = data.calibration;
  if (!c) return null;
  return (
    <div className="flex flex-col gap-1">
      <p className="font-medium text-heading">{t("rasikh.thinking.sureTitle")}</p>
      <p>{bi(c.text, locale)}</p>
      <p className="text-xs text-muted-foreground">{t("rasikh.thinking.sureCounts", {
        sure: `${c.counts.sure.right}/${c.counts.sure.answers}`,
        think: `${c.counts.think.right}/${c.counts.think.answers}`,
        guess: `${c.counts.guess.right}/${c.counts.guess.answers}`,
      })}</p>
    </div>
  );
}

function RecallList({ data }: { data: MyThinking }) {
  const t = useT();
  const locale = useLocale();
  return (
    <div className="flex flex-col gap-2">
      <p className="font-medium text-heading">{t("rasikh.thinking.recallTitle")}</p>
      <p className="text-sm text-muted-foreground">{t("rasikh.thinking.recallIntro")}</p>
      <ul className="flex flex-col gap-1">
        {data.recall?.due.map((d) => (
          <li key={d.standard_id} className="flex flex-wrap justify-between gap-2">
            <span><bdi dir="ltr" className="font-mono text-xs">{d.code}</bdi> {(locale === "ar" ? d.title_ar : d.title_en) ?? d.title_ar}</span>
            <span className="text-xs text-muted-foreground">{t("rasikh.thinking.recallGap", { n: d.interval_days })}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** A parent's view of their child's reflection choices (never typed notes). Shown only when the
 * school allows it; otherwise the server answers 404 and nothing is shown. */
export function ChildReflections({ pupil, classId }: { pupil: string; classId: string }) {
  const t = useT();
  const [rows, setRows] = useState<Reflection[] | null>(null);
  useEffect(() => { thinkingApi.child(classId, pupil).then(setRows, () => setRows(null)); }, [pupil, classId]);
  if (!rows || rows.length === 0) return null;
  const plans = rows.filter((r) => r.phase === "plan").length;
  const helped = rows.filter((r) => r.phase === "review" && r.outcome !== "not_yet").length;
  return (
    <Card>
      <h3 className="mb-1 font-semibold text-heading">{t("rasikh.thinking.parentTitle")}</h3>
      <p className="text-sm">{t("rasikh.thinking.parentSummary", { plans, helped })}</p>
    </Card>
  );
}
