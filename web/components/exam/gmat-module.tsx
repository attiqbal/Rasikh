"use client";

import { useEffect, useRef, useState } from "react";
import { Bookmark, CalculatorIcon } from "lucide-react";
import { ApiError, get, post, put, type ExamQuestion, type ExamState } from "@/lib/api";
import { enqueue, flush } from "@/lib/outbox";
import { CALCULATOR_SECTIONS, sectionName } from "@/lib/sections";
import { AnswerEntry, QuestionBody } from "@/components/question-view";
import { AskExaminer } from "@/components/exam/ask-examiner";
import { Calculator } from "@/components/exam/calculator";
import { Button, ErrorNote } from "@/components/ui";

const REASONS: Record<string, string> = {
  locked: "Answers are locked until the last question. You can change up to 3 in the review.",
  edit_limit: "You have used all 3 answer changes for this section.",
  stale: "A newer change to this answer is already saved.",
};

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
      else setNote(REASONS[r.reason ?? ""] ?? "That change was not saved.");
      return r;
    } catch (e) {
      if (e instanceof ApiError) {
        setNote(e.message);
        return null;
      }
      enqueue({ exam: id, position: q.position, body }); // offline: kept and sent when back
      setQuestions((all) => all.map((x) => (x.position === q.position ? merged : x)));
      setNote("You are offline. Your answer is kept here and sent when the connection is back.");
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
        setNote(e instanceof ApiError ? e.message : "Could not move on. Check your connection and try again.");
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
      setNote(e instanceof ApiError ? e.message : "Could not finish. Check your connection.");
      setBusy(false);
    }
  }

  const answered = questions.filter((x) => x.answer).length;
  const number = current?.number ?? ad.served;
  return (
    <div className="flex min-h-dvh flex-col bg-background text-foreground">
      {header}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-3 py-1 text-sm">
        <span>
          {review ? `Review: ${ad.edits_left} of 3 answer changes left` : `Question ${ad.served} of ${ad.total}`}
        </span>
        <span className="flex items-center gap-1">
          <AskExaminer examId={id} mock={state.mode === "mock"} compact />
          {CALCULATOR_SECTIONS.includes(mod.section) && (
            <button onClick={() => setCalc(!calc)} aria-label="Calculator" aria-pressed={calc} className="grid min-h-11 min-w-11 place-items-center">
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
              <p className="font-semibold">Question {number} of {ad.total}</p>
              <button
                onClick={() => void save(current, { flagged: !current.flagged })}
                aria-pressed={current.flagged}
                className="flex min-h-11 items-center gap-1 rounded-md border border-border px-3 text-sm font-semibold"
              >
                <Bookmark aria-hidden className={`size-4 ${current.flagged ? "fill-current" : ""}`} />
                {current.flagged ? "Bookmarked" : "Bookmark"}
              </button>
            </div>
            <QuestionBody q={current.question} tools={{ key: `exam:${id}` }} />
            <AnswerEntry key={`${current.position}-${review}`} q={current.question} value={answer} onChange={(v) => void change(v)} />
            {review && (
              <Button variant="ghost" onClick={() => setOpen(null)}>Back to the review list</Button>
            )}
          </div>
        )}
        {review && open === null && (
          <div className="flex flex-col gap-4">
            <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Review and edit</h1>
            <p>
              {answered} of {ad.total} answered. Open any question to look at it again. You can change
              up to {ad.edits_left === 3 ? "3 answers" : `${ad.edits_left} more answer${ad.edits_left === 1 ? "" : "s"}`} before
              you finish the section or the time runs out.
            </p>
            <ul className="grid grid-cols-5 gap-2 sm:grid-cols-8">
              {questions.map((x, i) => (
                <li key={x.position}>
                  <button
                    onClick={() => setOpen(x.position)}
                    aria-label={`Question ${x.number ?? i + 1}${x.flagged ? ", bookmarked" : ""}`}
                    className="relative grid min-h-11 w-full place-items-center rounded-md border-2 border-primary bg-muted font-semibold"
                  >
                    {x.number ?? i + 1}
                    {x.flagged && <Bookmark aria-hidden className="absolute -right-1 -top-1 size-4 fill-current" />}
                  </button>
                </li>
              ))}
            </ul>
            {!confirm ? (
              <Button onClick={() => setConfirm(true)}>Finish section</Button>
            ) : (
              <div className="flex flex-col gap-3 rounded-md border border-border p-4">
                <p>Finish {sectionName(mod.section)} now with {clock} left? You will not be able to return.</p>
                <Button onClick={finish} disabled={busy}>Yes, finish</Button>
                <Button variant="ghost" onClick={() => setConfirm(false)}>Keep reviewing</Button>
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
              ? `${ad.total - ad.served} to go after this one. You cannot come back until the review.`
              : "This is the last question."}
          </p>
          <Button onClick={next} disabled={!answer || busy}>{ad.served === ad.total ? "Finish and review" : "Next"}</Button>
        </footer>
      )}
    </div>
  );
}
