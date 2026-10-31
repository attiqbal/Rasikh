"use client";

import { use, useEffect, useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { ApiError, get, post, put, type PracticeItem, type PracticeSet } from "@/lib/api";
import { Choices, QuestionBody, SprInput } from "@/components/question-view";
import { TutorPanel } from "@/components/tutor-panel";
import { Button, Card, ErrorNote } from "@/components/ui";

type Summary = {
  total: number;
  answered: number;
  correct: number;
  by_skill: Record<string, { answered: number; correct: number; total: number }>;
};

export default function PracticeRun({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [set, setSet] = useState<PracticeSet | null>(null);
  const [index, setIndex] = useState(0);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [started] = useState(() => Date.now());
  const [shownAt, setShownAt] = useState(started);

  useEffect(() => {
    get<PracticeSet>(`/practice-sets/${id}`)
      .then((s) => {
        setSet(s);
        const firstOpen = s.items.findIndex((i) => !i.answered);
        setIndex(firstOpen === -1 ? 0 : firstOpen);
      })
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load this set."));
  }, [id]);

  if (error && !set) return <ErrorNote message={error} />;
  if (!set) return <p>Loading…</p>;
  if (summary) return <Done summary={summary} />;

  const item = set.items[index];
  const last = index === set.items.length - 1;

  async function submit(answer: string) {
    setError(null);
    try {
      const r = await put<{ correct: boolean; your_answer: string; feedback: PracticeItem["feedback"] }>(
        `/practice-sets/${id}/items/${item.position}`,
        { answer, time_ms: Date.now() - shownAt },
      );
      setSet({
        ...set!,
        items: set!.items.map((i) =>
          i.position === item.position
            ? { ...i, answered: true, your_answer: r.your_answer, correct: r.correct, feedback: r.feedback }
            : i,
        ),
      });
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save that answer.");
    }
  }
  async function next() {
    if (last) {
      setSummary(await post<Summary>(`/practice-sets/${id}/finish`));
    } else {
      setIndex(index + 1);
      setDraft("");
      setShownAt(Date.now());
    }
  }

  const q = item.question;
  return (
    <div className="flex flex-col gap-5">
      <p className="text-sm font-medium text-muted-foreground" aria-live="polite">
        Question {index + 1} of {set.items.length}
      </p>
      {q.unreviewed && (
        <p className="rounded-sm bg-accent px-3 py-2 text-sm font-medium text-accent-foreground">
          Draft question, not yet approved by a reviewer. Private testing only.
        </p>
      )}
      <QuestionBody q={q} />
      {q.answer_type === "multiple_choice" ? (
        <Choices
          options={q.options ?? []}
          value={item.answered ? (item.your_answer ?? null) : draft || null}
          disabled={item.answered}
          correct={item.answered ? item.feedback?.correct_answer : undefined}
          onPick={(l) => (item.answered ? undefined : submit(l))}
        />
      ) : (
        <div className="flex flex-col gap-3">
          <SprInput value={item.answered ? (item.your_answer ?? "") : draft} disabled={item.answered} onChange={setDraft} />
          {!item.answered && (
            <Button onClick={() => submit(draft)} disabled={!draft}>
              Check answer
            </Button>
          )}
        </div>
      )}
      <ErrorNote message={error} />
      {item.answered && (
        <Card className="flex flex-col gap-3" >
          <p className="flex items-center gap-2 font-display text-xl font-bold" role="status">
            {item.correct ? (
              <>
                <CheckCircle2 aria-hidden className="text-success" /> Correct
              </>
            ) : (
              <>
                <XCircle aria-hidden className="text-danger" /> Not quite. The answer is {item.feedback?.correct_answer}.
              </>
            )}
          </p>
          {item.feedback?.explanation && <p className="whitespace-pre-wrap">{item.feedback.explanation}</p>}
        </Card>
      )}
      <TutorPanel key={`${item.position}-${item.answered}`} setId={id} position={item.position} answered={item.answered} />
      {item.answered && <Button onClick={next}>{last ? "Finish" : "Next question"}</Button>}
    </div>
  );
}

function Done({ summary }: { summary: Summary }) {
  return (
    <div className="flex flex-col gap-5">
      <h1 className="font-display text-3xl font-bold">
        {summary.correct} of {summary.total} correct
      </h1>
      {summary.answered < summary.total && (
        <p className="text-muted-foreground">{summary.total - summary.answered} left unanswered.</p>
      )}
      <Card>
        <h2 className="mb-2 font-display text-xl font-bold">By skill</h2>
        <ul className="flex flex-col gap-1">
          {Object.entries(summary.by_skill).map(([skill, v]) => (
            <li key={skill} className="flex justify-between">
              <span>{skill}</span>
              <span className="tabular-nums">{v.correct}/{v.total}</span>
            </li>
          ))}
        </ul>
      </Card>
      <a href="/app" className="font-semibold text-primary underline">Back home</a>
    </div>
  );
}
