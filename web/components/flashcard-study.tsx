"use client";

import { useEffect, useRef, useState } from "react";
import type { OfflineCard } from "@/lib/offline-cards";
import { QuestionBody } from "@/components/question-view";
import { Button, Card } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

/**
 * One card at a time: show the question, reveal the answer, rate your recall. Drag the answered
 * card right for "I knew it" or left for "Not yet". Buttons and the arrow keys do the same, so
 * swiping is a shortcut and never the only way. Used online (flashcards page) and offline
 * (the /offline page in the installed app).
 */
export function FlashcardStudy({ cards, onRate, status }: {
  cards: OfflineCard[];
  onRate: (card: OfflineCard, recalled: boolean) => Promise<void>;
  status?: string;
}) {
  const [shown, setShown] = useState(false);
  const t = useT();
  const rating = useRef(false);
  const [drag, setDrag] = useState(0);
  const startX = useRef<number | null>(null);
  const SWIPE_AT = 90;
  const card = cards[0];

  async function rate(recalled: boolean) {
    if (!card || rating.current) return;
    rating.current = true;
    try {
      await onRate(card, recalled);
      setShown(false);
    } finally {
      rating.current = false;
    }
  }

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
      const el = e.target as HTMLElement;
      if (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || e.metaKey || e.ctrlKey) return;
      if (e.key === " " && !shown && card) {
        e.preventDefault();
        setShown(true);
      } else if (shown && e.key === "ArrowRight") void rate(true);
      else if (shown && e.key === "ArrowLeft") void rate(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!card) return null;
  return (
    <>
      <p className="text-sm font-medium" aria-live="polite">
        {t("study.dueBox", { n: cards.length, box: card.box })}{status ? ` ${status}` : ""}
      </p>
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
              <p className="font-display text-2xl leading-[0.95]">{t("lesson.answer")} <span dir="auto">{card.back.correct_answer}</span></p>
              {card.back.explanation && <p className="whitespace-pre-wrap">{card.back.explanation}</p>}
            </Card>
            <p className="text-center text-sm text-muted-foreground">{t("study.swipe")}</p>
          </>
        )}
      </div>
      {!shown ? (
        <Button onClick={() => setShown(true)}>{t("study.show")}</Button>
      ) : (
        <div className="grid grid-cols-2 gap-3">
          <Button variant="ghost" onClick={() => rate(false)}>{t("study.notYet")}</Button>
          <Button onClick={() => rate(true)}>{t("study.knewIt")}</Button>
        </div>
      )}
    </>
  );
}
