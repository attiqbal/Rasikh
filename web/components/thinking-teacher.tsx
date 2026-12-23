"use client";

// The class's thinking (Rasikh WS12), for its teachers and the school's leaders: which goals and
// strategies pupils chose and how often each strategy helped, each pupil's reflections when the
// school allows it (by name, never ranked), and thinking routines to plan and log for the class.

import { useCallback, useEffect, useState } from "react";
import { Button, Card, ErrorNote, Field } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import {
  bi, choiceText, thinkingApi,
  type ClassReflections, type Framework, type Routine, type RoutineSession } from "@/lib/thinking";

export function ThinkingSection({ classId, names }: { classId: string; names: Map<string, string> }) {
  const t = useT();
  return (
    <section aria-labelledby="thinking" className="flex flex-col gap-3">
      <h2 id="thinking" className="text-2xl font-semibold text-heading">{t("rasikh.thinking.teacherTitle")}</h2>
      <p className="text-sm text-muted-foreground">{t("rasikh.thinking.teacherIntro")}</p>
      <Reflections classId={classId} names={names} />
      <Routines classId={classId} />
    </section>
  );
}

function Reflections({ classId, names }: { classId: string; names: Map<string, string> }) {
  const t = useT();
  const locale = useLocale();
  const [view, setView] = useState<ClassReflections | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { thinkingApi.klass(classId).then(setView, () => setError(t("rasikh.loadFailed"))); }, [classId, t]);
  const word = (kind: "goals" | "strategies" | "outcomes" | "next", code: string | null) =>
    !view || !code ? "" : kind === "next" && !view.choices.next.some((c) => c.code === code)
      ? choiceText(view.choices.strategies, code, locale) : choiceText(view.choices[kind], code, locale);
  if (error) return <ErrorNote message={error} />;
  if (!view) return <p className="text-muted-foreground">{t("common.loading")}</p>;
  const strategies = Object.entries(view.strategies).sort((a, b) => b[1] - a[1]);
  const pupils = view.pupils ? Object.entries(view.pupils).sort((a, b) => (names.get(a[0]) ?? "").localeCompare(names.get(b[0]) ?? "")) : [];
  return (
    <Card>
      <h3 className="mb-2 font-semibold text-heading">{t("rasikh.thinking.reflectionsTitle")}</h3>
      <p className="mb-3 text-sm text-muted-foreground">{t("rasikh.thinking.reflecting", { n: view.pupils_reflecting, of: view.pupils_in_class, days: view.days })}</p>
      {strategies.length === 0 ? <p className="text-muted-foreground">{t("rasikh.thinking.noReflections")}</p> : (
        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t("rasikh.thinking.reflectionsTitle")}>
          <table className="w-full text-start text-sm">
            <thead>
              <tr>
                <th className="text-start">{t("rasikh.thinking.strategy")}</th>
                <th className="text-start">{t("rasikh.thinking.chosen")}</th>
                <th className="text-start">{t("rasikh.thinking.helped")}</th>
              </tr>
            </thead>
            <tbody>
              {strategies.map(([code, n]) => {
                const o = view.strategy_outcomes[code] ?? {};
                return (
                  <tr key={code} className="border-t border-border">
                    <td className="py-2">{word("strategies", code)}</td>
                    <td className="py-2">{n}</td>
                    <td className="py-2">{t("rasikh.thinking.helpedCounts", { worked: o.worked ?? 0, partly: o.partly ?? 0, notYet: o.not_yet ?? 0 })}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {view.pupils === null ? (
        <p className="mt-3 text-xs text-muted-foreground">{t("rasikh.thinking.pupilsHidden")}</p>
      ) : pupils.length > 0 && (
        <details className="mt-4">
          <summary className="cursor-pointer font-medium text-heading">{t("rasikh.thinking.byPupil")}</summary>
          <ul className="mt-2 flex flex-col gap-3">
            {pupils.map(([pid, rows]) => (
              <li key={pid}>
                <p className="font-medium">{names.get(pid) ?? t("rasikh.teacher.pupil")}</p>
                <ul className="flex flex-col gap-1 text-sm">
                  {rows.map((r) => (
                    <li key={r.id}>
                      {r.phase === "plan"
                        ? t("rasikh.thinking.planLine", { goal: word("goals", r.goal), strategy: word("strategies", r.strategy) })
                        : t("rasikh.thinking.reviewLine", { outcome: word("outcomes", r.outcome), next: word("next", r.next) || "–" })}
                      {r.note && <span className="block text-muted-foreground">{r.note}</span>}
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        </details>
      )}
    </Card>
  );
}

function RoutineSteps({ r }: { r: Routine }) {
  const t = useT();
  const locale = useLocale();
  const steps = locale === "ar" ? r.steps.ar : r.steps.en;
  return (
    <details>
      <summary className="cursor-pointer">
        <span className="font-medium text-heading">{bi(r.name, locale)}</span>{" "}
        <span className="text-xs text-muted-foreground">{t("rasikh.thinking.routineMeta", { minutes: r.minutes, evidence: t(`rasikh.thinking.evidence.${r.evidence}`) })}</span>
      </summary>
      <ol className="mt-2 list-decimal ps-6 text-sm">
        {steps.map((s, i) => <li key={i}>{s}</li>)}
      </ol>
    </details>
  );
}

function Routines({ classId }: { classId: string }) {
  const t = useT();
  const locale = useLocale();
  const [fw, setFw] = useState<Framework | null>(null);
  const [list, setList] = useState<RoutineSession[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [off, setOff] = useState(false);
  const [routine, setRoutine] = useState("");
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [notes, setNotes] = useState<Record<string, string>>({});
  const load = useCallback(async () => {
    try {
      setFw(await thinkingApi.suggested(classId));
      setList(await thinkingApi.routines(classId));
    } catch (e) {
      if (e instanceof ApiError && e.status === 422) setOff(true); else setError(t("rasikh.loadFailed"));
    }
  }, [classId, t]);
  useEffect(() => { void load(); }, [load]);

  async function run(action: () => Promise<unknown>) {
    setError(null);
    try { await action(); await load(); } catch (e) { setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed")); }
  }

  if (off) return <p className="text-sm text-muted-foreground">{t("rasikh.thinking.routinesOff")}</p>;
  if (!fw || !list) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const name = (code: string) => { const r = fw.routines.find((x) => x.code === code); return r ? bi(r.name, locale) : code; };
  return (
    <Card>
      <h3 className="mb-2 font-semibold text-heading">{t("rasikh.thinking.routinesTitle")}</h3>
      <p className="mb-3 text-sm text-muted-foreground">{t("rasikh.thinking.routinesIntro")}</p>
      <ErrorNote message={error} />
      <ul className="mb-4 flex flex-col gap-2">
        {fw.routines.map((r) => <li key={r.code}><RoutineSteps r={r} /></li>)}
      </ul>
      <form className="mb-4 flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); void run(() => thinkingApi.planRoutine(classId, { routine, planned_for: date })); }}>
        <label className="block">
          <span className="mb-1.5 block text-sm font-medium text-heading">{t("rasikh.thinking.routine")}</span>
          <select value={routine} onChange={(e) => setRoutine(e.target.value)} className="min-h-12 rounded-sm border border-border bg-background px-3">
            <option value="">{t("rasikh.thinking.chooseRoutine")}</option>
            {fw.routines.map((r) => <option key={r.code} value={r.code}>{bi(r.name, locale)}</option>)}
          </select>
        </label>
        <Field label={t("rasikh.thinking.date")} type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        <Button type="submit" disabled={!routine || !date}>{t("rasikh.thinking.planRoutine")}</Button>
      </form>
      {list.length === 0 ? <p className="text-muted-foreground">{t("rasikh.thinking.noRoutines")}</p> : (
        <ul className="flex flex-col gap-3">
          {list.map((s) => (
            <li key={s.id} className="flex flex-col gap-2 border-t border-border pt-2">
              <span>
                <span className="font-medium text-heading">{name(s.routine)}</span>{" "}
                <span className="text-sm text-muted-foreground">{s.planned_for} · {t(`rasikh.thinking.status.${s.status}`)}</span>
              </span>
              {s.teacher_note && <span className="text-sm">{s.teacher_note}</span>}
              {s.status === "planned" && (
                <div className="flex flex-wrap items-end gap-2">
                  <Field label={t("rasikh.thinking.classNote")} value={notes[s.id] ?? ""} maxLength={500}
                    onChange={(e) => setNotes({ ...notes, [s.id]: e.target.value })} />
                  <Button onClick={() => run(() => thinkingApi.closeRoutine(classId, s.id, { status: "done", ...(notes[s.id]?.trim() ? { teacher_note: notes[s.id] } : {}) }))}>{t("rasikh.thinking.markDone")}</Button>
                  <Button variant="ghost" onClick={() => run(() => thinkingApi.closeRoutine(classId, s.id, { status: "skipped" }))}>{t("rasikh.thinking.markSkipped")}</Button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
