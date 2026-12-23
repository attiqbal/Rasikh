"use client";

// A school week as a table (Rasikh 2031 B1): school days across, periods down, in the school's
// own order (Sunday first in Qatar). A real <table> with headers, so screen readers announce the
// day and period of each lesson (WCAG 2.2 AA); it scrolls sideways on a narrow screen.

import type { ReactNode } from "react";
import { useLocale, useT } from "@/components/i18n-provider";
import { WEEKDAY_KEYS, type Lesson, type Week } from "@/lib/timetable";

export function subjectName(s: Lesson["subject"], locale: string): string {
  return locale === "ar" && s.name_ar ? s.name_ar : s.name;
}

export function TimetableWeek({ week, caption, show = "class", cell }: {
  week: Week; caption: string; show?: "class" | "subject" | "both";
  cell?: (weekday: number, seq: number, lessons: Lesson[]) => ReactNode;
}) {
  const t = useT();
  const locale = useLocale();
  const seqs = [...new Set(week.periods.map((p) => p.seq))].sort((a, b) => a - b);
  const label = (seq: number) => week.periods.find((p) => p.seq === seq);
  if (week.periods.length === 0) return <p className="text-muted-foreground">{t("b1.week.noPeriods")}</p>;
  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={caption}>
      <table className="w-full min-w-[36rem] border-collapse text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            <th scope="col" className="p-2 text-start text-muted-foreground">{t("b1.week.period")}</th>
            {week.school_days.map((d) => (
              <th key={d} scope="col" className="p-2 text-start font-semibold text-heading">{t(`b1.day.${WEEKDAY_KEYS[d]}`)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {seqs.map((seq) => {
            const p = label(seq);
            return (
              <tr key={seq} className="border-t border-border align-top">
                <th scope="row" className="p-2 text-start font-normal">
                  <span className="block font-medium text-heading">{p?.label}</span>
                  {p && <span dir="ltr" className="text-xs text-muted-foreground">{p.starts_at}–{p.ends_at}</span>}
                </th>
                {week.school_days.map((d) => {
                  const period = week.periods.find((x) => x.weekday === d && x.seq === seq);
                  const here = week.lessons.filter((l) => l.weekday === d && l.seq === seq);
                  return (
                    <td key={d} className={`p-2 ${period?.kind === "break" ? "bg-[#2a2a2a] text-muted-foreground" : ""}`}>
                      {!period ? null : period.kind === "break" ? t("b1.week.break") : cell ? cell(d, seq, here) : (
                        <ul className="flex flex-col gap-1">
                          {here.map((l) => (
                            <li key={l.id}>
                              <span className="font-medium text-heading">{show === "class" ? l.class_name : subjectName(l.subject, locale)}</span>
                              {show === "both" && <span className="block">{l.class_name}</span>}
                              {l.week !== "all" && <span className="ms-1 text-xs">{t("b1.week.weekX", { w: l.week })}</span>}
                              {l.room && <span className="block text-xs text-muted-foreground">{l.room}</span>}
                              {l.teacher && <bdi className="block text-xs text-muted-foreground">{l.teacher}</bdi>}
                            </li>
                          ))}
                        </ul>
                      )}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
