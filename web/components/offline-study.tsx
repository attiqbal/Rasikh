"use client";

import { useEffect, useState } from "react";
import { Calculator, Layers, RefreshCw, Sigma, Timer, WifiOff } from "lucide-react";
import { readDeck, readQueue, type Deck, type OfflineCard } from "@/lib/offline-cards";
import { rateCard, syncReviews } from "@/lib/offline-sync";
import { FlashcardStudy } from "@/components/flashcard-study";
import { LocalCalculator } from "@/components/exam/local-calculator";
import { MathReference } from "@/components/math-reference";
import { Logo } from "@/components/logo";
import { Button, Card } from "@/components/ui";
import { useLocale, useT } from "@/components/i18n-provider";

type Tool = "cards" | "calc" | "formulas" | null;

/**
 * The offline page: what still works with no signal (flashcards saved on this device, the
 * built-in calculator, the formula sheet) and what a student in a mock needs to know.
 */
export function OfflineStudy() {
  // Starts as offline: this page is only shown because a page just failed to load, even if the
  // phone thinks it has signal (weak Wi-Fi). It flips once the browser reports the link is back.
  const [online, setOnline] = useState(false);
  const [deck, setDeck] = useState<Deck | null>(null);
  const [cards, setCards] = useState<OfflineCard[]>([]);
  const [waiting, setWaiting] = useState(0);
  const [tool, setTool] = useState<Tool>(null);
  const t = useT();
  const locale = useLocale();

  useEffect(() => {
    const d = readDeck();
    setDeck(d);
    setCards(d?.cards ?? []);
    setWaiting(readQueue().length);
    const send = () => void syncReviews().then((r) => setWaiting(r.left));
    if (navigator.onLine) send();
    const back = () => {
      setOnline(true);
      send();
    };
    const lost = () => setOnline(false);
    window.addEventListener("online", back);
    window.addEventListener("offline", lost);
    return () => {
      window.removeEventListener("online", back);
      window.removeEventListener("offline", lost);
    };
  }, []);

  async function rate(card: OfflineCard, recalled: boolean) {
    if (!deck) return;
    const how = await rateCard(deck.student, card, recalled);
    if (how === "queued") setWaiting((w) => w + 1);
    setCards((c) => c.filter((x) => x.id !== card.id));
  }

  const toggle = (which: Tool) => setTool((cur) => (cur === which ? null : which));
  const saved = deck ? new Date(deck.saved_at).toLocaleDateString(locale, { day: "numeric", month: "short" }) : null;

  return (
    <main id="main" className="mx-auto flex min-h-dvh max-w-2xl flex-col gap-5 px-4 pb-safe pt-6">
      <Logo />
      <div className="flex flex-col gap-2">
        <p className="eyebrow flex items-center gap-2 text-warning">
          <WifiOff aria-hidden className="size-4" />
          {online ? t("offline.backEyebrow") : t("offline.noConnection")}
        </p>
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">
          {online ? t("offline.backTitle") : t("offline.offTitle")}
        </h1>
        <p className="text-muted-foreground">
          {online ? t("offline.reload") : t("offline.needs")}
        </p>
        <Button onClick={() => window.location.reload()} className="mt-1 w-fit">
          <RefreshCw aria-hidden className="size-4" /> {t("offline.tryAgain")}
        </Button>
      </div>

      <Card className="flex gap-3">
        <Timer aria-hidden className="mt-0.5 size-5 shrink-0 text-primary" />
        <div className="flex flex-col gap-1">
          <h2 className="font-semibold text-heading">{t("offline.mockHead")}</h2>
          <p className="text-sm">
            {t("offline.mockBody")}
          </p>
        </div>
      </Card>

      <section aria-label={t("offline.study")} className="flex flex-col gap-3">
        <h2 className="font-display text-2xl uppercase leading-none">{t("offline.study")}</h2>

        <Door icon={Layers} open={tool === "cards"} onClick={() => toggle("cards")}
          title={t("offline.cards")}
          note={deck ? (waiting ? t("offline.dueWaiting", { n: cards.length, date: saved ?? "", waiting }) : t("offline.due", { n: cards.length, date: saved ?? "" })) : t("offline.noneSaved")} />
        {tool === "cards" && (
          <div className="flex flex-col gap-4">
            {cards.length ? (
              <FlashcardStudy cards={cards} onRate={rate} status={waiting ? t("offline.savedHere", { n: waiting }) : undefined} />
            ) : (
              <Card>
                <p className="font-display text-2xl leading-[0.95]">{deck ? t("offline.allDone") : t("offline.noCards")}</p>
                <p className="mt-1 text-sm text-muted-foreground">
                  {deck ? t("offline.sentNote") : t("offline.howTo")}
                </p>
              </Card>
            )}
          </div>
        )}

        <Door icon={Calculator} open={tool === "calc"} onClick={() => toggle("calc")}
          title={t("offline.calc")} note={t("offline.calcNote")} />
        {tool === "calc" && <LocalCalculator />}

        <Door icon={Sigma} open={tool === "formulas"} onClick={() => toggle("formulas")}
          title={t("offline.formulas")} note={t("offline.formulasNote")} />
        {tool === "formulas" && <MathReference />}
      </section>
    </main>
  );
}

function Door({ icon: Icon, title, note, open, onClick }: {
  icon: typeof Layers; title: string; note: string; open: boolean; onClick: () => void;
}) {
  return (
    <button onClick={onClick} aria-expanded={open}
      className={`flex min-h-16 items-center gap-3 rounded-[var(--radius-lg)] bg-card px-4 py-3 text-start ring-2 ${open ? "ring-primary" : "ring-transparent hover:ring-hairline"}`}>
      <span className="grid size-10 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground">
        <Icon aria-hidden className="size-5" />
      </span>
      <span className="flex flex-col">
        <span className="font-semibold text-heading">{title}</span>
        <span className="text-sm text-muted-foreground">{note}</span>
      </span>
    </button>
  );
}
