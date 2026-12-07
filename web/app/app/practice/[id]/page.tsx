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
import { isLevel, levelNoteKey } from "@/lib/practice-level";
import { useCurrentStudent } from "@/lib/current-student";
import { correctAnswerText } from "@/lib/answer-text";
import { useT } from "@/components/i18n-provider";
import type { T } from "@/lib/i18n";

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
  // Arabic sentences end in . ! or ؟ and start with an Arabic letter (WS1).
  const parts = text.split(/(?<=[.!?؟])\s+(?=[A-Z0-9(\u0600-\u06FF])/).map((p) => p.trim()).filter(Boolean);
  return parts.length ? parts : [text];
}

export default function PracticeRun({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [set, setSet] = useState<PracticeSet | null>(null);
  const t = useT();
  useTabTitle(set ? setTitle(set, t) : t("nav.practice"));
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
      .catch((e) => setError(e instanceof ApiError ? e.message : t("practice.loadFailed")));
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
      setError(e instanceof ApiError ? e.message : t("practice.saveFailed"));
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
      // On an Arabic keyboard the letters of choices أ ب ج د pick A to D too (WS1).
      const k = ({ "ا": "A", "أ": "A", "ب": "B", "ج": "C", "د": "D" } as Record<string, string>)[e.key] ?? e.key.toUpperCase();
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
  if (!set || !item) return <p>{t("common.loading")}</p>;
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
  const behind = item.answered && frontier > index + 1;
  const actionBar = (
  <div data-action-bar={item.answered ? undefined : ""} className={item.answered ? "py-1" : "sticky bottom-[4.75rem] z-10 -mx-4 bg-background/90 px-4 py-2 backdrop-blur sm:-mx-6 sm:px-6 md:bottom-0"}>
    {behind ? (
      <Button className="w-full" onClick={() => go(frontier)}>{t("practice.backToQuestion", { n: frontier + 1 })}</Button>
    ) : item.answered ? (
      <Button className="w-full" onClick={next}>{last ? t("practice.finish") : t("practice.nextQuestion")}</Button>
    ) : (
      <Button className="w-full" onClick={check} disabled={!draft || busy}>
        {busy ? t("practice.checking") : t("practice.checkAnswer")}
      </Button>
    )}
    <p className="mt-1 hidden text-center text-xs text-muted-foreground sm:block">
      {t("practice.keyTip")}
    </p>
  </div>
  );
  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-col gap-3 rounded-[var(--radius-lg)] bg-card p-4">
        <div className="flex items-baseline justify-between gap-3">
          <p className="eyebrow text-primary">{setTitle(set, t)}</p>
          <p className="text-xs tabular-nums text-muted-foreground">{t("practice.correctOfAnswered", { correct: correctCount, answered: answeredCount })}</p>
        </div>
        <p className="font-display text-2xl text-heading" aria-live="polite">
          {t("practice.question", { n: index + 1 })} <span className="text-muted-foreground">{t("practice.ofTotal", { total: set.items.length })}</span>
        </p>
        <Bar value={answeredCount} max={set.items.length} label={t("practice.questionsAnswered")} />
        {set.selection?.timed === true && !item.answered && (
          <PaceClock key={item.position} since={shownAt} target={testPace(set, q.section)} />
        )}
        <QuestionNav items={set.items} index={index} frontier={frontier} onGo={go} />
        {levelNoteText(set, t) && (
          <p className="text-xs text-muted-foreground">{levelNoteText(set, t)}</p>
        )}
      </div>
      {q.unreviewed && (
        <p className="rounded-md bg-accent px-3 py-2 text-sm font-medium text-accent-foreground">
          {t("practice.draftQuestion")}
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
                <CheckCircle2 aria-hidden className="animate-pop text-success" /> {t("practice.correct")}
              </>
            ) : (
              <>
                <XCircle aria-hidden className="text-danger" /> {t("practice.notQuite", { answer: correctAnswerText(q, item.feedback?.correct_answer) })}
              </>
            )}
          </p>
          {!item.correct && item.confidence === "sure" && (
            <p className="rounded-md bg-accent px-3 py-2 text-sm font-medium text-accent-foreground">
              {t("practice.wasSure")}
            </p>
          )}
          {!item.correct && safety?.position === item.position && (
            <SafetyCard
              card={safety.card}
              intro={safety.kind === "trap" ? t("practice.fellForTrap") : t("practice.staySafe")}
              routine={safety.kind !== "trap"}
            />
          )}
          {explanation.slice(0, revealed).map((line, i) => (
            <RichText key={i} text={line} math={q.section === "math" || q.section === "quantitative_reasoning"} className="animate-rise" />
          ))}
          {revealed < explanation.length && (
            <div className="flex gap-2">
              <Button variant="ghost" onClick={() => setRevealed(revealed + 1)}>{t("practice.nextStep")}</Button>
              <button className="min-h-11 px-2 text-sm font-semibold underline" onClick={() => setRevealed(explanation.length)}>
                {t("practice.showAll")}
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
  const t = useT();
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(timer);
  }, []);
  const secs = Math.max(0, Math.floor((now - since) / 1000));
  const over = secs > target;
  const tone = secs <= target * 0.8 ? "bg-success" : !over ? "bg-warning" : "bg-danger";
  return (
    <div className="flex items-center gap-3" role="timer" aria-label={t("practice.paceLabel", { secs, target })}>
      <span className={`font-display text-xl tabular-nums ${over ? "text-danger" : "text-heading"}`}>
        {Math.floor(secs / 60)}:{String(secs % 60).padStart(2, "0")}
      </span>
      <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted" aria-hidden>
        <span className={`block h-full rounded-full transition-[width] duration-500 ${tone}`} style={{ width: `${Math.min(100, (secs / target) * 100)}%` }} />
      </span>
      <span className="text-xs text-muted-foreground">{over ? t("practice.overPace") : t("practice.testPace", { target })}</span>
    </div>
  );
}

/** Why a set made at one level has questions from other levels, or null. */
function levelNoteText(set: PracticeSet, t: T): string | null {
  const note = levelNoteKey(set.selection, set.items.length);
  return note && t(`practice.levelNote.${note.key}`, { level: t(`practice.levelWord.${note.level}`), n: note.n });
}

/** What this set is, from the selection the server stored when it was made. */
function setTitle(set: PracticeSet, t: T): string {
  const level = set.selection?.level;
  const tag = isLevel(level) ? t(`hub.levels.${level}`) : "";
  return tag ? `${baseTitle(set, t)} · ${tag}` : baseTitle(set, t);
}

function baseTitle(set: PracticeSet, t: T): string {
  const sel = set.selection ?? {};
  if (typeof sel.unit_id === "string") {
    const unit = learningPath.subjects.flatMap((s) => s.units).find((u) => u.id === sel.unit_id);
    return unit ? `${t("practice.unitCheck")} · ${unit.title}` : t("practice.unitCheck");
  }
  if (typeof sel.exercise_id === "string") return `${t("practice.videoPractice")} · ${typeof sel.skill_id === "string" ? skillName(sel.skill_id) : ""}`;
  if (typeof sel.daily === "string") return t("practice.dailySet");
  if (sel.timed === true) return `${t("practice.timed")} · ${typeof sel.skill_id === "string" ? skillName(sel.skill_id) : typeof sel.section === "string" ? sectionName(sel.section, t) : t("practice.mixed")}`;
  if (typeof sel.skill_id === "string") return skillName(sel.skill_id);
  if (typeof sel.section === "string") return t("practice.sectionPractice", { section: sectionName(sel.section, t) });
  return t("practice.mixedPractice");
}

/**
 * One dot per question: green if right, red if missed, outlined for the current one. Answered
 * questions can be opened again to re-read the explanation; the next open question is reachable;
 * later ones unlock in order (the first answer to each question is final).
 */
function QuestionNav({ items, index, frontier, onGo }: { items: PracticeItem[]; index: number; frontier: number; onGo: (i: number) => void }) {
  const t = useT();
  return (
    <nav aria-label={t("practice.questionsInSet")}>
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
                aria-label={t(`practice.dot.${state}`, { n: i + 1 })}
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
const CONFIDENCE: Confidence[] = ["sure", "think", "guess"]; // labels: practice.confidence.*

// Optional one-tap confidence before checking. A study aid only: it never changes marking.
function ConfidencePicker({ value, onPick }: { value: Confidence | null; onPick: (c: Confidence | null) => void }) {
  const t = useT();
  return (
    <div role="group" aria-label={t("practice.howSureOptional")} className="flex flex-wrap items-center gap-2">
      <span className="text-sm text-muted-foreground">{t("practice.howSure")}</span>
      {CONFIDENCE.map((c) => (
        <button
          key={c}
          type="button"
          aria-pressed={value === c}
          onClick={() => onPick(value === c ? null : c)}
          className={`min-h-11 rounded-full border px-4 text-sm font-semibold ${
            value === c ? "border-primary bg-primary text-primary-foreground" : "border-border"
          }`}
        >
          {t(`practice.confidence.${c}`)}
        </button>
      ))}
    </div>
  );
}

function Done({ summary }: { summary: Summary; studentSet: PracticeSet }) {
  const pct = summary.total ? Math.round((summary.correct / summary.total) * 100) : 0;
  const student = useCurrentStudent();
  const t = useT();
  const area = student ? `/app/s/${student.id}` : null;
  // The skill in this set that went worst, if any were missed: its lesson is the next step.
  const weakest = Object.entries(summary.by_skill)
    .filter(([, v]) => v.total > v.correct)
    .sort(([, a], [, b]) => a.correct / a.total - b.correct / b.total)[0]?.[0];
  return (
    <div className="flex flex-col items-center gap-5 text-center">
      <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">{t("practice.setDone")}</h1>
      <Ring value={summary.correct} max={summary.total} size={160}>
        <p className="font-display text-4xl font-light tabular-nums">{pct}%</p>
        <p className="text-sm text-muted-foreground">{t("practice.nOfTotal", { n: summary.correct, total: summary.total })}</p>
      </Ring>
      {summary.answered < summary.total && (
        <p className="text-muted-foreground">{t("practice.leftUnanswered", { n: summary.total - summary.answered })}</p>
      )}
      {summary.pace?.median_seconds != null && summary.pace.target_seconds != null && (
        <Card className="w-full text-start">
          <p className="eyebrow text-primary">{t("practice.yourPace")}</p>
          <p className="font-display text-3xl text-heading">
            {t("practice.seconds", { s: summary.pace.median_seconds })} <span className="text-muted-foreground">{t("practice.aQuestion")}</span>
          </p>
          <p className="text-sm text-muted-foreground">
            {summary.pace.median_seconds > summary.pace.target_seconds
              ? t("practice.paceSlow", { target: summary.pace.target_seconds })
              : pct >= 70
                ? t("practice.paceGood", { target: summary.pace.target_seconds })
                : t("practice.paceFast", { target: summary.pace.target_seconds })}
          </p>
        </Card>
      )}
      <Card className="w-full text-start">
        <h2 className="mb-3 font-display text-2xl leading-[0.95]">{t("practice.bySkill")}</h2>
        <ul className="flex flex-col gap-3">
          {Object.entries(summary.by_skill).map(([skill, v]) => (
            <li key={skill} className="flex flex-col gap-1">
              <div className="flex justify-between text-sm">
                <span>{skillName(skill)}</span>
                <span className="tabular-nums">{v.correct}/{v.total}</span>
              </div>
              <Bar value={v.correct} max={v.total} label={t("practice.skillCorrect", { skill: skillName(skill) })} />
            </li>
          ))}
        </ul>
      </Card>
      <div className="flex w-full flex-col gap-2">
        {summary.correct < summary.answered && (
          <p className="text-sm text-muted-foreground">
            {t("practice.missedAreCards")}
          </p>
        )}
        {area && weakest && (
          <a href={`${area}/lessons/LESSON-${weakest}`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
            {t("practice.readLesson", { skill: skillName(weakest) })}
          </a>
        )}
        <a href={area ? `${area}/practice` : "/app/practice"} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">
          {t("practice.anotherSet")}
        </a>
        {area && (
          <div className="flex flex-wrap justify-center gap-x-5 gap-y-1">
            <a href={`${area}/lessons`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("practice.learningPath")}</a>
            <a href={`${area}/cards`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("practice.reviewCards")}</a>
            <a href={`${area}/skills`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("practice.skillMap")}</a>
            <a href={area} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("nav.home")}</a>
          </div>
        )}
      </div>
    </div>
  );
}
