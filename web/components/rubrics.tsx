"use client";

// Mark schemes (rubrics, Rasikh B3): what good work looks like, in words, with the points for each
// level. Pupils see the same words before they start.

import { useT, useLocale } from "@/components/i18n-provider";
import type { Criterion, Rubric, Words } from "@/lib/assignments";

export function useWords() {
  const locale = useLocale();
  return (w: Words) => (locale === "ar" ? w.ar ?? w.en : w.en ?? w.ar) ?? "";
}

/** The newest published version of each mark scheme. */
export function latest(all: Rubric[]): Rubric[] {
  const best = new Map<string, Rubric>();
  for (const r of all) if (r.status === "published" && r.version >= (best.get(r.family_id)?.version ?? 0)) best.set(r.family_id, r);
  return [...best.values()].sort((a, b) => a.title.localeCompare(b.title));
}

/** What the work is marked on, for the pupil; after feedback, the level they reached is marked. */
export function Criteria({ criteria, levels }: { criteria: Criterion[]; levels?: Record<string, number> | null }) {
  const t = useT();
  const words = useWords();
  return (
    <details open={!!levels}>
      <summary className="min-h-11 cursor-pointer py-2 text-sm underline">{t("rubric.whatGoodLooksLike")}</summary>
      <dl className="flex flex-col gap-3">
        {criteria.map((c) => (
          <div key={c.code}>
            <dt className="font-medium text-heading">{words(c)}</dt>
            {c.levels.map((l) => {
              const mine = levels?.[c.code] === l.points;
              return <dd key={l.points} className={`text-sm ${mine ? "font-semibold text-heading" : "text-muted-foreground"}`}>{t("rubric.levelLine", { points: l.points, text: words(l) })}{mine && ` · ${t("rubric.yours")}`}</dd>;
            })}
          </div>
        ))}
      </dl>
    </details>
  );
}
