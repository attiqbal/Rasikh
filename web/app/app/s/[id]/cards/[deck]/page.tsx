"use client";

import { use, useEffect, useMemo, useState } from "react";
import { HelpCircle, ListChecks, Play, Search, Shuffle } from "lucide-react";
import { ApiError, get, newKey, post } from "@/lib/api";
import { qs, type DeckDetail, type Quiz } from "@/lib/decks";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote } from "@/components/ui";
import { Chips, DraftTag, StageBar, StageLegend } from "@/components/flashcards";

type Level = "all" | "easy" | "medium" | "hard";
const STAGE_LOOK = { new: "border border-border text-muted-foreground", learning: "bg-energy text-energy-foreground", mastered: "bg-primary text-primary-foreground" };

// One deck: progress, three ways to use it (study, quiz, read the lot) and every card as a list.
export default function DeckPage({ params }: { params: Promise<{ id: string; deck: string }> }) {
  const { id, deck: deckId } = use(params);
  const [exam, setExam] = useState<string | null>(null);
  const [deck, setDeck] = useState<DeckDetail | null>(null);
  const [level, setLevel] = useState<Level>("all");
  const [size, setSize] = useState<"5" | "10" | "20">("10");
  const [find, setFind] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const e = new URLSearchParams(window.location.search).get("exam");
    setExam(e);
    get<DeckDetail>(`/students/${id}/decks/${deckId}${qs({ exam: e })}`)
      .then(setDeck)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load this deck."));
  }, [id, deckId]);

  const shown = useMemo(() => {
    const q = find.trim().toLowerCase();
    // Alphabetical by the front of the card, so a card is easy to find in the list.
    return [...(deck?.cards ?? [])].sort((a, b) => a.front.localeCompare(b.front, "en", { sensitivity: "base" })).filter((c) => (level === "all" || c.level === level) &&
      (!q || `${c.front} ${c.back} ${c.example ?? ""}`.toLowerCase().includes(q)));
  }, [deck, level, find]);

  async function quiz() {
    setBusy(true);
    setError(null);
    try {
      const q = await post<Quiz>(`/students/${id}/decks/${deckId}/quizzes`, { size: Number(size), exam }, newKey("quiz"));
      window.location.href = `/app/s/${id}/cards/quiz/${q.id}`;
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start the quiz.");
      setBusy(false);
    }
  }

  if (!deck) return error ? <ErrorNote message={error} /> : <p>Loading…</p>;
  const study = (mode: string) => `/app/s/${id}/cards/study${qs({ exam, deck: deckId, mode, level: level === "all" ? null : level })}`;
  return (
    <div className="flex flex-col gap-6">
      <PageTitle back={{ label: "Flashcards", href: `/app/s/${id}/cards${qs({ exam })}` }} title={deck.title}>
        {deck.blurb}
      </PageTitle>
      <div className="flex flex-col gap-2">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <span>{deck.count} cards · {deck.kind_label}</span>
          {deck.draft && <DraftTag />}
        </div>
        <StageBar counts={deck} />
        <StageLegend counts={deck} />
      </div>
      <ErrorNote message={error} />

      <Chips label="Difficulty" value={level} onChange={setLevel}
        options={[{ id: "all", label: "All levels" }, { id: "easy", label: "Easy" }, { id: "medium", label: "Medium" }, { id: "hard", label: "Hard" }]} />

      <div className="grid gap-3 sm:grid-cols-2">
        <Card className="flex flex-col gap-3">
          <span aria-hidden className="grid size-11 place-items-center rounded-full bg-primary text-primary-foreground"><Play className="size-5" /></span>
          <h2 className="font-display text-2xl leading-[0.95]">Study</h2>
          <p className="text-sm text-muted-foreground">
            {deck.due ? `${deck.due} due` : "Nothing due"}{deck.new ? ` · ${Math.min(deck.new, 10)} new` : ""}. Turn each card, then say how well you knew it.
          </p>
          <a href={study("due")} className="mt-auto inline-flex min-h-11 items-center justify-center rounded-full bg-primary px-5 font-semibold text-primary-foreground">Study now</a>
          <a href={study("all")} className="inline-flex min-h-10 items-center justify-center gap-2 rounded-full text-sm font-semibold text-primary hover:bg-background">
            <Shuffle aria-hidden className="size-4" /> Go through every card
          </a>
        </Card>
        <Card className="flex scroll-mt-20 flex-col gap-3">
          <span id="quiz" aria-hidden className="grid size-11 place-items-center rounded-full bg-heading text-background"><HelpCircle className="size-5" /></span>
          <h2 className="font-display text-2xl leading-[0.95]">Quiz</h2>
          <p className="text-sm text-muted-foreground">Four choices a question, each one explained. Weakest cards come first.</p>
          <Chips label="Questions" value={size} onChange={setSize} options={[{ id: "5", label: "5" }, { id: "10", label: "10" }, { id: "20", label: "20" }]} />
          <Button variant="ghost" onClick={quiz} disabled={busy} className="mt-auto">{busy ? "Starting…" : `Start a ${size}-question quiz`}</Button>
        </Card>
      </div>

      <section aria-labelledby="all-cards" className="flex flex-col gap-3">
        <h2 id="all-cards" className="flex items-center gap-2 font-display text-3xl"><ListChecks aria-hidden className="size-6 text-primary" />Every card</h2>
        <label className="relative block">
          <span className="sr-only">Search this deck</span>
          <Search aria-hidden className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <input value={find} onChange={(e) => setFind(e.target.value)} placeholder="Search this deck"
            className="min-h-11 w-full rounded-full border border-border bg-background ps-9 pe-4 text-heading placeholder:text-muted-foreground focus:border-primary" />
        </label>
        <ul className="flex flex-col divide-y divide-hairline rounded-[var(--radius-md)] bg-card">
          {shown.map((c) => (
            <li key={c.id} className="flex flex-col gap-1 px-4 py-3">
              <div className="flex items-start gap-2">
                <p className="flex-1 font-semibold text-heading">{c.front}</p>
                <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${STAGE_LOOK[c.stage]}`}>{c.stage}</span>
              </div>
              <p className="text-sm">{c.back}</p>
              {c.example && <p className="text-sm italic text-muted-foreground">{c.example}</p>}
            </li>
          ))}
          {!shown.length && <li className="px-4 py-3 text-sm text-muted-foreground">No cards match.</li>}
        </ul>
      </section>
    </div>
  );
}
