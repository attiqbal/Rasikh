"use client";

import { use, useCallback, useEffect, useRef, useState } from "react";
import { ApiError, get, post, type Feedback, type Question } from "@/lib/api";
import { QuestionBody } from "@/components/question-view";
import { Button, Card, ErrorNote } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";

type CardT = { id: string; box: number; front: Question; back: Feedback };

// Flashcards built from the student's own misses, scheduled in five boxes. The student rates
// their own recall; this is a study aid and never changes any score.
export default function MissCards({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [cards, setCards] = useState<CardT[] | null>(null);
  const [shown, setShown] = useState(false);
  const [done, setDone] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const rating = useRef(false);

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

  // Drag the answered card right for "I knew it" or left for "Not yet". Buttons and the arrow
  // keys do the same, so swiping is a shortcut and never the only way.
  const [drag, setDrag] = useState(0);
  const startX = useRef<number | null>(null);
  const SWIPE_AT = 90;
  function onDown(e: React.PointerEvent) {
    startX.current = e.clientX;
    e.currentTarget.setPointerCapture(e.pointerId);
  }
  function onMove(e: React.PointerEvent) {
    if (startX.current !== null) setDrag(e.clientX - startX.current);
  }
  function onUp() {
    const dx = drag;
    startX.current = null;
    setDrag(0);
    if (Math.abs(dx) >= SWIPE_AT) void rate(dx > 0);
  }
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const t = e.target as HTMLElement;
      if (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || e.metaKey || e.ctrlKey) return;
      if (e.key === " " && !shown && cards?.length) {
        e.preventDefault();
        setShown(true);
      } else if (shown && e.key === "ArrowRight") void rate(true);
      else if (shown && e.key === "ArrowLeft") void rate(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  async function rate(recalled: boolean) {
    const card = cards?.[0];
    if (!card || rating.current) return;
    rating.current = true;
    try {
      await post(`/flashcards/${card.id}/review`, { recalled });
      setCards((c) => (c ?? []).slice(1));
      setShown(false);
      setDone((d) => d + 1);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save that.");
    } finally {
      rating.current = false;
    }
  }

  if (error) return <ErrorNote message={error} />;
  if (!cards) return <p>Loading…</p>;
  const card = cards[0];
  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: "Flashcards", href: `/app/s/${id}/cards` }} title="Your misses">
        Made from questions you missed. Cards you know come back later; cards you miss come back sooner.
      </PageTitle>
      {!card ? (
        <Card>
          <p className="font-display text-2xl leading-[0.95]">
            {done ? `All done for now: ${done} reviewed.` : "No cards due yet."}
          </p>
          <p className="mt-1 text-muted-foreground">
            Missed questions in practice and mocks show up here as cards.
          </p>
          <a href={`/app/s/${id}/practice`} className="mt-4 inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
            Do a practice set
          </a>
        </Card>
      ) : (
        <>
          <p className="text-sm font-medium" aria-live="polite">{cards.length} due. Box {card.box} of 5.</p>
          <div className="flex flex-col gap-5" style={{ transform: `translateX(${drag}px) rotate(${drag / 20}deg)`, touchAction: "pan-y" }}
            onPointerDown={shown ? onDown : undefined} onPointerMove={shown ? onMove : undefined}
            onPointerUp={shown ? onUp : undefined} onPointerCancel={() => { startX.current = null; setDrag(0); }}>
          <QuestionBody q={card.front} />
          {card.front.options && (
            <ul className="text-base">{card.front.options.map((o) => <li key={o}>{o}</li>)}</ul>
          )}
          {shown && (
            <>
              <Card className={`flex flex-col gap-2 ${drag >= SWIPE_AT ? "border-success" : drag <= -SWIPE_AT ? "border-danger" : ""}`}>
                <p className="font-display text-2xl leading-[0.95]">Answer: {card.back.correct_answer}</p>
                {card.back.explanation && <p className="whitespace-pre-wrap">{card.back.explanation}</p>}
              </Card>
              <p className="text-center text-sm text-muted-foreground">Swipe right if you knew it, left if not yet.</p>
            </>
          )}
          </div>
          {!shown ? (
            <Button onClick={() => setShown(true)}>Show answer</Button>
          ) : (
            <div className="grid grid-cols-2 gap-3">
              <Button variant="ghost" onClick={() => rate(false)}>Not yet</Button>
              <Button onClick={() => rate(true)}>I knew it</Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
