"use client";

import { use, useCallback, useEffect, useState } from "react";
import { ApiError, get, post, type Feedback, type Question } from "@/lib/api";
import { QuestionBody } from "@/components/question-view";
import { Button, Card, ErrorNote } from "@/components/ui";

type CardT = { id: string; box: number; front: Question; back: Feedback };

// Flashcards built from the student's own misses, scheduled in five boxes. The student rates
// their own recall; this is a study aid and never changes any score.
export default function Cards({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [cards, setCards] = useState<CardT[] | null>(null);
  const [shown, setShown] = useState(false);
  const [done, setDone] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      await post(`/students/${id}/flashcards/sync`);
      setCards((await get<{ cards: CardT[] }>(`/students/${id}/flashcards/due`)).cards);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load your cards.");
    }
  }, [id]);
  useEffect(() => {
    void load();
  }, [load]);

  async function rate(recalled: boolean) {
    const card = cards![0];
    try {
      await post(`/flashcards/${card.id}/review`, { recalled });
      setCards(cards!.slice(1));
      setShown(false);
      setDone(done + 1);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save that.");
    }
  }

  if (error) return <ErrorNote message={error} />;
  if (!cards) return <p>Loading…</p>;
  const card = cards[0];
  return (
    <div className="flex flex-col gap-5">
      <h1 className="font-display text-3xl font-bold">Flashcards</h1>
      <p className="text-sm text-muted-foreground">
        Made from questions you missed. Cards you know come back later; cards you miss come back
        sooner.
      </p>
      {!card ? (
        <Card>
          <p className="font-display text-xl font-bold">
            {done ? `All done for now: ${done} reviewed.` : "No cards due yet."}
          </p>
          <p className="mt-1 text-muted-foreground">
            Missed questions in practice and mocks show up here as cards.
          </p>
        </Card>
      ) : (
        <>
          <p className="text-sm font-medium" aria-live="polite">{cards.length} due. Box {card.box} of 5.</p>
          <QuestionBody q={card.front} />
          {card.front.options && (
            <ul className="text-base">{card.front.options.map((o) => <li key={o}>{o}</li>)}</ul>
          )}
          {!shown ? (
            <Button onClick={() => setShown(true)}>Show answer</Button>
          ) : (
            <>
              <Card className="flex flex-col gap-2">
                <p className="font-display text-xl font-bold">Answer: {card.back.correct_answer}</p>
                {card.back.explanation && <p className="whitespace-pre-wrap">{card.back.explanation}</p>}
              </Card>
              <div className="grid grid-cols-2 gap-3">
                <Button variant="ghost" onClick={() => rate(false)}>Not yet</Button>
                <Button onClick={() => rate(true)}>I knew it</Button>
              </div>
            </>
          )}
        </>
      )}
      <a href={`/app/s/${id}`} className="font-semibold text-primary underline">Back</a>
    </div>
  );
}
