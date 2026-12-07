"use client";

import { use, useCallback, useEffect, useState } from "react";
import { ApiError, get, post } from "@/lib/api";
import { readDeck, saveDeck, type OfflineCard } from "@/lib/offline-cards";
import { rateCard, syncReviews } from "@/lib/offline-sync";
import { FlashcardStudy } from "@/components/flashcard-study";
import { Card, ErrorNote } from "@/components/ui";
import { PageTitle } from "@/components/app-nav";
import { useT } from "@/components/i18n-provider";

// Flashcards built from the student's own misses, scheduled in five boxes. The student rates
// their own recall; this is a study aid and never changes any score.
//
// Offline (installed app, docs/product/PWA.md): the cards due now are kept on this device, so the
// student can keep going with no signal; reviews wait on the device and are sent when back online.
export default function MissCards({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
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
      } else setError(t("misses.offlineEmpty"));
    }
  }, [id, t]);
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
      setError(e instanceof ApiError ? e.message : t("misses.saveFailed"));
    }
  }

  if (error) return <ErrorNote message={error} />;
  if (!cards) return <p>{t("common.loading")}</p>;
  const status = offline ? t("misses.offline", { n: waiting }) : undefined;
  return (
    <div className="flex flex-col gap-5">
      <PageTitle back={{ label: t("hub.flashcards"), href: `/app/s/${id}/cards` }} title={t("cards.misses")}>
        {t("misses.intro")}
      </PageTitle>
      {!cards.length ? (
        <Card>
          <p className="font-display text-2xl leading-[0.95]">
            {done ? t("misses.allDone", { n: done }) : t("misses.noneDue")}
          </p>
          <p className="mt-1 text-muted-foreground">
            {status ?? t("misses.howFill")}
          </p>
          <a href={`/app/s/${id}/practice`} className="mt-4 inline-flex min-h-11 items-center justify-center rounded-full border-2 border-primary px-5 font-semibold">
            {t("misses.doSet")}
          </a>
        </Card>
      ) : (
        <FlashcardStudy cards={cards} onRate={rate} status={status} />
      )}
    </div>
  );
}
