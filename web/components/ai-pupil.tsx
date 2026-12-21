"use client";

// Rasikh 2031 B9, pupil side: the tutor inside a set task and ask-this-lesson. Hints climb one
// level at a time (1: a question that points at the idea, 2: the method, 3: the next step) and
// never give the answer; the teacher sees every hint. Where AI is off for the class, the
// teacher's own hints or fixed hints show instead. A message that may disclose harm gets the
// fixed safety reply and goes to the school's welfare team, never to a model.

import { useCallback, useEffect, useState } from "react";
import { ErrorNote } from "@/components/ui";
import { Btn } from "@/components/ui/primitives";
import { useLocale, useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";
import { pupilAiApi, type HintTurn, type LessonAnswer, type MyHints } from "@/lib/ai";

const lang = (locale: string): "ar" | "en" => (locale === "en" ? "en" : "ar");

function Hint({ h }: { h: HintTurn }) {
  const t = useT();
  return (
    <li className={`rounded-xl p-3 text-sm ${h.safety ? "bg-warning/15 ring-2 ring-primary" : "bg-muted"}`}>
      {!h.safety && <p className="eyebrow mb-1 text-muted-foreground">{t("b9p.hintLevel", { n: h.level })}</p>}
      <p className="whitespace-pre-wrap">{h.hint}</p>
      {h.notice && <p className="mt-1 text-xs text-muted-foreground">{h.notice}</p>}
    </li>
  );
}

/** Hints on one set task. Shows nothing when the teacher has not turned the tutor on. */
export function TaskHints({ taskId }: { taskId: string }) {
  const t = useT();
  const locale = useLocale();
  const [state, setState] = useState<MyHints | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(() => pupilAiApi.myHints(taskId).then(setState, () => setState(null)), [taskId]);
  useEffect(() => { void load(); }, [load]);
  if (!state || (!state.tutor_on && state.hints.length === 0)) return null;
  const used = Math.max(0, ...state.hints.map((h) => h.level));
  const next = state.next_level !== null && used < state.max_level ? state.next_level : null;

  async function ask() {
    if (next === null) return;
    setBusy(true);
    setError(null);
    try {
      await pupilAiApi.askHint(taskId, next, note.trim(), lang(locale));
      setNote("");
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? String(e.message) : t("b9p.failed"));
    } finally { setBusy(false); }
  }

  return (
    <section aria-label={t("b9p.hintsTitle")} className="flex flex-col gap-2 rounded-2xl border border-border p-3">
      <h4 className="font-semibold text-heading">{t("b9p.hintsTitle")}</h4>
      {state.hints.length > 0 && <ol className="flex flex-col gap-2">{state.hints.map((h) => <Hint key={h.id} h={h} />)}</ol>}
      <ErrorNote message={error} />
      {next !== null ? (
        <>
          <label className="block text-sm">
            <span className="mb-1 block text-muted-foreground">{t("b9p.noteLabel")}</span>
            <input value={note} maxLength={300} onChange={(e) => setNote(e.target.value)}
              className="block min-h-11 w-full rounded-xl bg-card px-3" />
          </label>
          <span><Btn tone="outline" disabled={busy} onClick={ask}>{t("b9p.askHint", { n: next })}</Btn></span>
        </>
      ) : (
        <p className="text-sm text-muted-foreground">{state.tutor_on ? t("b9p.allHintsUsed") : t("b9p.tutorOff")}</p>
      )}
    </section>
  );
}

/** Whether this pupil may ask about lessons in the class (false while loading or for staff). */
export function useCanAskLesson(classId: string): boolean {
  const [ok, setOk] = useState(false);
  useEffect(() => { pupilAiApi.features(classId).then((f) => setOk(f.ask_lesson), () => setOk(false)); }, [classId]);
  return ok;
}

/** Ask a question about a lesson; answers come only from the lesson, with the sections cited. */
export function AskLesson({ classId, lessonId, sectionTitle }: {
  classId: string; lessonId: string; sectionTitle: (id: string) => string;
}) {
  const t = useT();
  const locale = useLocale();
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [answer, setAnswer] = useState<LessonAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function ask() {
    if (!q.trim()) return;
    setBusy(true);
    setError(null);
    try { setAnswer(await pupilAiApi.askLesson(classId, lessonId, q.trim(), lang(locale))); }
    catch (e) {
      setError(e instanceof ApiError && e.status === 404 ? t("b9p.askOff") : t("b9p.failed"));
    } finally { setBusy(false); }
  }

  return (
    <section aria-label={t("b9p.askTitle")} className="flex flex-col gap-2 rounded-2xl border border-border p-3">
      <h4 className="font-semibold text-heading">{t("b9p.askTitle")}</h4>
      <label className="block text-sm">
        <span className="mb-1 block text-muted-foreground">{t("b9p.askLabel")}</span>
        <textarea value={q} maxLength={400} rows={2} onChange={(e) => setQ(e.target.value)}
          className="block w-full rounded-xl bg-card p-3" />
      </label>
      <span><Btn tone="outline" disabled={busy || !q.trim()} onClick={ask}>{t("b9p.ask")}</Btn></span>
      <ErrorNote message={error} />
      {answer && <AnswerView a={answer} sectionTitle={sectionTitle} />}
    </section>
  );
}

function AnswerView({ a, sectionTitle }: { a: LessonAnswer; sectionTitle: (id: string) => string }) {
  const t = useT();
  if (a.outcome === "safety") {
    return <p role="status" className="rounded-xl bg-[#3a2a12] p-3 text-sm ring-2 ring-[#f5b041]">{a.answer}</p>;
  }
  if (a.outcome === "refused") return <p role="status" className="text-sm text-muted-foreground">{t("b9p.askOff")}</p>;
  if (a.outcome === "capped") return <p role="status" className="text-sm text-muted-foreground">{t("b9p.capped")}</p>;
  if (a.outcome !== "served" || !a.answer) {
    return (
      <p role="status" className="text-sm text-muted-foreground">
        {a.closest_section ? t("b9p.notCoveredClosest", { section: sectionTitle(a.closest_section) }) : t("b9p.notCovered")}
      </p>
    );
  }
  return (
    <div role="status" className="flex flex-col gap-2 rounded-xl bg-muted p-3 text-sm">
      <p className="whitespace-pre-wrap">{a.answer}</p>
      {a.citations.length > 0 && (
        <ul className="flex flex-col gap-1 text-xs text-muted-foreground">
          {a.citations.map((c, i) => <li key={i}>{t("b9p.from", { section: sectionTitle(c.section_id) })}: «{c.quote}»</li>)}
        </ul>
      )}
      {a.notice && <p className="text-xs text-muted-foreground">{a.notice}</p>}
    </div>
  );
}

/**
 * Teacher: turn the hint tutor on for one task, write up to three hints of your own (shown when
 * AI is off or fails), and list answers the AI must never give away (checked by code, never
 * sent to the model). Supervised work never has a tutor.
 */
export function TaskTutorSettings({ taskId }: { taskId: string }) {
  const t = useT();
  const [mode, setMode] = useState<"off" | "hints">("off");
  const [hints, setHints] = useState(["", "", ""]);
  const [withheld, setWithheld] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    pupilAiApi.taskAi(taskId).then((c) => {
      setMode(c.mode);
      setHints([0, 1, 2].map((i) => c.hints[i] ?? ""));
      setWithheld(c.withheld.join("\n"));
    }, () => setError(t("b9p.failed")));
  }, [taskId, t]);

  async function save() {
    setError(null);
    setStatus(null);
    try {
      await pupilAiApi.setTaskAi(taskId, {
        mode, hints: hints.map((h) => h.trim()).filter(Boolean),
        withheld: withheld.split("\n").map((w) => w.trim()).filter(Boolean).slice(0, 10) });
      setStatus(t("b9p.saved"));
    } catch (e) {
      setError(e instanceof ApiError ? String(e.message) : t("b9p.failed"));
    }
  }

  return (
    <section aria-label={t("b9p.tutorTitle")} className="flex flex-col gap-3 rounded-2xl border border-border p-3">
      <h4 className="font-semibold text-heading">{t("b9p.tutorTitle")}</h4>
      <p className="text-sm text-muted-foreground">{t("b9p.tutorIntro")}</p>
      <label className="flex min-h-11 items-center gap-2">
        <input type="checkbox" checked={mode === "hints"} onChange={(e) => setMode(e.target.checked ? "hints" : "off")} />
        <span>{t("b9p.tutorOn")}</span>
      </label>
      {hints.map((h, i) => (
        <label key={i} className="block text-sm">
          <span className="mb-1 block text-muted-foreground">{t("b9p.ownHint", { n: i + 1 })}</span>
          <input value={h} maxLength={300} className="block min-h-11 w-full rounded-xl bg-card px-3"
            onChange={(e) => setHints((xs) => xs.map((x, j) => (j === i ? e.target.value : x)))} />
        </label>
      ))}
      <label className="block text-sm">
        <span className="mb-1 block text-muted-foreground">{t("b9p.withheldLabel")}</span>
        <textarea value={withheld} rows={3} className="block w-full rounded-xl bg-card p-3"
          onChange={(e) => setWithheld(e.target.value)} />
      </label>
      <ErrorNote message={error} />
      {status && <p role="status" className="text-sm">{status}</p>}
      <span><Btn tone="outline" onClick={save}>{t("b9p.save")}</Btn></span>
    </section>
  );
}
