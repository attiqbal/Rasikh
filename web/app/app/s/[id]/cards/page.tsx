"use client";

import { use, useEffect, useState } from "react";
import { History, Layers, Play } from "lucide-react";
import { ApiError, get } from "@/lib/api";
import { byKind, qs, type DeckList } from "@/lib/decks";
import { PageTitle } from "@/components/app-nav";
import { useCourse } from "@/components/course";
import { Card, ErrorNote } from "@/components/ui";
import { Chips, DeckTile, StageBar, StageLegend } from "@/components/flashcards";
import { useT } from "@/components/i18n-provider";
import { SITE_NAME } from "@/lib/site";

// Flashcards hub: one "review now" button for everything due, your misses, and the decks of the
// exam you study, grouped by kind. Sits under Practice; no new tab.
export default function Flashcards({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const t = useT();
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
      .catch((e) => setError(e instanceof ApiError ? e.message : t("cards.loadFailed")));
    get<{ cards: unknown[] }>(`/students/${id}/flashcards/due?limit=30`)
      .then((r) => setMisses(r.cards.length))
      .catch(() => setMisses(null));
  }, [id, exam]);

  if (error) return <ErrorNote message={error} />;
  if (!data) return <p>{t("common.loading")}</p>;
  const tot = data.totals;
  const today = Math.min(tot.due + Math.min(tot.new, 10), 60);
  const examQ = qs({ exam: data.exam });
  return (
    <div className="flex flex-col gap-6">
      <PageTitle back={{ label: t("skills.practice"), href: `/app/s/${id}/practice` }} title={t("hub.flashcards")}>
        {t("cards.intro")}
      </PageTitle>

      {data.exams.length > 1 && (
        <Chips label={t("cards.exam")} value={data.exam} options={data.exams.map((e) => ({ id: e.id, label: e.short }))}
          onChange={(v) => { setExam(v); setData(null); window.history.replaceState(null, "", qs({ exam: v }) || "?"); }} />
      )}

      <Card className="flex flex-col gap-4 border-2 border-primary">
        <p className="eyebrow text-primary">{t("cards.today")}</p>
        <p className="font-display text-4xl leading-[0.9]">
          {tot.count === 0 ? t("cards.noDecks") : today ? t("cards.todayLoad", { n: today, min: Math.max(1, Math.round(today * 0.25)) }) : t("cards.caughtUp")}
        </p>
        {tot.count > 0 && (
          <>
            <p className="text-sm text-muted-foreground">{t("cards.dueNew", { due: tot.due, new: Math.min(tot.new, 10) })}</p>
            <StageBar counts={tot} />
            <StageLegend counts={tot} />
          </>
        )}
        {today > 0 ? (
          <a href={`/app/s/${id}/cards/study${examQ}`} className="inline-flex min-h-12 items-center justify-center gap-2 rounded-full bg-primary px-6 font-semibold text-primary-foreground">
            <Play aria-hidden className="size-5" /> {t("cards.startToday")}
          </a>
        ) : tot.count === 0 ? (
          <p className="text-sm text-muted-foreground">{t("cards.beingWritten")}</p>
        ) : (
          <p className="text-sm text-muted-foreground">{t("cards.nothingDue")}</p>
        )}
      </Card>

      <a href={`/app/s/${id}/cards/misses`} className="flex min-h-16 items-center gap-3 rounded-[var(--radius-md)] bg-card px-4 py-3 ring-2 ring-transparent hover:ring-primary">
        <span aria-hidden className="grid size-10 place-items-center rounded-full bg-energy text-energy-foreground"><History className="size-5" /></span>
        <span className="min-w-0 flex-1">
          <span className="block font-semibold text-heading">{t("cards.misses")}</span>
          <span className="block text-xs text-muted-foreground">{t("cards.missesBlurb")}</span>
        </span>
        {misses ? <span className="rounded-full bg-energy px-2 py-0.5 text-xs font-bold text-energy-foreground">{t("cards.due", { n: misses })}</span> : null}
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
        <p className="text-xs text-muted-foreground">{t("cards.draftNote", { name: SITE_NAME })}</p>
      )}
    </div>
  );
}
