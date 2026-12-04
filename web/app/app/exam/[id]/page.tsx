"use client";

import { use, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Bookmark, CalculatorIcon, Eye, EyeOff, LogOut, WifiOff } from "lucide-react";
import { ApiError, get, post, type ExamQuestion, type ExamState } from "@/lib/api";
import { enqueue, flush, readQueue } from "@/lib/outbox";
import { leave, startDwell, total } from "@/lib/dwell";
import { AskExaminer } from "@/components/exam/ask-examiner";
import { Calculator } from "@/components/exam/calculator";
import { AnswerEntry, QuestionBody } from "@/components/question-view";
import { Button, ErrorNote, useTabTitle } from "@/components/ui";
import { GmatModule } from "@/components/exam/gmat-module";
import { sectionName } from "@/lib/sections";

const pad = (n: number) => String(n).padStart(2, "0");
function clock(ms: number) {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(s / 60)}:${pad(s % 60)}`;
}

export default function ExamRun({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [state, setState] = useState<ExamState | null>(null);
  useTabTitle("Mock exam");
  const [error, setError] = useState<string | null>(null);
  const [offset, setOffset] = useState(0); // server time minus browser time, in ms
  const [now, setNow] = useState(() => Date.now());
  const [online, setOnline] = useState(true);
  const [pending, setPending] = useState(0);

  const load = useCallback(async () => {
    try {
      const s = await get<ExamState>(`/exams/${id}`);
      setOffset(new Date(s.server_now).getTime() - Date.now());
      setState(s);
      setOnline(true);
    } catch (e) {
      // A mock that does not exist (a bad or old link) or is not this account's: say so plainly,
      // not the generic form message the API's 422/404/403 would otherwise show.
      if (e instanceof ApiError) setError([403, 404, 422].includes(e.status) ? "We could not find this mock exam. It may be an old link, or it belongs to another account." : e.message);
      else setOnline(false);
    }
  }, [id]);

  const sync = useCallback(async () => {
    const r = await flush(id);
    setOnline(!r.offline);
    setPending(readQueue(id).length);
    if (!r.offline) await load();
  }, [id, load]);

  useEffect(() => {
    void sync();
    const tick = setInterval(() => setNow(Date.now()), 500);
    const poll = setInterval(() => void sync(), 15000);
    const back = () => void sync();
    // An installed app (or a phone's browser) put in the background is paused, and on return
    // fires visibilitychange rather than focus: ask the server for the time and state again,
    // so the clock shown is the server's (it kept running while the app was away).
    const shown = () => {
      if (document.visibilityState === "visible") void sync();
    };
    window.addEventListener("online", back);
    window.addEventListener("focus", back);
    document.addEventListener("visibilitychange", shown);
    return () => {
      clearInterval(tick);
      clearInterval(poll);
      window.removeEventListener("online", back);
      window.removeEventListener("focus", back);
      document.removeEventListener("visibilitychange", shown);
    };
  }, [sync]);

  const serverNow = now + offset;

  // When a deadline passes the server moves the exam on by itself; ask it what happened.
  const deadline = state?.module ? new Date(state.module.deadline_at).getTime() : null;
  const breakEnd = state?.break_deadline_at ? new Date(state.break_deadline_at).getTime() : null;
  const due = deadline ?? breakEnd;
  const asked = useRef<number | null>(null);
  useEffect(() => {
    if (due && serverNow > due + 2500 && asked.current !== due) {
      asked.current = due;
      void sync();
    }
  }, [due, serverNow, sync]);

  useEffect(() => {
    if (state && (state.status === "scored" || state.status === "submitted")) {
      window.location.href = `/app/exam/${id}/report`;
    }
  }, [state, id]);

  if (error && !state) {
    return (
      <main id="main" className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-4 px-4 text-center">
        <ErrorNote message={error} />
        <a href="/app/exam" className="font-medium text-primary underline underline-offset-4">Back to mock exams</a>
      </main>
    );
  }
  if (!state) return <p className="p-6">Loading…</p>;
  if (state.status === "abandoned") return <Ended state={state} />;
  if (state.status === "break") {
    return <Break state={state} serverNow={serverNow} onChange={setState} id={id} />;
  }
  if (state.status === "interrupted") {
    return <p className="p-6">This exam was restarted. <a className="underline" href="/app/exam">Back to mocks</a></p>;
  }
  if (!state.module) return <p className="p-6">Loading…</p>;
  if (state.module.adaptive) {
    const ad = state.module.adaptive;
    const left = new Date(state.module.deadline_at).getTime() - serverNow;
    return (
      <GmatModule
        key={`${state.module.section}-${ad.phase}-${ad.served}`}
        id={id}
        state={state}
        left={left}
        clock={clock(left)}
        onState={setState}
        header={<GmatHeader id={id} state={state} left={left} online={online} pending={pending} onState={setState} />}
      />
    );
  }
  return (
    <Module
      key={`${state.module.section}-${state.module.module_no}`}
      id={id}
      state={state}
      serverNow={serverNow}
      online={online}
      pending={pending}
      onState={setState}
      onQueued={sync}
    />
  );
}

function Break({ state, serverNow, onChange, id }: { state: ExamState; serverNow: number; onChange: (s: ExamState) => void; id: string }) {
  const end = new Date(state.break_deadline_at!).getTime();
  const left = end - serverNow;
  const [error, setError] = useState<string | null>(null);
  const mock = state.mode === "mock";
  const upcoming = state.rules?.after_break;
  const next = upcoming ? sectionName(upcoming) : "the next section";
  if (state.break_optional) return <OptionalBreak state={state} serverNow={serverNow} onChange={onChange} id={id} />;
  async function begin() {
    try {
      onChange(await post<ExamState>(`/exams/${id}/math/begin`));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : `Could not start ${next} yet.`);
    }
  }
  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-5 px-4 text-center">
      <h1 className="text-2xl font-bold">Break</h1>
      <p className="text-xs text-muted-foreground">{state.label}</p>
      <p className="text-5xl font-bold tabular-nums" aria-live="off">{left > 0 ? clock(left) : "0:00"}</p>
      <p>
        {left > 0
          ? `Stretch, drink some water, rest your eyes. ${next} starts when the break ends and you press the button.`
          : `Break is over. Press the button when you are ready. ${next} starts by itself a few minutes after the break ends.`}
      </p>
      <ErrorNote message={error} />
      {(left <= 0 || !mock) && (
        <Button onClick={begin}>{left > 0 ? `End break early and begin ${next}` : `Begin ${next}`}</Button>
      )}
      {!mock && left > 0 && (
        <p className="text-sm text-muted-foreground">
          On the real {state.rules?.exam ?? "exam"} nobody can end the scheduled break early. This is practice mode.
        </p>
      )}
      <LeaveButton id={id} onState={onChange} />
      <AskExaminer examId={id} mock={mock} rules={state.rules} />
      <p className="text-xs text-muted-foreground">Ask examiner is for problems with the test, not for the questions.</p>
    </main>
  );
}

/** GMAT: the break is optional. Skipping it keeps the offer open after the next section. */
function OptionalBreak({ state, serverNow, onChange, id }: { state: ExamState; serverNow: number; onChange: (s: ExamState) => void; id: string }) {
  const left = new Date(state.break_deadline_at!).getTime() - serverNow;
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const done = state.sections_done ?? [];
  const upcoming = (state.section_order ?? []).find((s) => !done.includes(s));
  async function begin() {
    setBusy(true);
    try {
      onChange(await post<ExamState>(`/exams/${id}/sections/begin`));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start the next section.");
      setBusy(false);
    }
  }
  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-5 px-4 text-center">
      <h1 className="text-2xl font-bold">Optional break</h1>
      <p className="text-xs text-muted-foreground">{state.label}</p>
      <p className="text-5xl font-bold tabular-nums" aria-live="off">{left > 0 ? clock(left) : "0:00"}</p>
      <p>
        You may take one 10-minute break during the exam. Take it now, or skip it and keep the option
        for after the next section.{upcoming ? ` Next: ${sectionName(upcoming)}.` : ""}
      </p>
      <ErrorNote message={error} />
      <Button onClick={begin} disabled={busy}>{left > 0 ? "Continue to the next section" : "Continue"}</Button>
      <p className="text-sm text-muted-foreground">
        If you do nothing, the next section starts by itself a few minutes after the break ends.
      </p>
      <LeaveButton id={id} onState={onChange} />
    </main>
  );
}

/** The top bar of a GMAT section: section name, the label, the server clock and Leave. */
function GmatHeader({ id, state, left, online, pending, onState }: {
  id: string; state: ExamState; left: number; online: boolean; pending: number; onState: (s: ExamState) => void;
}) {
  const [hide, setHide] = useState(false);
  const alert5 = left <= 5 * 60 * 1000 && left > 0;
  const order = state.section_order ?? [];
  const at = order.indexOf(state.module!.section) + 1;
  return (
    <header className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-x-2 gap-y-1 border-b border-border bg-card px-3 py-2">
      <div className="min-w-0 flex-1 basis-48">
        <p className="text-sm font-semibold">{sectionName(state.module!.section)}{at ? ` (section ${at} of ${order.length})` : ""}</p>
        <p className="text-xs text-muted-foreground">{state.label}</p>
      </div>
      <div className="ml-auto flex shrink-0 items-center gap-1">
        {!online && <span className="flex items-center gap-1 text-sm text-warning"><WifiOff aria-hidden className="size-4" />Offline{pending ? `: ${pending} saved here` : ""}</span>}
        <button onClick={() => setHide(!hide)} aria-label={hide ? "Show timer" : "Hide timer"} className="grid min-h-11 min-w-11 place-items-center">
          {hide && !alert5 ? <Eye aria-hidden /> : <EyeOff aria-hidden />}
        </button>
        {(!hide || alert5) && (
          <span className={`min-w-14 text-lg font-bold tabular-nums ${alert5 ? "text-warning" : ""}`} role="timer" aria-live="off">{clock(left)}</span>
        )}
        <LeaveButton id={id} onState={onState} compact />
      </div>
    </header>
  );
}

function Module({ id, state, serverNow, online, pending, onState, onQueued }: {
  id: string; state: ExamState; serverNow: number; online: boolean; pending: number;
  onState: (s: ExamState) => void; onQueued: () => Promise<void>;
}) {
  const mod = state.module!;
  // Changes made while offline (or before a reload) are still in the outbox: show them again.
  const [questions, setQuestions] = useState<ExamQuestion[]>(() => {
    const queued = readQueue(id).filter((p) => p.body.section === mod.section && p.body.module_no === mod.module_no);
    return mod.questions.map((x) => {
      const p = queued.find((c) => c.position === x.position && c.body.revision > x.revision);
      return p ? { ...x, answer: p.body.answer, flagged: p.body.flagged, eliminated: p.body.eliminated, revision: p.body.revision } : x;
    });
  });
  const [index, setIndex] = useState(0);
  const [view, setView] = useState<"question" | "menu" | "review">("question");
  const [hideTimer, setHideTimer] = useState(false);
  const [calc, setCalc] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [confirm, setConfirm] = useState(false);
  const [confirmRestart, setConfirmRestart] = useState(false);
  // Time on each question, added up over every visit (lib/dwell.ts); feeds the pacing report.
  const dwell = useRef(startDwell(Date.now()));
  const left = new Date(mod.deadline_at).getTime() - serverNow;
  const q = questions[index];
  const alert5 = left <= 5 * 60 * 1000 && left > 0;

  const change = useCallback((patch: Partial<ExamQuestion>) => {
    const cur = questions[index];
    const merged = { ...cur, ...patch, revision: cur.revision + 1 };
    setQuestions(questions.map((x, i) => (i === index ? merged : x)));
    enqueue({
      exam: id,
      position: merged.position,
      body: {
        section: mod.section,
        module_no: mod.module_no,
        answer: merged.answer,
        revision: merged.revision,
        flagged: merged.flagged,
        eliminated: merged.eliminated,
        dwell_ms: total(dwell.current, merged.position, Date.now()),
      },
    });
    void onQueued();
  }, [id, index, questions, mod.section, mod.module_no, onQueued]);

  const go = (i: number) => {
    if (questions[index]) leave(dwell.current, questions[index].position, Date.now());
    setIndex(i);
    setView("question");
  };

  async function finish() {
    setError(null);
    await flush(id); // make sure every answer is on the server first
    try {
      onState(await post<ExamState>(`/exams/${id}/modules/finish`, { section: mod.section, module_no: mod.module_no }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not finish. Check your connection.");
    }
  }
  async function restart() {
    setConfirmRestart(false);
    try {
      const s = await post<ExamState>(`/exams/${id}/restart`);
      window.location.href = `/app/exam/${s.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not restart.");
    }
  }

  const answered = useMemo(() => questions.filter((x) => x.answer).length, [questions]);
  const unanswered = useMemo(() => questions.filter((x) => !x.answer), [questions]);

  return (
    <div className="flex min-h-dvh flex-col bg-background text-foreground">
      {/* Wraps to two rows on a narrow phone so the title never sits under the buttons. */}
      <header className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-x-2 gap-y-1 border-b border-border bg-card px-3 py-2">
        <div className="min-w-0 flex-1 basis-48">
          <p className="text-sm font-semibold">{sectionName(mod.section)}{mod.section.startsWith("session_") ? "" : `, ${state.rules?.unit ?? "Module"} ${mod.module_no}`}</p>
          <p className="text-xs text-muted-foreground">{state.label}</p>
        </div>
        <div className="ml-auto flex shrink-0 items-center gap-1">
          <AskExaminer examId={id} mock={state.mode === "mock"} rules={state.rules} compact />
          {!online && <span className="flex items-center gap-1 text-sm text-warning"><WifiOff aria-hidden className="size-4" />Offline{pending ? `: ${pending} saved here` : ""}</span>}
          <button onClick={() => setHideTimer(!hideTimer)} aria-label={hideTimer ? "Show timer" : "Hide timer"} className="grid min-h-11 min-w-11 place-items-center">
            {hideTimer && !alert5 ? <Eye aria-hidden /> : <EyeOff aria-hidden />}
          </button>
          {(!hideTimer || alert5) && (
            <span className={`min-w-14 text-lg font-bold tabular-nums ${alert5 ? "text-warning" : ""}`} role="timer" aria-live="off">
              {clock(left)}
            </span>
          )}
          <LeaveButton id={id} onState={onState} compact />
          {mod.calculator && (
            <button onClick={() => setCalc(!calc)} aria-label="Calculator" aria-pressed={calc} className="grid min-h-11 min-w-11 place-items-center">
              <CalculatorIcon aria-hidden />
            </button>
          )}
        </div>
      </header>
      {alert5 && <p role="status" className="bg-muted px-3 py-1 text-center text-sm">5 minutes remaining.</p>}
      {calc && <Calculator onClose={() => setCalc(false)} desmosAllowed={state.features?.desmos === true} />}

      <main id="main" className="mx-auto w-full max-w-3xl flex-1 px-4 py-5">
        {view === "question" && q && (
          <div className="flex flex-col gap-5">
            <div className="flex items-center justify-between">
              <p className="font-semibold">Question {q.position} of {questions.length}</p>
              <button
                onClick={() => change({ flagged: !q.flagged })}
                aria-pressed={q.flagged}
                className="flex min-h-11 items-center gap-1 rounded-md border border-border px-3 text-sm font-semibold"
              >
                <Bookmark aria-hidden className={`size-4 ${q.flagged ? "fill-current" : ""}`} />
                {q.flagged ? "Marked for review" : "Mark for review"}
              </button>
            </div>
            <QuestionBody q={q.question} tools={{ key: `exam:${id}` }} />
            <AnswerEntry
              key={q.position}
              q={q.question}
              value={q.answer}
              eliminated={q.eliminated}
              onChange={(v) => change({ answer: v })}
              onEliminate={(l) =>
                change({ eliminated: q.eliminated.includes(l) ? q.eliminated.filter((e) => e !== l) : [...q.eliminated, l] })
              }
            />
          </div>
        )}
        {view === "menu" && (
          <Grid questions={questions} current={index} onPick={go} />
        )}
        {view === "review" && (
          <div className="flex flex-col gap-4">
            <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Review your answers</h1>
            <p className={unanswered.length > 0 ? "font-semibold text-warning" : undefined}>
              {answered} of {questions.length} answered.
              {unanswered.length > 0 && ` Not answered: ${unanswered.map((x) => x.position).join(", ")}.`}
              {" "}You cannot come back to this module after you finish it.
            </p>
            <Grid questions={questions} current={-1} onPick={go} />
            {!confirm ? (
              <Button onClick={() => setConfirm(true)}>Finish module</Button>
            ) : (
              <div className="flex flex-col gap-3 rounded-md border border-border p-4">
                <p>
                  Finish now with {clock(left)} left?
                  {unanswered.length > 0 ? ` ${unanswered.length} ${unanswered.length === 1 ? "question is" : "questions are"} not answered and will count as wrong.` : ""}
                  {" "}You will not be able to return.
                </p>
                {state.mode === "mock" && state.rules?.finish_note && (
                  <p className="text-sm text-muted-foreground">{state.rules.finish_note}</p>
                )}
                <Button onClick={finish}>Yes, finish</Button>
                <Button variant="ghost" onClick={() => setConfirm(false)}>Keep working</Button>
              </div>
            )}
          </div>
        )}
        <ErrorNote message={error} />
      </main>

      {view !== "review" && (
      <footer className="pb-safe sticky bottom-0 flex items-center justify-between gap-2 border-t border-border bg-card px-3 pt-2">
        <Button variant="ghost" disabled={view !== "question" || index === 0} onClick={() => go(index - 1)}>Back</Button>
        <button onClick={() => setView(view === "menu" ? "question" : "menu")} className="min-h-11 rounded-full bg-muted px-4 font-semibold" aria-expanded={view === "menu"}>
          {q?.position} / {questions.length}
          <span className="sr-only">Question {q?.position} of {questions.length}. Open the question list.</span>
        </button>
        {index === questions.length - 1 && view === "question" ? (
          <Button onClick={() => setView("review")}>Review</Button>
        ) : (
          <Button disabled={view !== "question"} onClick={() => go(index + 1)}>Next</Button>
        )}
      </footer>
      )}
      {!confirmRestart ? (
        <button onClick={() => setConfirmRestart(true)} className="mx-auto mb-2 mt-1 min-h-11 px-3 text-sm text-muted-foreground underline">
          Connection trouble? Start this mock again
        </button>
      ) : (
        <div role="alertdialog" aria-label="Start this mock again?" className="mx-3 mb-3 flex flex-col gap-2 rounded-md border border-border bg-card p-4">
          <p className="font-semibold">Start this mock again from the beginning?</p>
          <p className="text-sm">
            This attempt will not count, and you get a new set of questions. You can do this once for each mock,
            and only when something went wrong on your side or ours.
          </p>
          <Button variant="danger" onClick={restart}>Yes, start again</Button>
          <Button variant="ghost" onClick={() => setConfirmRestart(false)}>No, keep going</Button>
        </div>
      )}
    </div>
  );
}

/** Leave the test: either for now (the server clock keeps running) or for good. */
function LeaveButton({ id, onState, compact = false }: { id: string; onState: (s: ExamState) => void; compact?: boolean }) {
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState<"choose" | "end">("choose");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = dialog.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  const close = () => {
    setOpen(false);
    setStep("choose");
    setError(null);
  };
  async function leaveForNow() {
    setBusy(true);
    await flush(id); // answers still waiting in this browser go to the server first
    window.location.href = "/app/exam";
  }
  async function endTest() {
    setBusy(true);
    setError(null);
    await flush(id);
    try {
      onState(await post<ExamState>(`/exams/${id}/abandon`));
      close();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not end the test. Check your connection.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className={compact ? "flex min-h-11 items-center gap-1 rounded-md px-2 text-sm font-semibold" : "mx-auto min-h-11 text-sm underline"}
        aria-haspopup="dialog"
        aria-label="Leave the test"
      >
        {compact && <LogOut aria-hidden className="size-4" />}
        {compact ? <span className="hidden min-[420px]:inline">Leave</span> : "Leave the test"}
      </button>
      <dialog
        ref={dialog}
        onClose={close}
        aria-labelledby="leave-title"
        className="m-auto w-[min(28rem,calc(100vw-2rem))] rounded-md border border-border bg-card p-5 text-left text-foreground backdrop:bg-black/60"
      >
        {step === "choose" ? (
          <div className="flex flex-col gap-3">
            <h2 id="leave-title" className="text-xl font-bold">Leave the test?</h2>
            <p>
              <strong>Leave for now:</strong> your answers are saved and you can come back from your home screen.
              The timer keeps running while you are away, just like on test day, so come back before it runs out.
            </p>
            <p>
              <strong>End the test:</strong> stop for good. This attempt will not be scored and will not count
              toward your progress. You can start a new mock any time.
            </p>
            <ErrorNote message={error} />
            <Button onClick={leaveForNow} disabled={busy}>Leave for now</Button>
            <Button variant="danger" onClick={() => setStep("end")} disabled={busy}>End the test</Button>
            <Button variant="ghost" onClick={close} disabled={busy}>Keep going</Button>
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            <h2 id="leave-title" className="text-xl font-bold">End the test for good?</h2>
            <p>You will not be able to come back to it, and it will not get a score.</p>
            <ErrorNote message={error} />
            <Button variant="danger" onClick={endTest} disabled={busy}>Yes, end the test</Button>
            <Button variant="ghost" onClick={() => setStep("choose")} disabled={busy}>Go back</Button>
          </div>
        )}
      </dialog>
    </>
  );
}

function Ended({ state }: { state: ExamState }) {
  return (
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-4 px-4 text-center">
      <h1 className="text-2xl font-bold">Test ended</h1>
      <p>
        You answered {state.answered ?? 0} question{state.answered === 1 ? "" : "s"} before you left. This attempt
        was not scored and does not count toward your progress.
      </p>
      <a href="/app/exam" className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
        Back to mocks
      </a>
    </main>
  );
}

function Grid({ questions, current, onPick }: { questions: ExamQuestion[]; current: number; onPick: (i: number) => void }) {
  return (
    <div>
      <ul className="grid grid-cols-6 gap-2 sm:grid-cols-9">
        {questions.map((x, i) => (
          <li key={x.position}>
            <button
              onClick={() => onPick(i)}
              aria-label={`Question ${x.position}, ${x.answer ? "answered" : "not answered"}${x.flagged ? ", marked for review" : ""}`}
              className={`relative grid min-h-11 w-full place-items-center rounded-md border-2 font-semibold ${
                x.answer ? "border-primary bg-muted" : "border-dashed border-border"
              } ${i === current ? "ring-2 ring-ring" : ""}`}
            >
              {x.position}
              {x.flagged && <Bookmark aria-hidden className="absolute -right-1 -top-1 size-4 fill-current" />}
            </button>
          </li>
        ))}
      </ul>
      <p className="mt-3 text-sm text-muted-foreground">Solid border: answered. Dashed: not answered. Bookmark: marked for review.</p>
    </div>
  );
}
