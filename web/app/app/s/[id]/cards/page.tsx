"use client";

import { use, useEffect, useState } from "react";
import { History, Layers, Play } from "lucide-react";
import { ApiError, get } from "@/lib/api";
import { byKind, qs, type DeckList } from "@/lib/decks";
import { PageTitle } from "@/components/app-nav";
import { useCourse } from "@/components/course";
import { Card, ErrorNote } from "@/components/ui";
import { Chips, DeckTile, StageBar, StageLegend } from "@/components/flashcards";

// Flashcards hub: one "review now" button for everything due, your misses, and the decks of the
// exam you study, grouped by kind. Sits under Practice; no new tab.
export default function Flashcards({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const course = useCourse();
  // The decks of the course on show, unless another exam is picked with the chips below.
  const [picked, setExam] = useState<string | null>(null);
  const exam = picked ?? course.exam;
  const [data, setData] = useState<DeckList | null>(null);
  const [misses, setMisses] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fromUrl = new URLSearchParams(window.location.search).get("exam");
    if (fromUrl) setExam(fromUrl);
  }, []);
  useEffect(() => {
    get<DeckList>(`/students/${id}/decks${qs({ exam })}`)
      .then(setData)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Could not load your decks."));
    get<{ cards: unknown[] }>(`/students/${id}/flashcards/due?limit=30`)
      .then((r) => setMisses(r.cards.length))
      .catch(() => setMisses(null));
  }, [id, exam]);

  if (error) return <ErrorNote message={error} />;
  if (!data) return <p>Loading…</p>;
  const t = data.totals;
  const today = Math.min(t.due + Math.min(t.new, 10), 60);
  const examQ = qs({ exam: data.exam });
  return (
    <div className="flex flex-col gap-6">
      <PageTitle back={{ label: "Practice", href: `/app/s/${id}/practice` }} title="Flashcards">
        Words, formulas, rules and traps, a few minutes a day. Cards you know come back later; cards you miss come back sooner.
      </PageTitle>

      {data.exams.length > 1 && (
        <Chips label="Exam" value={data.exam} options={data.exams.map((e) => ({ id: e.id, label: e.short }))}
          onChange={(v) => { setExam(v); setData(null); window.history.replaceState(null, "", qs({ exam: v }) || "?"); }} />
      )}

      <Card className="flex flex-col gap-4 border-2 border-primary">
        <p className="eyebrow text-primary">Today</p>
        <p className="font-display text-4xl leading-[0.9]">
          {t.count === 0 ? "No decks yet" : today ? `${today} cards, about ${Math.max(1, Math.round(today * 0.25))} min` : "All caught up"}
        </p>
        {t.count > 0 && (
          <>
            <p className="text-sm text-muted-foreground">{t.due} due for review · {Math.min(t.new, 10)} new</p>
            <StageBar counts={t} />
            <StageLegend counts={t} />
          </>
        )}
        {today > 0 ? (
          <a href={`/app/s/${id}/cards/study${examQ}`} className="inline-flex min-h-12 items-center justify-center gap-2 rounded-full bg-primary px-6 font-semibold text-primary-foreground">
            <Play aria-hidden className="size-5" /> Start today&apos;s review
          </a>
        ) : t.count === 0 ? (
          <p className="text-sm text-muted-foreground">Decks for this exam are being written and reviewed. Your misses still turn into cards below.</p>
        ) : (
          <p className="text-sm text-muted-foreground">Nothing is due. Quiz yourself on a deck, or come back tomorrow.</p>
        )}
      </Card>

      <a href={`/app/s/${id}/cards/misses`} className="flex min-h-16 items-center gap-3 rounded-[var(--radius-md)] bg-card px-4 py-3 ring-2 ring-transparent hover:ring-primary">
        <span aria-hidden className="grid size-10 place-items-center rounded-full bg-energy text-energy-foreground"><History className="size-5" /></span>
        <span className="min-w-0 flex-1">
          <span className="block font-semibold text-heading">Your misses</span>
          <span className="block text-xs text-muted-foreground">Questions you got wrong in practice and mocks, as cards</span>
        </span>
        {misses ? <span className="rounded-full bg-energy px-2 py-0.5 text-xs font-bold text-energy-foreground">{misses} due</span> : null}
      </a>

      {byKind(data.decks).map((g) => (
        <section key={g.kind} aria-labelledby={`k-${g.kind}`} className="flex flex-col gap-3">
          <h2 id={`k-${g.kind}`} className="flex items-center gap-2 font-display text-3xl"><Layers aria-hidden className="size-6 text-primary" />{g.label}</h2>
          <ul className="grid gap-2 sm:grid-cols-2">
            {g.decks.map((d) => <DeckTile key={d.id} deck={d} href={`/app/s/${id}/cards/${d.id}${examQ}`} />)}
          </ul>
        </section>
      ))}
      {data.decks.some((d) => d.draft) && (
        <p className="text-xs text-muted-foreground">Decks marked Draft are original Examutor writing that a person has not reviewed yet.</p>
      )}
    </div>
  );
}
