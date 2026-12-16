"use client";

import { ShieldCheck } from "lucide-react";
import type { TrapCard } from "@/lib/api";
import { useT } from "@/components/i18n-provider";

export function DraftNote({ what = "page" }: { what?: "page" | "question" }) {
  const t = useT();
  return (
    <p className="rounded-md bg-accent px-3 py-2 text-sm font-medium text-accent-foreground">
      {t(what === "question" ? "traps.draftQuestion" : "traps.draftPage")}
    </p>
  );
}

/** The short "stay safe" card: trap name, 3-second check and the checklist, with a link. */
export function SafetyCard({ card, intro, routine = false }: { card: TrapCard; intro?: string; routine?: boolean }) {
  const t = useT();
  return (
    <div className="flex flex-col gap-2 rounded-md border-2 border-primary/40 bg-muted p-4">
      <p className="flex items-center gap-2 font-display text-lg font-normal">
        <ShieldCheck aria-hidden className="size-5 text-primary" />
        {t("traps.named", { intro: intro ?? t("traps.trap"), name: card.name })}
      </p>
      <p className="text-sm">{card.one_liner}</p>
      <p className="text-sm font-semibold">{t("traps.quickCheck", { check: card.quick_check })}</p>
      <ol className="ms-5 list-decimal text-sm">
        {card.checklist.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
      <a href={`/app/traps/${card.code}`} className="text-sm font-semibold text-primary underline">
        {routine ? t("traps.learnRoutine") : t("traps.learnTrap")}
      </a>
      {card.unreviewed && <p className="text-xs text-muted-foreground">{t("traps.draftText")}</p>}
    </div>
  );
}
