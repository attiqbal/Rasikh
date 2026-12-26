"use client";

// One sitting (Rasikh WS4). In a check the pupil answers every question, can change answers
// until they hand it in, and sees no right or wrong until the end. In practice each answer gets
// feedback at once, hints are there to ask for, and the school's session cap is respected: when
// the server says it is time for a break, the screen says so and stops.

import { use, useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Button, Card, ErrorNote, Field, useTabTitle } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { Band, Note, StandardName } from "@/components/rasikh";
import { ApiError } from "@/lib/api";
import { itemLang } from "@/lib/item-lang";
import { loopApi, type Results, type Saved, type SittingView, camel } from "@/lib/rasikh";

export default function Sitting({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [view, setView] = useState<SittingView | null>(null);
  const [results, setResults] = useState<Results | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ended, setEnded] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  useTabTitle(view ? t(`rasikh.kind.${camel(view.kind)}`) : null);

  const load = useCallback(async () => {
    try {
      const v = await loopApi.sitting(id);
      setView(v);
      if (v.status !== "in_progress" && v.kind !== "practice") setResults(await loopApi.results(id));
    } catch (e) {
      setError(e instanceof ApiError && e.status === 404 ? t("rasikh.notFound") : t("rasikh.loadFailed"));
    }
  }, [id, t]);
  useEffect(() => { void load(); }, [load]);

  async function handIn() {
    setError(null);
    setConfirming(false);
    try {
      await loopApi.submit(id);
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed"));
    }
  }

  if (!view) return error ? <ErrorNote message={error} /> : <p className="text-muted-foreground">{t("common.loading")}</p>;
  const practice = view.kind === "practice";
  const open = view.status === "in_progress" && !ended;
  // Adaptive practice: the questions answered so far, then just the next one, chosen by the
  // server from the answers so far. The view reloads after each answer.
  const live = practice && view.adaptive === true && open;
  const firstOpen = view.questions.findIndex((q) => !q.answered);
  const shown = live && firstOpen >= 0 ? view.questions.slice(0, firstOpen + 1) : view.questions;
  const unanswered = view.questions.filter((q) => !q.answered).length;
  const finished = practice && view.status !== "in_progress";
  return (
    <div className="flex flex-col gap-6">
      <Link href="/app/pupil" className="w-fit text-sm underline">{t("rasikh.pupil.backHome")}</Link>
      <h1 className="font-display text-4xl uppercase leading-[0.9] tracking-[-0.03em]">{t(`rasikh.kind.${camel(view.kind)}`)}</h1>
      <Note>{practice ? t("rasikh.sitting.practiceIntro") : t("rasikh.sitting.checkIntro")}</Note>
      <ErrorNote message={error} />
      {ended && <Note tone="warn">{ended}</Note>}
      {results ? (
        <ResultsCard results={results} />
      ) : (
        <>
          {finished && view.summary && (
            <Card>
              <h2 className="mb-2 text-xl font-semibold text-heading">{t("rasikh.sitting.finishedTitle")}</h2>
              <p role="status">
                {view.summary.answered > 0
                  ? t("rasikh.sitting.finishedSummary", { right: view.summary.right, answered: view.summary.answered })
                  : t("rasikh.sitting.finishedNone")}
              </p>
            </Card>
          )}
          {finished && shown.length > 0 && <h2 className="text-lg font-semibold text-heading">{t("rasikh.sitting.yourAnswers")}</h2>}
          <ol className="flex flex-col gap-4">
            {shown.map((q, i) => (
              <QuestionCard key={q.question_version_id} sitting={id} n={i + 1} q={q} practice={practice}
                askConfidence={view.ask_confidence} disabled={!open} onEnded={setEnded}
                onSaved={live ? load : undefined} />
            ))}
          </ol>
          {open && !confirming && (
            <Button onClick={() => setConfirming(true)} className="self-start">{practice ? t("rasikh.sitting.finishPractice") : t("rasikh.sitting.handIn")}</Button>
          )}
          {open && confirming && (
            // One tap used to end it. Now the pupil is asked once, and told what cannot be undone.
            <div role="group" aria-label={practice ? t("rasikh.sitting.finishPractice") : t("rasikh.sitting.handIn")} className="flex flex-col gap-3">
              <Note tone="warn">
                {practice ? t("rasikh.sitting.confirmFinish")
                  : unanswered > 0 ? t("rasikh.sitting.confirmHandInOpen", { n: unanswered }) : t("rasikh.sitting.confirmHandIn")}
              </Note>
              <div className="flex flex-wrap gap-3">
                <Button variant="accent" onClick={handIn}>{practice ? t("rasikh.sitting.yesFinish") : t("rasikh.sitting.yesHandIn")}</Button>
                <Button variant="ghost" onClick={() => setConfirming(false)}>{t("rasikh.sitting.keepGoing")}</Button>
              </div>
            </div>
          )}
          {!open && practice && <Link href="/app/pupil" className="underline">{t("rasikh.pupil.backHome")}</Link>}
        </>
      )}
    </div>
  );
}

function QuestionCard({ sitting, n, q, practice, askConfidence, disabled, onEnded, onSaved }: {
  sitting: string; n: number; q: SittingView["questions"][number]; practice: boolean; askConfidence: boolean;
  disabled: boolean; onEnded: (msg: string) => void; onSaved?: () => Promise<void>;
}) {
  const t = useT();
  // A check opened again shows the pupil's own earlier answer; the next change counts on from it.
  const [chosen, setChosen] = useState<string | null>(q.answer ?? null);
  const [typed, setTyped] = useState(q.answer ?? "");
  const [saved, setSaved] = useState<Saved | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [confidence, setConfidence] = useState<string | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  const revision = useRef(q.revision ?? 0);
  const shownAt = useRef(Date.now());
  const letters = ["A", "B", "C", "D", "E", "F"];

  async function choose(letter: string) {
    if (disabled || (practice && (saved || q.answered))) return;
    setChosen(letter);
    setError(null);
    revision.current += 1;
    try {
      const s = await loopApi.answer(sitting, q.question_version_id, {
        answer: letter, revision: revision.current, time_ms: Math.min(Date.now() - shownAt.current, 3_600_000),
        confidence: practice && askConfidence ? confidence : undefined,
      });
      setSaved(s);
      if (s.suggest_break) onEnded(t("rasikh.sitting.breakSoon"));
      if (onSaved) await onSaved();
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) onEnded(t("rasikh.sitting.breakNow"));
      else setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed"));
    }
  }

  async function askHint() {
    try {
      const h = await loopApi.hint(sitting, q.question_version_id);
      setHint(h.hint ?? t("rasikh.sitting.noMoreHints"));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("rasikh.saveFailed"));
    }
  }

  return (
    <li>
      <Card>
        <p className="mb-1 text-sm text-muted-foreground">{t("rasikh.sitting.question", { n })}</p>
        {q.unreviewed && <p className="mb-2 text-xs text-muted-foreground">{t("rasikh.sitting.placeholderItem")}</p>}
        {q.stimulus && <p {...itemLang(q)} className="mb-3 whitespace-pre-line">{q.stimulus}</p>}
        {q.stem && <p {...itemLang(q)} className="mb-3 whitespace-pre-line font-semibold text-heading">{q.stem}</p>}
        {q.answer_type === "numeric_entry" && (
          <form className="flex flex-wrap items-end gap-3" onSubmit={(e) => { e.preventDefault(); if (typed.trim()) void choose(typed.trim()); }}>
            <Field label={t("rasikh.sitting.typeAnswer")} dir="ltr" inputMode="decimal" autoComplete="off" maxLength={12} value={typed}
              disabled={disabled || (practice && (!!saved || !!q.answered))} onChange={(e) => setTyped(e.target.value)} />
            <Button type="submit" variant="accent" disabled={disabled || !typed.trim() || typed.trim() === chosen || (practice && (!!saved || !!q.answered))}>{t("rasikh.sitting.saveAnswer")}</Button>
          </form>
        )}
        <fieldset disabled={disabled} className="flex flex-col gap-2">
          <legend className="sr-only">{t("rasikh.sitting.chooseAnswer")}</legend>
          {(q.options ?? []).map((opt, i) => {
            const letter = letters[i];
            const picked = chosen === letter;
            const right = practice && saved?.feedback?.correct_answer === letter;
            return (
              <button key={letter} type="button" onClick={() => choose(letter)} aria-pressed={picked}
                className={`flex min-h-11 items-center gap-3 rounded-sm border px-3 text-start ${picked ? "border-primary" : "border-border"} ${right ? "bg-[#1f3a1f]" : ""}`}>
                <span className="font-mono">{t(`rasikh.letter.${letter.toLowerCase()}`)}</span>
                <span {...itemLang(q)}>{opt}</span>
              </button>
            );
          })}
        </fieldset>
        {practice && askConfidence && !saved && !disabled && !q.answered && (
          <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label={t("rasikh.sitting.howSure")}>
            {["sure", "think", "guess"].map((c) => (
              <button key={c} type="button" aria-pressed={confidence === c} onClick={() => setConfidence(c)}
                className={`min-h-11 rounded-full border px-4 ${confidence === c ? "border-primary" : "border-border"}`}>
                {t(`rasikh.confidence.${c}`)}
              </button>
            ))}
          </div>
        )}
        {practice && !saved && !disabled && (
          <button type="button" onClick={askHint} className="mt-3 min-h-11 underline">{t("rasikh.sitting.hint")}</button>
        )}
        {hint && <p className="mt-2 rounded-sm border border-border p-2 text-sm">{hint}</p>}
        {practice && saved && saved.is_correct !== null && (
          <div role="status" className="mt-3">
            <p className="font-semibold text-heading">{saved.is_correct ? t("rasikh.sitting.right") : t("rasikh.sitting.notYet")}</p>
            {!saved.is_correct && q.answer_type === "numeric_entry" && saved.feedback?.correct_answer && <p>{t("questions.answerIs")} <bdi dir="ltr">{saved.feedback.correct_answer}</bdi></p>}
            {saved.feedback?.explanation && <p className="text-sm text-muted-foreground">{saved.feedback.explanation}</p>}
          </div>
        )}
        {practice && !saved && typeof q.is_correct === "boolean" && (
          <p className="mt-3 font-semibold text-heading">{q.is_correct ? t("rasikh.sitting.right") : t("rasikh.sitting.notYetShort")}</p>
        )}
        {!practice && saved && <p role="status" className="mt-2 text-sm text-muted-foreground">{t("rasikh.sitting.saved")}</p>}
        <ErrorNote message={error} />
      </Card>
    </li>
  );
}

function ResultsCard({ results }: { results: Results }) {
  const t = useT();
  return (
    <Card>
      <h2 className="mb-3 text-xl font-semibold text-heading">{t("rasikh.sitting.resultsTitle")}</h2>
      <ul className="flex flex-col gap-3">
        {results.standards.map((r) => (
          <li key={r.standard_id} className="flex flex-wrap items-center justify-between gap-2">
            <StandardName labels={results.labels} id={r.standard_id} />
            <span className="flex items-center gap-2">
              <Band band={r.band} range={r.band_range} />
              {r.too_few_answers && <span className="text-xs text-muted-foreground">{t("rasikh.tooFewAnswers")}</span>}
            </span>
          </li>
        ))}
      </ul>
      {results.standards.some((r) => r.placeholder_note) && <div className="mt-3"><Note tone="warn">{t("rasikh.placeholderNote")}</Note></div>}
      <div className="mt-3"><Note>{t("rasikh.profile.bandsExplained")}</Note></div>
    </Card>
  );
}
