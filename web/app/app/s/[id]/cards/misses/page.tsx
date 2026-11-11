"use client";

import { use, useCallback, useEffect, useState } from "react";
import { ApiError, get, post } from "@/lib/api";
import { readDeck, saveDeck, type OfflineCard } from "@/lib/offline-cards";
import { rateCard, syncReviews } from "@/lib/offline-sync";
import { FlashcardStudy } from "@/components/flashcard-study";
import { Card, ErrorNote } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";

// Flashcards built from the student's own misses, scheduled in five boxes. The student rates
// their own recall; this is a study aid and never changes any score.
//
// Offline (installed app, docs/product/PWA.md): the cards due now are kept on this device, so the
// student can keep going with no signal; reviews wait on the device and are sent when back online.
export default function MissCards({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [cards, setCards] = useState<OfflineCard[] | null>(null);
  const [done, setDone] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [offline, setOffline] = useState(false);
  const [waiting, setWaiting] = useState(0);

  const load = useCallback(async () => {
    try {
      const sent = await syncReviews(); // reviews made offline go first, so "due" is up to date
      setWaiting(sent.left);
      await post(`/students/${id}/flashcards/sync`);
      const due = (await get<{ cards: OfflineCard[] }>(`/students/${id}/flashcards/due?limit=30`)).cards;
      saveDeck(id, due);
      setCards(due);
      setOffline(false);
    } catch (e) {
      if (e instanceof ApiError) return setError(e.message);
      const saved = readDeck(id); // no network: carry on with the cards kept on this device
      if (saved) {
        setCards(saved.cards);
        setOffline(true);
      } else setError("You look to be offline, and no cards are saved on this device yet. Open Flashcards once while online to keep them for later.");
    }
  }, [id]);
  useEffect(() => {
    void load();
    const back = () => void load();
    window.addEventListener("online", back);
    return () => window.removeEventListener("online", back);
  }, [load]);

  async function rate(card: OfflineCard, recalled: boolean) {
    try {
      const how = await rateCard(id, card, recalled);
      if (how === "queued") {
        setOffline(true);
        setWaiting((w) => w + 1);
      }
      setCards((c) => (c ?? []).filter((x) => x.id !== card.id));
      setDone((d) => d + 1);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save that.");
    }
  }

  if (error) return <ErrorNote message={error} />;
  if (!cards) return <p>Loading…</p>;
  const status = offline ? `Offline: ${waiting} saved on this device, sent when you are back online.` : undefined;
  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: "Flashcards", href: `/app/s/${id}/cards` }} title="Your misses">
        Made from questions you missed. Cards you know come back later; cards you miss come back sooner.
      </PageTitle>
      {!cards.length ? (
        <Card>
          <p className="font-display text-2xl leading-[0.95]">
            {done ? `All done for now: ${done} reviewed.` : "No cards due yet."}
          </p>
          <p className="mt-1 text-muted-foreground">
            {status ?? "Missed questions in practice and mocks show up here as cards."}
          </p>
          <a href={`/app/s/${id}/practice`} className="mt-4 inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
            Do a practice set
          </a>
        </Card>
      ) : (
        <FlashcardStudy cards={cards} onRate={rate} status={status} />
      )}
    </div>
  );
}
