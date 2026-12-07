"use client";

import { use, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { ApiError, get, post, put, type PracticeItem, type PracticeSet, type TrapCard } from "@/lib/api";
import { AnswerEntry, QuestionBody } from "@/components/question-view";
import { RichText } from "@/components/rich-text";
import { Bar, Ring } from "@/components/progress";
import { TutorPanel } from "@/components/tutor-panel";
import { SafetyCard } from "@/components/traps";
import { Button, Card, ErrorNote, useTabTitle } from "@/components/ui";
import { learningPath, sectionPace, skillName } from "@/lib/catalogue";
import { sectionName } from "@/lib/sections";
import { levelNote, levelTag } from "@/lib/practice-level";
import { useCurrentStudent } from "@/lib/current-student";
import { correctAnswerText } from "@/lib/answer-text";

type Summary = {
  total: number;
  answered: number;
  correct: number;
  by_skill: Record<string, { answered: number; correct: number; total: number }>;
  pace?: { median_seconds: number | null; target_seconds: number | null; timed: boolean };
};

/** Seconds per question the real test allows in a section (same rule as the server's pace-v1). */
const testPace = (set: PracticeSet, section: string) =>
  sectionPace(typeof set.selection?.exam === "string" ? set.selection.exam : "sat", section) ?? 80;

/** Explanation split into short steps the student reveals one at a time. */
function steps(text: string): string[] {
  const parts = text.split(/(?<=[.!?])\s+(?=[A-Z0-9(])/).map((p) => p.trim()).filter(Boolean);
  return parts.length ? parts : [text];
}

export default function PracticeRun({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [set, setSet] = useState<PracticeSet | null>(null);
  useTabTitle(set ? setTitle(set) : "Practice");
  const [index, setIndex] = useState(0);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [shownAt, setShownAt] = useState(() => Date.now());
  const [revealed, setRevealed] = useState(1);
  const [busy, setBusy] = useState(false);
  const [confidence, setConfidence] = useState<Confidence | null>(null);
  const [safety, setSafety] = useState<{ position: number; kind: "trap" | "routine"; card: TrapCard } | null>(null);

  useEffect(() => {
    get<PracticeSet>(`/practice-sets/${id}`)
      .then((s) => {
        setSet(s);
        const firstOpen = s.items.findIndex((i) => !i.answered);
        setIndex(firstOpen === -1 ? 0 : firstOpen);
      })
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load this set."));
  }, [id]);

  const item: PracticeItem | undefined = set?.items[index];
  const last = !!set && index === set.items.length - 1;
  // Letter keys pick an answer only for plain one-of-four choice questions.
  const isMc = item?.question.answer_type === "multiple_choice";

  // After a miss, the server names the trap the chosen option set (or the safe-answer routine).
  const missedAt = item?.answered && item.correct === false ? item.position : null;
  useEffect(() => {
    if (missedAt === null) return;
    let live = true;
    get<{ kind: "trap" | "routine" | null; card: TrapCard | null }>(`/practice-sets/${id}/items/${missedAt}/safety-card`)
      .then((r) => {
        if (live && r.kind && r.card) setSafety({ position: missedAt, kind: r.kind, card: r.card });
      })
      .catch(() => undefined); // the card is extra help; the explanation still shows without it
    return () => {
      live = false;
    };
  }, [id, missedAt]);

  // On a phone the result lands below the fold: bring it into view once it is on the page.
  const feedbackRef = useRef<HTMLDivElement>(null);
  const [justChecked, setJustChecked] = useState<number | null>(null);
  useEffect(() => {
    if (justChecked === null) return;
    feedbackRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    setJustChecked(null);
  }, [justChecked]);

  const check = useCallback(async () => {
    if (!set || !item || item.answered || !draft || busy) return;
    setError(null);
    setBusy(true);
    try {
      const r = await put<{ correct: boolean; your_answer: string; feedback: PracticeItem["feedback"] }>(
        `/practice-sets/${id}/items/${item.position}`,
        { answer: draft, time_ms: Date.now() - shownAt, ...(confidence ? { confidence } : {}) },
      );
      setRevealed(1);
      setSet({
        ...set,
        items: set.items.map((i) =>
          i.position === item.position
            ? { ...i, answered: true, your_answer: r.your_answer, correct: r.correct, confidence, feedback: r.feedback }
            : i,
        ),
      });
      setJustChecked(item.position);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save that answer.");
    } finally {
      setBusy(false);
    }
  }, [set, item, draft, busy, id, shownAt, confidence]);

  const next = useCallback(async () => {
    if (!set) return;
    if (last) {
      setSummary(await post<Summary>(`/practice-sets/${id}/finish`));
    } else {
      setIndex(index + 1);
      setDraft("");
      setConfidence(null);
      setRevealed(1);
      setShownAt(Date.now());
    }
  }, [set, last, id, index]);

  // Keyboard: A to D pick a choice, Enter checks or moves on. Ignored while typing in a box.
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const t = e.target as HTMLElement;
      if (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || e.metaKey || e.ctrlKey) return;
      if (!item) return;
      const k = e.key.toUpperCase();
      if (isMc && !item.answered && "ABCD".includes(k) && k.length === 1) setDraft(k);
      if (e.key === "Enter") {
        e.preventDefault();
        if (item.answered) void next();
        else void check();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [item, isMc, check, next]);

  // Prefer the question's own worked steps; otherwise split the written explanation.
  const explanation = useMemo(
    () => (item?.feedback?.solution_steps?.length ? item.feedback.solution_steps : steps(item?.feedback?.explanation ?? "")),
    [item?.feedback],
  );

  if (error && !set) return <ErrorNote message={error} />;
  if (!set || !item) return <p>Loading…</p>;
  if (summary) return <Done summary={summary} studentSet={set} />;

  const q = item.question;
  const answeredCount = set.items.filter((i) => i.answered).length;
  const correctCount = set.items.filter((i) => i.correct).length;
  const frontier = set.items.findIndex((i) => !i.answered);
  const go = (i: number) => {
    setIndex(i);
    setDraft("");
    setConfidence(null);
    setRevealed(1);
    setShownAt(Date.now());
  };
  // Before checking, the button stays in reach at the bottom; once the answer is shown it sits
  // in the page right under the explanation, so it never covers it.
  const actionBar = (
  <div data-action-bar={item.answered ? undefined : ""} className={item.answered ? "py-1" : "sticky bottom-[4.75rem] z-10 -mx-4 bg-background/90 px-4 py-2 backdrop-blur sm:-mx-6 sm:px-6 md:bottom-0"}>
    {item.answered && frontier > index + 1 ? (
      <Button className="w-full" onClick={() => go(frontier)}>Back to question {frontier + 1}</Button>
    ) : item.answered ? (
      <Button className="w-full" onClick={next}>{last ? "Finish" : "Next question"}</Button>
    ) : (
      <Button className="w-full" onClick={check} disabled={!draft || busy}>
        {busy ? "Checking…" : "Check answer"}
      </Button>
    )}
    <p className="mt-1 hidden text-center text-xs text-muted-foreground sm:block">
      Tip: press A to D to choose and Enter to continue.
    </p>
  </div>
  );
  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-col gap-3 rounded-[var(--radius-lg)] bg-card p-4">
        <div className="flex items-baseline justify-between gap-3">
          <p className="eyebrow text-primary">{setTitle(set)}</p>
          <p className="text-xs tabular-nums text-muted-foreground">{correctCount} correct of {answeredCount} answered</p>
        </div>
        <p className="font-display text-2xl text-heading" aria-live="polite">
          Question {index + 1} <span className="text-muted-foreground">of {set.items.length}</span>
        </p>
        <Bar value={answeredCount} max={set.items.length} label="Questions answered" />
        {set.selection?.timed === true && !item.answered && (
          <PaceClock key={item.position} since={shownAt} target={testPace(set, q.section)} />
        )}
        <QuestionNav items={set.items} index={index} frontier={frontier} onGo={go} />
        {levelNote(set.selection, set.items.length) && (
          <p className="text-xs text-muted-foreground">{levelNote(set.selection, set.items.length)}</p>
        )}
      </div>
      {q.unreviewed && (
        <p className="rounded-md bg-accent px-3 py-2 text-sm font-medium text-accent-foreground">
          Draft question, not yet approved by a reviewer. Private testing only.
        </p>
      )}
      <QuestionBody q={q} tools={{ key: `practice:${id}` }} />
      <AnswerEntry
        key={item.position}
        q={q}
        value={item.answered ? (item.your_answer ?? null) : draft || null}
        disabled={item.answered}
        correct={item.answered ? item.feedback?.correct_answer : undefined}
        onChange={(v) => setDraft(v ?? "")}
      />
      {!item.answered && draft && <ConfidencePicker value={confidence} onPick={setConfidence} />}
      <ErrorNote message={error} />
      {item.answered && (
        <div ref={feedbackRef} className="scroll-mb-32 scroll-mt-24">
        <Card className="animate-rise flex flex-col gap-3">
          <p className="flex items-center gap-2 font-display text-2xl leading-[0.95]" role="status">
            {item.correct ? (
              <>
                <CheckCircle2 aria-hidden className="animate-pop text-success" /> Correct
              </>
            ) : (
              <>
                <XCircle aria-hidden className="text-danger" /> Not quite. The answer is {correctAnswerText(q, item.feedback?.correct_answer)}.
              </>
            )}
          </p>
          {!item.correct && item.confidence === "sure" && (
            <p className="rounded-md bg-accent px-3 py-2 text-sm font-medium text-accent-foreground">
              You were sure about this one, so it is worth a second look. Mistakes we feel sure about
              are the ones that stick best once we see why.
            </p>
          )}
          {!item.correct && safety?.position === item.position && (
            <SafetyCard
              card={safety.card}
              intro={safety.kind === "trap" ? `You fell for a trap` : "Stay safe next time"}
            />
          )}
          {explanation.slice(0, revealed).map((line, i) => (
            <RichText key={i} text={line} math={q.section === "math" || q.section === "quantitative_reasoning"} className="animate-rise" />
          ))}
          {revealed < explanation.length && (
            <div className="flex gap-2">
              <Button variant="ghost" onClick={() => setRevealed(revealed + 1)}>Show next step</Button>
              <button className="min-h-11 px-2 text-sm font-semibold underline" onClick={() => setRevealed(explanation.length)}>
                Show all
              </button>
            </div>
          )}
        </Card>
        </div>
      )}
      {item.answered && actionBar}
      <TutorPanel key={`${item.position}-${item.answered}`} setId={id} position={item.position} answered={item.answered} />
      {!item.answered && actionBar}
    </div>
  );
}

/** A clock for timed sets: time on this question against the test's pace. Display only. */
function PaceClock({ since, target }: { since: number; target: number }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(t);
  }, []);
  const secs = Math.max(0, Math.floor((now - since) / 1000));
  const over = secs > target;
  const tone = secs <= target * 0.8 ? "bg-success" : !over ? "bg-warning" : "bg-danger";
  return (
    <div className="flex items-center gap-3" role="timer" aria-label={`${secs} seconds on this question; test pace is about ${target} seconds`}>
      <span className={`font-display text-xl tabular-nums ${over ? "text-danger" : "text-heading"}`}>
        {Math.floor(secs / 60)}:{String(secs % 60).padStart(2, "0")}
      </span>
      <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted" aria-hidden>
        <span className={`block h-full rounded-full transition-[width] duration-500 ${tone}`} style={{ width: `${Math.min(100, (secs / target) * 100)}%` }} />
      </span>
      <span className="text-xs text-muted-foreground">{over ? "Over test pace: pick your best answer and move on" : `Test pace ${target} s`}</span>
    </div>
  );
}

/** What this set is, from the selection the server stored when it was made. */
function setTitle(set: PracticeSet): string {
  const tag = levelTag(set.selection);
  return tag ? `${baseTitle(set)} · ${tag}` : baseTitle(set);
}

function baseTitle(set: PracticeSet): string {
  const sel = set.selection ?? {};
  if (typeof sel.unit_id === "string") {
    const unit = learningPath.subjects.flatMap((s) => s.units).find((u) => u.id === sel.unit_id);
    return unit ? `Unit check · ${unit.title}` : "Unit check";
  }
  if (typeof sel.exercise_id === "string") return `Video practice · ${typeof sel.skill_id === "string" ? skillName(sel.skill_id) : ""}`;
  if (typeof sel.daily === "string") return "Daily set";
  if (sel.timed === true) return `Timed · ${typeof sel.skill_id === "string" ? skillName(sel.skill_id) : typeof sel.section === "string" ? sectionName(sel.section) : "Mixed"}`;
  if (typeof sel.skill_id === "string") return skillName(sel.skill_id);
  if (typeof sel.section === "string") return `${sectionName(sel.section)} practice`;
  return "Mixed practice";
}

/**
 * One dot per question: green if right, red if missed, outlined for the current one. Answered
 * questions can be opened again to re-read the explanation; the next open question is reachable;
 * later ones unlock in order (the first answer to each question is final).
 */
function QuestionNav({ items, index, frontier, onGo }: { items: PracticeItem[]; index: number; frontier: number; onGo: (i: number) => void }) {
  return (
    <nav aria-label="Questions in this set">
      <ol className="flex flex-wrap gap-1.5">
        {items.map((it, i) => {
          const open = it.answered || i === frontier;
          const state = it.answered ? (it.correct ? "correct" : "missed") : i === frontier ? "next" : "locked";
          return (
            <li key={it.position}>
              <button
                onClick={() => onGo(i)}
                disabled={!open}
                aria-current={i === index ? "step" : undefined}
                aria-label={`Question ${i + 1}: ${{ correct: "correct", missed: "missed", next: "not answered yet", locked: "locked" }[state]}`}
                className={`grid size-8 place-items-center rounded-full text-xs font-bold sm:size-9 tabular-nums transition-transform ${
                  state === "correct" ? "bg-success text-background" : state === "missed" ? "bg-danger text-background" : state === "next" ? "border-2 border-primary text-heading" : "bg-muted text-muted-foreground"
                } ${i === index ? "scale-110 ring-2 ring-heading ring-offset-2 ring-offset-card" : ""} disabled:cursor-not-allowed`}
              >
                {i + 1}
              </button>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

type Confidence = "sure" | "think" | "guess";
const CONFIDENCE: { value: Confidence; label: string }[] = [
  { value: "sure", label: "Sure" },
  { value: "think", label: "Think so" },
  { value: "guess", label: "Guessing" },
];

// Optional one-tap confidence before checking. A study aid only: it never changes marking.
function ConfidencePicker({ value, onPick }: { value: Confidence | null; onPick: (c: Confidence | null) => void }) {
  return (
    <div role="group" aria-label="How sure are you? (optional)" className="flex flex-wrap items-center gap-2">
      <span className="text-sm text-muted-foreground">How sure are you?</span>
      {CONFIDENCE.map((c) => (
        <button
          key={c.value}
          type="button"
          aria-pressed={value === c.value}
          onClick={() => onPick(value === c.value ? null : c.value)}
          className={`min-h-11 rounded-full border px-4 text-sm font-semibold ${
            value === c.value ? "border-primary bg-primary text-primary-foreground" : "border-border"
          }`}
        >
          {c.label}
        </button>
      ))}
    </div>
  );
}

function Done({ summary }: { summary: Summary; studentSet: PracticeSet }) {
  const pct = summary.total ? Math.round((summary.correct / summary.total) * 100) : 0;
  const student = useCurrentStudent();
  const area = student ? `/app/s/${student.id}` : null;
  // The skill in this set that went worst, if any were missed: its lesson is the next step.
  const weakest = Object.entries(summary.by_skill)
    .filter(([, v]) => v.correct < v.total)
    .sort(([, a], [, b]) => a.correct / a.total - b.correct / b.total)[0]?.[0];
  return (
    <div className="flex flex-col items-center gap-5 text-center">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">Set done</h1>
      <Ring value={summary.correct} max={summary.total} size={160}>
        <p className="font-display text-4xl font-light tabular-nums">{pct}%</p>
        <p className="text-sm text-muted-foreground">{summary.correct} of {summary.total}</p>
      </Ring>
      {summary.answered < summary.total && (
        <p className="text-muted-foreground">{summary.total - summary.answered} left unanswered.</p>
      )}
      {summary.pace?.median_seconds != null && summary.pace.target_seconds != null && (
        <Card className="w-full text-start">
          <p className="eyebrow text-primary">Your pace</p>
          <p className="font-display text-3xl text-heading">
            {summary.pace.median_seconds} s <span className="text-muted-foreground">a question</span>
          </p>
          <p className="text-sm text-muted-foreground">
            {summary.pace.median_seconds > summary.pace.target_seconds
              ? `The test allows about ${summary.pace.target_seconds} s. Try a timed set on these skills to close the gap.`
              : pct >= 70
                ? `Within the test's pace of about ${summary.pace.target_seconds} s. Keep accuracy up at this speed.`
                : `The test allows about ${summary.pace.target_seconds} s, so you have time in hand. Slow down, read each question to the end, and aim for accuracy first.`}
          </p>
        </Card>
      )}
      <Card className="w-full text-start">
        <h2 className="mb-3 font-display text-2xl leading-[0.95]">By skill</h2>
        <ul className="flex flex-col gap-3">
          {Object.entries(summary.by_skill).map(([skill, v]) => (
            <li key={skill} className="flex flex-col gap-1">
              <div className="flex justify-between text-sm">
                <span>{skillName(skill)}</span>
                <span className="tabular-nums">{v.correct}/{v.total}</span>
              </div>
              <Bar value={v.correct} max={v.total} label={`${skillName(skill)} correct`} />
            </li>
          ))}
        </ul>
      </Card>
      <div className="flex w-full flex-col gap-2">
        {summary.correct < summary.answered && (
          <p className="text-sm text-muted-foreground">
            Questions you missed are now flashcards, so they come back until they stick.
          </p>
        )}
        {area && weakest && (
          <a href={`${area}/lessons/LESSON-${weakest}`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
            Read the lesson: {skillName(weakest)}
          </a>
        )}
        <a href={area ? `${area}/practice` : "/app/practice"} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
          Another set
        </a>
        {area && (
          <div className="flex flex-wrap justify-center gap-x-5 gap-y-1">
            <a href={`${area}/lessons`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">Your learning path</a>
            <a href={`${area}/cards`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">Review flashcards</a>
            <a href={`${area}/skills`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">Skill map</a>
            <a href={area} className="inline-flex min-h-11 items-center font-semibold text-primary underline">Home</a>
          </div>
        )}
      </div>
    </div>
  );
}
