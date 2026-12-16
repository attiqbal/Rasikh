"use client";

import { use, useEffect, useRef, useState } from "react";
import { ApiError, get, newKey, post } from "@/lib/api";
import { qs, RATINGS, type Rating, type StudyCard, type StudySession } from "@/lib/decks";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote } from "@/components/ui";
import { FlipCard, GoDeeper, RatingBar, SessionProgress } from "@/components/flashcards";
import { useT } from "@/components/i18n-provider";

// A study session: due cards first, then a few new ones. Turn a card, rate it, next. "Again"
// sends the card to the back of this session so it comes round once more before you finish.
export default function Study({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
  const [args, setArgs] = useState<Record<string, string | null>>({});
  const [queue, setQueue] = useState<StudyCard[] | null>(null);
  const [total, setTotal] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [tally, setTally] = useState<Record<Rating, number>>({ again: 0, hard: 0, good: 0, easy: 0 });
  const [error, setError] = useState<string | null>(null);
  const saving = useRef(false);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    const a = { exam: p.get("exam"), deck: p.get("deck"), mode: p.get("mode"), level: p.get("level") };
    setArgs(a);
    get<StudySession>(`/students/${id}/study${qs(a)}`)
      .then((s) => { setQueue(s.cards); setTotal(s.cards.length); })
      .catch((e) => setError(e instanceof ApiError && e.code === "exam_running"
        ? t("study.examRunning") : e instanceof ApiError ? e.message : t("study.loadFailed")));
  }, [id, t]);

  const card = queue?.[0];
  async function rate(r: Rating) {
    if (!card || saving.current) return;
    saving.current = true;
    try {
      await post(`/students/${id}/decks/${card.deck_id}/cards/${card.id}/review`, { rating: r, exam: args.exam }, newKey("rate"));
      setTally((prev) => ({ ...prev, [r]: prev[r] + 1 }));
      setQueue((q) => {
        const rest = (q ?? []).slice(1);
        return r === "again" ? [...rest, { ...card, stage: "learning" }] : rest;
      });
      setFlipped(false);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("misses.saveFailed"));
    } finally {
      saving.current = false;
    }
  }

  // Keyboard: Space turns the card, 1 to 4 rate it. Swipe right for Good, left for Again.
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const el = e.target as HTMLElement;
      if (el.tagName === "INPUT" || e.metaKey || e.ctrlKey || !card) return;
      if (e.key === " ") { e.preventDefault(); setFlipped((f) => !f); return; }
      const r = RATINGS.find((x) => x.key === e.key);
      if (r && flipped) void rate(r.id);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });
  const [drag, setDrag] = useState(0);
  const startX = useRef<number | null>(null);

  const back = `/app/s/${id}/cards${args.deck ? `/${args.deck}` : ""}${qs({ exam: args.exam })}`;
  if (error) return <div className="flex flex-col gap-4"><ErrorNote message={error} /><a className="text-primary" href={back}>{t("study.back")}</a></div>;
  if (!queue) return <p>{t("common.loading")}</p>;
  // A card sent round again still counts once: progress is cards finished out of cards in this session.
  const done = total - new Set(queue.map((c) => c.id)).size;
  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: args.deck ? t("study.deck") : t("hub.flashcards"), href: back }} title={card ? (args.deck ? card.deck_title : t("study.review")) : t("study.sessionDone")} />
      {card ? (
        <>
          <SessionProgress done={done} total={total} label={t("study.progress")} />
          <div style={{ transform: `translateX(${drag}px) rotate(${drag / 25}deg)`, touchAction: "pan-y" }}
            onPointerDown={(e) => { if (flipped) startX.current = e.clientX; }}
            onPointerMove={(e) => { if (startX.current !== null) setDrag(e.clientX - startX.current); }}
            onPointerUp={() => { const dx = drag; startX.current = null; setDrag(0); if (Math.abs(dx) > 90) void rate(dx > 0 ? "good" : "again"); }}
            onPointerCancel={() => { startX.current = null; setDrag(0); }}>
            <FlipCard card={card} flipped={flipped} onFlip={() => setFlipped((f) => !f)} />
          </div>
          {flipped ? (
            <>
              <RatingBar next={card.next} onRate={rate} />
              <p className="text-center text-xs text-muted-foreground">{t("study.under")}<span className="hidden [@media(pointer:coarse)]:inline"> {t("study.swipeRate")}</span></p>
              <GoDeeper studentId={id} card={card} />
            </>
          ) : (
            <Button onClick={() => setFlipped(true)}>{t("study.show")}</Button>
          )}
        </>
      ) : (
        <Card className="flex flex-col gap-4">
          <p className="font-display text-4xl leading-[0.9]">{done ? t("study.reviewed", { n: done }) : t("study.nothing")}</p>
          {done > 0 && (
            <ul className="grid grid-cols-4 gap-2 text-center">
              {RATINGS.map((r) => (
                <li key={r.id} className="rounded-[var(--radius-md)] bg-background px-2 py-3">
                  <span className="block font-display text-3xl">{tally[r.id]}</span>
                  <span className="text-xs text-muted-foreground">{t(`cards.rating.${r.id}`)}</span>
                </li>
              ))}
            </ul>
          )}
          <p className="text-sm text-muted-foreground">{t("study.hardSooner")}</p>
          <div className="grid gap-2 sm:grid-cols-2">
            <a href={back} className="inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">{t("study.done")}</a>
            {args.deck && <a href={`/app/s/${id}/cards/${args.deck}${qs({ exam: args.exam })}#quiz`} className="inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">{t("study.quizDeck")}</a>}
          </div>
        </Card>
      )}
    </div>
  );
}
