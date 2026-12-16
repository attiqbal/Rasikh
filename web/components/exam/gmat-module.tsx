"use client";

import { useEffect, useRef, useState } from "react";
import { Bookmark, CalculatorIcon } from "lucide-react";
import { ApiError, get, post, put, type ExamQuestion, type ExamState } from "@/lib/api";
import { enqueue, flush } from "@/lib/outbox";
import { sectionName } from "@/lib/sections";
import { AnswerEntry, QuestionBody } from "@/components/question-view";
import { AskExaminer } from "@/components/exam/ask-examiner";
import { Calculator } from "@/components/exam/calculator";
import { Button, ErrorNote } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

// Why the server refused a change: message keys under gmat.reason.
const REASONS: Record<string, string> = { locked: "locked", edit_limit: "editLimit", stale: "stale" };

type Save = { accepted: boolean; reason?: string; revision: number };

/**
 * A GMAT section: one question at a time. The server picks each next question from the answers
 * so far, so the student answers, presses Next, and cannot go back. After the last question the
 * section opens for review: any question may be revisited and up to 3 answers changed.
 */
export function GmatModule({ id, state, left, clock, onState, header }: {
  id: string; state: ExamState; left: number; clock: string;
  onState: (s: ExamState) => void; header: React.ReactNode;
}) {
  const mod = state.module!;
  const ad = mod.adaptive!;
  const t = useT();
  const [questions, setQuestions] = useState<ExamQuestion[]>(mod.questions);
  const [open, setOpen] = useState<number | null>(null); // review: the question being looked at
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [confirm, setConfirm] = useState(false);
  const [calc, setCalc] = useState(false);
  const [draft, setDraft] = useState<string | null>(null);

  const review = ad.phase === "review";
  const current = review ? questions.find((x) => x.position === open) : questions.find((x) => x.position === ad.current);
  const answer = current ? (review ? current.answer : (draft ?? current.answer)) : null;
  // When the question on screen appeared, for the pacing report (a study aid, not the clock).
  const shownAt = useRef(Date.now());
  const shownPosition = current?.position;
  useEffect(() => {
    shownAt.current = Date.now();
  }, [shownPosition]);

  async function save(q: ExamQuestion, patch: Partial<ExamQuestion>): Promise<Save | null> {
    const merged = { ...q, ...patch, revision: q.revision + 1 };
    const body = {
      section: mod.section, module_no: mod.module_no, answer: merged.answer, revision: merged.revision,
      flagged: merged.flagged, eliminated: merged.eliminated, dwell_ms: Math.max(0, Date.now() - shownAt.current),
    };
    try {
      const r = await put<Save>(`/exams/${id}/items/${q.position}`, body);
      if (r.accepted) setQuestions((all) => all.map((x) => (x.position === q.position ? merged : x)));
      else setNote(t(`gmat.reason.${REASONS[r.reason ?? ""] ?? "other"}`));
      return r;
    } catch (e) {
      if (e instanceof ApiError) {
        setNote(e.message);
        return null;
      }
      enqueue({ exam: id, position: q.position, body }); // offline: kept and sent when back
      setQuestions((all) => all.map((x) => (x.position === q.position ? merged : x)));
      setNote(t("gmat.offline"));
      return { accepted: true, revision: merged.revision };
    }
  }

  async function next() {
    if (!current || !answer) return;
    setBusy(true);
    setNote(null);
    const saved = current.answer === answer ? { accepted: true } : await save(current, { answer });
    if (saved?.accepted) {
      await flush(id);
      try {
        onState(await post<ExamState>(`/exams/${id}/next`, { section: mod.section, module_no: mod.module_no, after: current.position }));
        setDraft(null);
      } catch (e) {
        setNote(e instanceof ApiError ? e.message : t("gmat.moveFailed"));
      }
    }
    setBusy(false);
  }

  async function change(value: string | null) {
    if (!current) return;
    if (!review) {
      setDraft(value);
      return;
    }
    setNote(null);
    await save(current, { answer: value });
    const s = await get<ExamState>(`/exams/${id}`).catch(() => null);
    if (s) onState(s); // refresh the edits-left count from the server
  }

  async function finish() {
    setBusy(true);
    await flush(id);
    try {
      onState(await post<ExamState>(`/exams/${id}/modules/finish`, { section: mod.section, module_no: mod.module_no }));
    } catch (e) {
      setNote(e instanceof ApiError ? e.message : t("exam.finishFailed"));
      setBusy(false);
    }
  }

  const answered = questions.filter((x) => x.answer).length;
  const number = current?.number ?? ad.served;
  return (
    <div className="flex min-h-dvh flex-col bg-background text-foreground">
      {header}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-3 py-1 text-sm">
        <span>{review ? t("gmat.changesLeft", { n: ad.edits_left }) : ""}</span>
        <span className="flex items-center gap-1">
          <AskExaminer examId={id} mock={state.mode === "mock"} rules={state.rules} compact />
          {mod.calculator && (
            <button onClick={() => setCalc(!calc)} aria-label={t("exam.calculator")} aria-pressed={calc} className="grid min-h-11 min-w-11 place-items-center">
              <CalculatorIcon aria-hidden />
            </button>
          )}
        </span>
      </div>
      {calc && <Calculator onClose={() => setCalc(false)} desmosAllowed={false} />}

      <main id="main" className="mx-auto w-full max-w-3xl flex-1 px-4 py-5">
        {current && (
          <div className="flex flex-col gap-5">
            <div className="flex items-center justify-between">
              <p className="font-semibold">{t("exam.questionOf", { n: number, total: ad.total })}</p>
              <button
                onClick={() => void save(current, { flagged: !current.flagged })}
                aria-pressed={current.flagged}
                className="flex min-h-11 items-center gap-1 rounded-md border border-border px-3 text-sm font-semibold"
              >
                <Bookmark aria-hidden className={`size-4 ${current.flagged ? "fill-current" : ""}`} />
                {current.flagged ? t("gmat.bookmarked") : t("gmat.bookmark")}
              </button>
            </div>
            <QuestionBody q={current.question} tools={{ key: `exam:${id}` }} />
            <AnswerEntry key={`${current.position}-${review}`} q={current.question} value={answer} onChange={(v) => void change(v)} />
            {review && (
              <Button variant="ghost" onClick={() => setOpen(null)}>{t("gmat.backToList")}</Button>
            )}
          </div>
        )}
        {review && open === null && (
          <div className="flex flex-col gap-4">
            <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("gmat.reviewEdit")}</h1>
            <p>
              {t("exam.answeredOf", { n: answered, total: ad.total })}{" "}
              {t(ad.edits_left === 3 ? "gmat.canChange3" : ad.edits_left === 1 ? "gmat.canChangeOne" : "gmat.canChangeN", { n: ad.edits_left })}
            </p>
            <ul className="grid grid-cols-5 gap-2 sm:grid-cols-8">
              {questions.map((x, i) => (
                <li key={x.position}>
                  <button
                    onClick={() => setOpen(x.position)}
                    aria-label={t(x.flagged ? "gmat.cellBookmarked" : "gmat.cell", { n: x.number ?? i + 1 })}
                    className="relative grid min-h-11 w-full place-items-center rounded-md border-2 border-primary bg-muted font-semibold"
                  >
                    {x.number ?? i + 1}
                    {x.flagged && <Bookmark aria-hidden className="absolute -end-1 -top-1 size-4 fill-current" />}
                  </button>
                </li>
              ))}
            </ul>
            {!confirm ? (
              <Button onClick={() => setConfirm(true)}>{t("gmat.finishSection")}</Button>
            ) : (
              <div className="flex flex-col gap-3 rounded-md border border-border p-4">
                <p>{t("gmat.finishNow", { section: sectionName(mod.section, t), left: clock })}</p>
                <Button onClick={finish} disabled={busy}>{t("exam.yesFinish")}</Button>
                <Button variant="ghost" onClick={() => setConfirm(false)}>{t("gmat.keepReviewing")}</Button>
              </div>
            )}
          </div>
        )}
        <ErrorNote message={note} />
      </main>

      {!review && (
        <footer className="pb-safe sticky bottom-0 flex items-center justify-between gap-3 border-t border-border bg-card px-3 pt-2">
          <p className="text-sm text-muted-foreground">
            {left > 0 && ad.total - ad.served > 0
              ? t("gmat.toGo", { n: ad.total - ad.served })
              : t("gmat.last")}
          </p>
          <Button onClick={next} disabled={!answer || busy}>{ad.served === ad.total ? t("gmat.finishReview") : t("exam.next")}</Button>
        </footer>
      )}
    </div>
  );
}
