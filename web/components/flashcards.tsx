"use client";

import type { ReactNode } from "react";
import { BookOpen, Lightbulb, RotateCcw } from "lucide-react";
import { RATINGS, stageShares, type Counts, type DeckSummary, type Rating, type StudyCard } from "@/lib/decks";
import { useT } from "@/components/i18n-provider";

// Building blocks of the flashcard pages: progress bars, deck tiles, the flip card and the
// rating buttons. Lime marks what is mastered, orange what is being learned; new is plain.

export function StageBar({ counts, className = "" }: { counts: Counts & { count: number }; className?: string }) {
  const s = stageShares(counts);
  const t = useT();
  return (
    <div className={`flex h-2 w-full overflow-hidden rounded-full bg-muted ${className}`} role="img"
      aria-label={t("cards.stages", { mastered: counts.mastered, learning: counts.learning, new: counts.new })}>
      <span className="bg-primary" style={{ width: `${s.mastered}%` }} />
      <span className="bg-energy" style={{ width: `${s.learning}%` }} />
    </div>
  );
}

export function StageLegend({ counts }: { counts: Counts }) {
  const t = useT();
  const item = (dot: string, n: number, label: string) => (
    <span className="inline-flex items-center gap-1.5"><span aria-hidden className={`size-2.5 rounded-full ${dot}`} />{n} {label}</span>
  );
  return (
    <p className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
      {item("bg-primary", counts.mastered, t("cards.mastered"))}
      {item("bg-energy", counts.learning, t("cards.learning"))}
      {item("bg-muted ring-1 ring-border", counts.new, t("cards.new"))}
    </p>
  );
}

export function DraftTag() {
  const t = useT();
  return <span className="rounded-full border border-warning px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-warning">{t("video.draft")}</span>;
}

export function DeckTile({ deck, href }: { deck: DeckSummary; href: string }) {
  const t = useT();
  return (
    <li>
      <a href={href} className="flex h-full flex-col gap-3 rounded-[var(--radius-md)] bg-card p-4 ring-2 ring-transparent hover:ring-primary">
        <span className="flex items-start gap-2">
          <span className="min-w-0 flex-1">
            <span className="block font-semibold leading-tight text-heading">{deck.title}</span>
            <span className="mt-0.5 block text-xs text-muted-foreground">{t("cards.count", { n: deck.count })}</span>
          </span>
          {deck.due > 0 && <span className="rounded-full bg-primary px-2 py-0.5 text-xs font-bold text-primary-foreground">{t("cards.due", { n: deck.due })}</span>}
          {deck.draft && <DraftTag />}
        </span>
        <StageBar counts={deck} className="mt-auto" />
      </a>
    </li>
  );
}

export function Chips<T extends string>({ label, value, options, onChange }: {
  label: string; value: T; options: { id: T; label: string }[]; onChange: (v: T) => void;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="flex flex-wrap gap-2">
      {options.map((o) => (
        <button key={o.id} type="button" role="radio" aria-checked={value === o.id} onClick={() => onChange(o.id)}
          className={`min-h-10 rounded-full px-4 text-sm font-semibold ${value === o.id ? "bg-heading text-background" : "border border-border text-heading hover:border-primary"}`}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

/**
 * The card itself. Tap (or Space) turns it over. Both faces stay in the page for screen readers;
 * the hidden face is marked aria-hidden so only the visible side is read.
 */
export function FlipCard({ card, flipped, onFlip, footer }: {
  card: StudyCard; flipped: boolean; onFlip: () => void; footer?: ReactNode;
}) {
  const reduce = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const t = useT();
  const face = "absolute inset-0 flex flex-col gap-3 overflow-y-auto rounded-[var(--radius-lg)] p-6 [backface-visibility:hidden]";
  return (
    <div className="[perspective:1400px]">
      <button type="button" onClick={onFlip} aria-label={flipped ? t("cards.showQuestion") : t("cards.turnOver")}
        className={`relative block min-h-[22rem] w-full text-start ${reduce ? "" : "transition-transform duration-500"} [transform-style:preserve-3d] ${flipped ? "[transform:rotateY(180deg)]" : ""}`}>
        <span aria-hidden={flipped} className={`${face} bg-card ring-1 ring-hairline`}>
          <span className="flex items-center gap-2 text-xs text-muted-foreground">
            <span className="eyebrow text-primary">{card.deck_title}</span>
            <span aria-hidden>·</span>
            <span className="capitalize">{t(`practice.levelWord.${card.level === "easy" ? "easy" : card.level === "hard" ? "hard" : "medium"}`)}</span>
            {card.stage === "new" && <span className="ms-auto rounded-full bg-heading px-2 py-0.5 text-[10px] font-bold uppercase text-background">{t("cards.newTag")}</span>}
          </span>
          <span className={`my-auto block text-heading ${card.kind === "vocab" ? "font-display text-5xl leading-[0.95] tracking-[-0.03em]" : "text-2xl font-semibold leading-snug"}`}>
            {card.front}
          </span>
          <span className="inline-flex items-center gap-1.5 text-sm text-muted-foreground"><RotateCcw aria-hidden className="size-4" /> {t("cards.tapTurn")}</span>
        </span>
        <span aria-hidden={!flipped} className={`${face} bg-heading text-background [transform:rotateY(180deg)]`}>
          <span className="eyebrow text-background/70">{card.front}</span>
          <span className="block text-2xl font-semibold leading-snug">{card.back}</span>
          {card.example && (
            <span className="flex gap-2 rounded-[var(--radius-md)] bg-background/10 p-3 text-base">
              <Lightbulb aria-hidden className="mt-0.5 size-4 shrink-0" />
              <span><span className="font-semibold">{t("cards.example")} </span>{card.example}</span>
            </span>
          )}
          {card.changed && <span className="text-xs">{t("cards.changed")}</span>}
        </span>
      </button>
      {footer}
    </div>
  );
}

export function GoDeeper({ studentId, card }: { studentId: string; card: StudyCard }) {
  if (!card.lesson_id) return null;
  const t = useT();
  return (
    <a href={`/app/s/${studentId}/lessons/${card.lesson_id}`} className="mt-3 inline-flex min-h-10 items-center gap-2 rounded-full px-3 text-sm font-semibold text-primary hover:bg-card">
      <BookOpen aria-hidden className="size-4" /> {t("cards.goDeeper")}
    </a>
  );
}

export function RatingBar({ next, onRate, disabled }: { next: Record<Rating, string>; onRate: (r: Rating) => void; disabled?: boolean }) {
  const t = useT();
  const look: Record<Rating, string> = {
    again: "border-2 border-danger text-danger hover:bg-danger hover:text-background",
    hard: "border-2 border-energy text-energy hover:bg-energy hover:text-background",
    good: "border-2 border-primary text-heading hover:bg-primary hover:text-primary-foreground",
    easy: "bg-primary text-primary-foreground hover:brightness-105",
  };
  return (
    <div className="grid grid-cols-4 gap-1.5 sm:gap-2 [&>button]:min-w-0" role="group" aria-label={t("cards.howWell")}>
      {RATINGS.map((r) => (
        <button key={r.id} type="button" disabled={disabled} onClick={() => onRate(r.id)}
          aria-keyshortcuts={r.key} className={`flex min-h-14 flex-col items-center justify-center rounded-[var(--radius-md)] px-1 text-xs font-semibold disabled:opacity-50 min-[400px]:text-sm ${look[r.id]}`}>
          {t(`cards.rating.${r.id}`)}
          <span className="text-[11px] font-normal opacity-80">{next[r.id]}</span>
        </button>
      ))}
    </div>
  );
}

/** Small "x of n" progress line used by study and quiz sessions. */
export function SessionProgress({ done, total, label }: { done: number; total: number; label: string }) {
  const pct = total ? Math.round((done / total) * 100) : 0;
  return (
    <div className="flex items-center gap-3">
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted" role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={total} aria-valuenow={done}>
        <span className="block h-full bg-primary transition-[width]" style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs tabular-nums text-muted-foreground">{done}/{total}</span>
    </div>
  );
}

