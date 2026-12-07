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

  const toggle = (t: Tool) => setTool((cur) => (cur === t ? null : t));
  const saved = deck ? new Date(deck.saved_at).toLocaleDateString(undefined, { day: "numeric", month: "short" }) : null;

  return (
    <main id="main" className="mx-auto flex min-h-dvh max-w-2xl flex-col gap-5 px-4 pb-safe pt-6">
      <Logo />
      <div className="flex flex-col gap-2">
        <p className="eyebrow flex items-center gap-2 text-warning">
          <WifiOff aria-hidden className="size-4" />
          {online ? "Connection is back" : "No connection"}
        </p>
        <h1 className="font-display text-5xl uppercase leading-[0.85] tracking-[-0.04em]">
          {online ? "Back online" : "You are offline"}
        </h1>
        <p className="text-muted-foreground">
          {online
            ? "Reload to carry on where you were."
            : "This page needs the internet. While you wait, you can still study with what is saved on this device."}
        </p>
        <Button onClick={() => window.location.reload()} className="mt-1 w-fit">
          <RefreshCw aria-hidden className="size-4" /> Try again
        </Button>
      </div>

      <Card className="flex gap-3">
        <Timer aria-hidden className="mt-0.5 size-5 shrink-0 text-primary" />
        <div className="flex flex-col gap-1">
          <h2 className="font-semibold text-heading">In the middle of a mock?</h2>
          <p className="text-sm">
            The clock keeps running on our server while you are offline, just as it would on test day.
            Answers you already picked are saved on this device and sent as soon as you reconnect, so
            reopen the mock the moment you are back online. If a problem on our side cost you time, tell
            the examiner: support can add minutes or let you start again.
          </p>
        </div>
      </Card>

      <section aria-label="Study offline" className="flex flex-col gap-3">
        <h2 className="font-display text-2xl uppercase leading-none">Study offline</h2>

        <Door icon={Layers} open={tool === "cards"} onClick={() => toggle("cards")}
          title="Flashcards"
          note={deck ? `${cards.length} due, saved ${saved}${waiting ? `. ${waiting} reviews waiting to send` : ""}` : "None saved yet: open Flashcards once while online"} />
        {tool === "cards" && (
          <div className="flex flex-col gap-4">
            {cards.length ? (
              <FlashcardStudy cards={cards} onRate={rate} status={waiting ? `${waiting} saved on this device.` : undefined} />
            ) : (
              <Card>
                <p className="font-display text-2xl leading-[0.95]">{deck ? "All done for now." : "No cards on this device."}</p>
                <p className="mt-1 text-sm text-muted-foreground">
                  {deck
                    ? "Your reviews are sent and new cards are picked up next time you open Flashcards online."
                    : "Open Practice, then Flashcards, while online. The cards due then are kept here for offline study."}
                </p>
              </Card>
            )}
          </div>
        )}

        <Door icon={Calculator} open={tool === "calc"} onClick={() => toggle("calc")}
          title="Calculator and graphs" note="The built-in calculator works with no signal" />
        {tool === "calc" && <LocalCalculator />}

        <Door icon={Sigma} open={tool === "formulas"} onClick={() => toggle("formulas")}
          title="Formula sheet" note="Area, volume, triangles and angles" />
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
