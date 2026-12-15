"use client";

// Weekly teaching minutes against the ministry's rules (Rasikh 2031 B1, MOE-4). A planning aid
// for the school; it never rates a teacher or a pupil.

import { useT } from "@/components/i18n-provider";
import { camel } from "@/lib/rasikh";
import type { ClassMinutes } from "@/lib/timetable";

export function MinutesChecks({ row }: { row: ClassMinutes }) {
  const t = useT();
  if (row.checks.length === 0) return <p className="text-sm text-muted-foreground">{t("b1.minutes.noRules")}</p>;
  return (
    <ul className="flex flex-col gap-2">
      {row.checks.map((c) => (
        <li key={c.subject} className="flex flex-wrap items-baseline justify-between gap-2">
          <span className="font-medium text-heading">{t(`b1.minutes.subject.${camel(c.subject)}`)}</span>
          <span className="text-sm">
            {t("b1.minutes.planned", { planned: c.planned, required: c.required })}
            <span className={`ms-2 rounded-full border px-2 text-xs ${c.status === "short" ? "border-danger text-danger" : "border-border text-muted-foreground"}`}>
              {c.status === "upcoming"
                ? t(c.would_meet ? "b1.minutes.upcomingMet" : "b1.minutes.upcomingShort", { year: c.from_year })
                : t(`b1.minutes.status.${c.status}`)}
            </span>
          </span>
        </li>
      ))}
    </ul>
  );
}
