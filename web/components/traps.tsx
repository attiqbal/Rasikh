import { ShieldCheck } from "lucide-react";
import type { TrapCard } from "@/lib/api";

export function DraftNote({ what = "page" }: { what?: string }) {
  return (
    <p className="rounded-md bg-accent px-3 py-2 text-sm font-medium text-accent-foreground">
      Draft {what}, not yet approved by a reviewer. Private testing only.
    </p>
  );
}

/** The short "stay safe" card: trap name, 3-second check and the checklist, with a link. */
export function SafetyCard({ card, intro }: { card: TrapCard; intro?: string }) {
  return (
    <div className="flex flex-col gap-2 rounded-md border-2 border-primary/40 bg-muted p-4">
      <p className="flex items-center gap-2 font-display text-lg font-normal">
        <ShieldCheck aria-hidden className="size-5 text-primary" />
        {intro ?? "Trap"}: {card.name}
      </p>
      <p className="text-sm">{card.one_liner}</p>
      <p className="text-sm font-semibold">Quick check: {card.quick_check}</p>
      <ol className="ml-5 list-decimal text-sm">
        {card.checklist.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
      <a href={`/app/traps/${card.code}`} className="text-sm font-semibold text-primary underline">
        {intro?.startsWith("Stay safe") ? "Learn this routine" : "Learn this trap"}
      </a>
      {card.unreviewed && <p className="text-xs text-muted-foreground">Draft text, awaiting review.</p>}
    </div>
  );
}
