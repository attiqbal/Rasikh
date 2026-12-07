"use client";

import { use, useEffect, useState } from "react";
import { Check, X } from "lucide-react";
import { ApiError, get, post } from "@/lib/api";
import type { Quiz, QuizAnswer } from "@/lib/decks";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote } from "@/components/ui";
import { SessionProgress } from "@/components/flashcards";
import { useT } from "@/components/i18n-provider";

// A deck quiz: four choices, marked on the server, every choice explained after you answer.
// A right answer moves the card on in your schedule; a wrong one brings it back soon.
export default function DeckQuiz({ params }: { params: Promise<{ id: string; quizId: string }> }) {
  const { id, quizId } = use(params);
  const t = useT();
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [answers, setAnswers] = useState<Record<number, QuizAnswer>>({});
  const [pos, setPos] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    get<Quiz>(`/deck-quizzes/${quizId}`)
      .then((q) => {
        setQuiz(q);
        const got = Object.fromEntries(q.answered.map((a) => [a.position, a]));
        setAnswers(got);
        setPos(Math.min(q.questions.length, q.answered.length + 1));
      })
      .catch((e) => setError(e instanceof ApiError ? e.message : t("quiz.loadFailed")));
  }, [quizId, t]);

  async function choose(key: string) {
    if (busy || answers[pos]) return;
    setBusy(true);
    try {
      const a = await post<QuizAnswer>(`/deck-quizzes/${quizId}/answers`, { position: pos, choice: key });
      setAnswers((x) => ({ ...x, [pos]: a }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("practice.saveFailed"));
    } finally {
      setBusy(false);
    }
  }

  if (error) return <ErrorNote message={error} />;
  if (!quiz) return <p>{t("common.loading")}</p>;
  const deckHref = `/app/s/${id}/cards/${quiz.deck_id}${quiz.exam !== "sat" ? `?exam=${quiz.exam}` : ""}`;
  const all = Object.values(answers);
  const finished = all.length === quiz.questions.length;
  const showResult = finished && pos > quiz.questions.length;
  const q = quiz.questions[pos - 1];
  const a = q ? answers[q.position] : undefined;
  const correct = all.filter((x) => x.correct).length;

  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: quiz.deck_title, href: deckHref }} title={t("deck.quiz")} />
      <SessionProgress done={all.length} total={quiz.questions.length} label={t("quiz.answered")} />
      {showResult || !q ? (
        <Card className="flex flex-col gap-4">
          <p className="eyebrow text-primary">{t("quiz.score")}</p>
          <p className="font-display text-6xl leading-[0.85]">{correct}/{quiz.questions.length}</p>
          <p className="text-sm text-muted-foreground">{t("quiz.studyCheck")}</p>
          {all.some((x) => !x.correct) && (
            <ul className="flex flex-col gap-2">
              {all.filter((x) => !x.correct && x.card).map((x) => (
                <li key={x.position} className="rounded-[var(--radius-md)] bg-background p-3">
                  <p className="font-semibold text-heading">{x.card!.front}</p>
                  <p className="text-sm">{x.card!.back}</p>
                </li>
              ))}
            </ul>
          )}
          <div className="grid gap-2 sm:grid-cols-2">
            <a href={`/app/s/${id}/cards/study?deck=${quiz.deck_id}${quiz.exam !== "sat" ? `&exam=${quiz.exam}` : ""}`} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">{t("quiz.studyMisses")}</a>
            <a href={deckHref} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">{t("quiz.backDeck")}</a>
          </div>
        </Card>
      ) : (
        <>
          <Card className="flex flex-col gap-2">
            <p className="eyebrow text-muted-foreground">{q.direction === "reverse" ? t("quiz.whichWord") : t("quiz.pick")}</p>
            <p className={q.direction === "reverse" ? "text-xl font-semibold leading-snug text-heading" : "font-display text-4xl leading-[0.95] text-heading"}>{q.prompt}</p>
          </Card>
          <ul role="radiogroup" aria-label={t("quiz.choices")} className="flex flex-col gap-2">
            {q.options.map((o) => {
              const why = a?.explanations.find((e) => e.key === o.key)?.why;
              const isKey = a && o.key === a.answer;
              const isPick = a && o.key === a.choice;
              const ring = !a ? "ring-transparent hover:ring-primary" : isKey ? "ring-success" : isPick ? "ring-danger" : "ring-transparent opacity-80";
              return (
                <li key={o.key} role="none">
                  <button type="button" role="radio" onClick={() => choose(o.key)} disabled={!!a || busy} aria-checked={!!isPick}
                    className={`flex w-full items-start gap-3 rounded-[var(--radius-md)] bg-card px-4 py-3 text-start ring-2 ${ring}`}>
                    <span aria-hidden className={`grid size-8 shrink-0 place-items-center rounded-full text-sm font-bold ${isKey ? "bg-success text-background" : isPick ? "bg-danger text-background" : "border border-border"}`}>
                      {isKey ? <Check className="size-4" /> : isPick ? <X className="size-4" /> : o.key}
                    </span>
                    <span className="flex-1">
                      <span className="block text-heading">{o.text}</span>
                      {why && <span className="mt-1 block text-sm text-muted-foreground">{why}</span>}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
          {a && (
            <>
              <p role="status" className={`font-semibold ${a.correct ? "text-success" : "text-danger"}`}>{a.correct ? t("quiz.right") : t("quiz.wrong", { answer: a.answer })}</p>
              {a.card?.example && <p className="text-sm italic text-muted-foreground">{a.card.example}</p>}
              <Button onClick={() => setPos((p) => p + 1)}>{pos < quiz.questions.length ? t("quiz.next") : t("quiz.seeScore")}</Button>
            </>
          )}
        </>
      )}
    </div>
  );
}
