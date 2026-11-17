"use client";

import { use, useEffect, useMemo, useRef, useState } from "react";
import { Check, Copy, PenLine, Shuffle, Timer } from "lucide-react";
import { ApiError, get } from "@/lib/api";
import { PageTitle } from "@/components/app-nav";
import { useCourse } from "@/components/course";
import { Button, Card, ErrorNote, plural } from "@/components/ui";

type Prompt = { prompt_id: string; skill_id: string; claim: string; instruction: string; unreviewed: boolean };
type WritingTask = { exam: string; task: string; minutes: number; prompts: Prompt[]; self_check: string[] };
type Stage = "choose" | "write" | "check";

const clock = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
const words = (t: string) => (t.trim() ? t.trim().split(/\s+/).length : 0);

/**
 * Timed essay practice (the GRE's Analyze an Issue). The essay never leaves this page: it is not
 * sent to the server, saved or marked, so there is nothing to keep about it. The timer is a
 * practice aid on this device, not an exam clock, and the list at the end is a self-check, not a
 * score.
 */
export default function Writing({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const course = useCourse();
  const [task, setTask] = useState<WritingTask | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [index, setIndex] = useState(0);
  const [stage, setStage] = useState<Stage>("choose");
  const [essay, setEssay] = useState("");
  const [left, setLeft] = useState(0);
  const [ticked, setTicked] = useState<Set<number>>(new Set());
  const [copied, setCopied] = useState(false);
  const endsAt = useRef(0);
  // A course without an essay task (the SAT, the GMAT) is sent to the course that has one.
  const exam = course.exam === "sat" || course.exam === "gmat" ? "gre" : course.exam;

  useEffect(() => {
    get<WritingTask>(`/students/${id}/writing?exam=${exam}`)
      .then((t) => {
        setTask(t);
        setIndex(Math.floor(Math.random() * t.prompts.length));
      })
      .catch((e) => setError(e instanceof ApiError && e.status === 404 ? "There is no essay task for this course." : "Could not load the essay prompts."));
  }, [id, exam]);

  useEffect(() => {
    if (stage !== "write") return;
    const tick = () => {
      const s = Math.max(0, Math.round((endsAt.current - Date.now()) / 1000));
      setLeft(s);
      if (s === 0) setStage("check");
    };
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [stage]);

  // Leaving the page loses the essay, so ask first while there is one.
  useEffect(() => {
    if (stage === "choose" || !essay.trim()) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [stage, essay]);

  const prompt = task?.prompts[index];
  const count = useMemo(() => words(essay), [essay]);

  if (!task || !prompt) {
    return (
      <div className="flex flex-col gap-5">
        <PageTitle back={{ label: "Practice", href: `/app/s/${id}/practice` }} title="Essay practice" />
        {error ? <ErrorNote message={error} /> : <p>Loading…</p>}
      </div>
    );
  }

  const start = () => {
    endsAt.current = Date.now() + task.minutes * 60_000;
    setEssay("");
    setTicked(new Set());
    setCopied(false);
    setStage("write");
  };
  const another = () => setIndex((i) => (i + 1 + Math.floor(Math.random() * (task.prompts.length - 1))) % task.prompts.length);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(essay);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  };
  const toggle = (i: number) =>
    setTicked((old) => {
      const next = new Set(old);
      if (next.has(i)) next.delete(i);
      else next.add(i);
      return next;
    });

  const PromptCard = (
    <Card className="flex flex-col gap-3">
      <p className="eyebrow text-primary">{task.task}{prompt.unreviewed ? " · draft prompt" : ""}</p>
      <p className="font-display text-2xl leading-tight text-heading">{prompt.claim}</p>
      <p className="text-muted-foreground">{prompt.instruction}</p>
    </Card>
  );

  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: "Practice", href: `/app/s/${id}/practice?course=${exam}` }} title="Essay practice" eyebrow="GRE Analytical Writing">
        One {task.minutes}-minute essay, as on test day: a claim, an instruction, and a plain box to type in.
      </PageTitle>
      <ErrorNote message={error} />

      {stage === "choose" && (
        <>
          {PromptCard}
          <div className="flex flex-col gap-3 sm:flex-row">
            <Button onClick={start}><Timer aria-hidden className="mr-2 inline size-5" />Start the {task.minutes} minutes</Button>
            <Button variant="ghost" onClick={another}><Shuffle aria-hidden className="mr-2 inline size-5" />Another prompt</Button>
          </div>
          <Card className="flex flex-col gap-2 text-sm text-muted-foreground">
            <p><span className="font-semibold text-heading">How to use the time.</span> Plan for 5 minutes, write for about 22, and keep 3 to proofread. There is no spell-check on the real test, so none here.</p>
            <p>Your essay stays on this device. We do not save it, send it anywhere or mark it. Copy it at the end if you want to keep it.</p>
            <a className="font-semibold text-primary underline underline-offset-4" href={`/app/s/${id}/lessons/LESSON-GRE-AW-01`}>Read the essay lesson first</a>
          </Card>
        </>
      )}

      {stage === "write" && (
        <>
          {PromptCard}
          <div className="sticky top-2 z-10 flex items-center justify-between gap-3 rounded-full bg-heading px-5 py-2 text-background" role="timer" aria-live="off">
            <span className="flex items-center gap-2 font-semibold tabular-nums"><Timer aria-hidden className="size-5" />{clock(left)} left</span>
            <span className="text-sm tabular-nums">{plural(count, "word")}</span>
          </div>
          <label className="flex flex-col gap-2">
            <span className="sr-only">Your essay</span>
            <textarea
              value={essay}
              onChange={(e) => setEssay(e.target.value)}
              spellCheck={false}
              autoCorrect="off"
              autoCapitalize="sentences"
              autoFocus
              rows={18}
              placeholder="Start with your position, then your reasons."
              className="min-h-[50vh] w-full rounded-[var(--radius-md)] border border-border bg-background p-4 text-lg leading-relaxed text-heading"
            />
          </label>
          <Button onClick={() => setStage("check")}>I have finished</Button>
        </>
      )}

      {stage === "check" && (
        <>
          {PromptCard}
          <Card className="flex flex-col gap-3">
            <h2 className="flex items-center gap-2 font-display text-2xl leading-[0.95]"><PenLine aria-hidden className="size-6 text-primary" />Check your essay</h2>
            <p className="text-sm text-muted-foreground">
              {left === 0 ? "Time is up. " : ""}You wrote {plural(count, "word")}. Read your essay once more and tick what is true of it. This is a self-check, not a score.
            </p>
            <ul className="flex flex-col gap-2">
              {task.self_check.map((line, i) => (
                <li key={i}>
                  <label className="flex items-start gap-3 rounded-md border border-border bg-card px-3 py-2">
                    <input type="checkbox" className="mt-1 size-5 shrink-0" checked={ticked.has(i)} onChange={() => toggle(i)} />
                    <span>{line}</span>
                  </label>
                </li>
              ))}
            </ul>
            <p className="font-semibold text-heading" aria-live="polite">
              {ticked.size} of {task.self_check.length} ticked.{" "}
              <span className="font-normal text-muted-foreground">
                {ticked.size === task.self_check.length
                  ? "That is the shape readers look for. Try a different instruction type next."
                  : "Each line you could not tick is the thing to practise in your next essay."}
              </span>
            </p>
          </Card>
          <Card className="flex flex-col gap-3">
            <h2 className="font-display text-2xl leading-[0.95]">Your essay</h2>
            <p className="max-h-80 overflow-y-auto whitespace-pre-wrap rounded-md bg-muted p-4 leading-relaxed">{essay || "You did not write anything this time."}</p>
            <div className="flex flex-col gap-3 sm:flex-row">
              {essay.trim() && (
                <Button variant="ghost" onClick={copy}>
                  {copied ? <Check aria-hidden className="mr-2 inline size-5" /> : <Copy aria-hidden className="mr-2 inline size-5" />}
                  {copied ? "Copied" : "Copy my essay"}
                </Button>
              )}
              <Button onClick={() => { another(); setStage("choose"); }}>Try another prompt</Button>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
