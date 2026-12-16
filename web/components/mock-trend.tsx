"use client";

import { useEffect, useState } from "react";
import { TrendingUp } from "lucide-react";
import { get, type MockTrend } from "@/lib/api";
import { deltaKey, noArrowNoteKey, trendDeltas } from "@/lib/mock-pace";
import { SITE_NAME } from "@/lib/site";
import { Card } from "@/components/ui";
import { Bar } from "@/components/progress";
import { useLocale, useT } from "@/components/i18n-provider";

const day = (iso: string, locale: string) => new Date(iso).toLocaleDateString(locale, { day: "numeric", month: "short", year: "numeric" });

/**
 * Finished mocks for one course, newest first, each with its exact count, the change from the
 * mock before and a link back to its full report. Shows nothing until a mock has been finished.
 * Counts are the stored report's; no score is claimed (the label under the list says so).
 */
export function MockTrendCard({ studentId, exam, short }: { studentId: string; exam: string; short: string }) {
  const [trend, setTrend] = useState<MockTrend | null>(null);
  const t = useT();
  const locale = useLocale();
  useEffect(() => {
    let live = true;
    setTrend(null);
    get<MockTrend>(`/students/${studentId}/exams/history?exam=${encodeURIComponent(exam)}`)
      .then((t) => { if (live) setTrend(t); })
      .catch(() => undefined); // the list is a convenience; the Mock tab works without it
    return () => { live = false; };
  }, [studentId, exam]);
  if (!trend || trend.mocks.length === 0) return null;
  const deltas = trendDeltas(trend.mocks);
  const rows = trend.mocks.map((m, i) => ({ m, delta: deltas[i], number: i + 1, note: noArrowNoteKey(m, trend.mocks[i - 1]) })).reverse();
  return (
    <Card className="flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <span aria-hidden className="grid size-10 shrink-0 place-items-center rounded-full bg-primary/15 text-primary"><TrendingUp className="size-5" /></span>
        <h2 className="font-display text-2xl leading-[0.95]">{t("trend.title")}</h2>
      </div>
      <ol className="flex flex-col gap-3" reversed>
        {rows.map(({ m, delta, number, note }) => (
          <li key={m.id}>
            <a href={`/app/exam/${m.id}/report`} className="flex flex-col gap-2 rounded-md border border-border px-4 py-3 hover:border-primary">
              <span className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                <span className="font-semibold text-heading">
                  {t("trend.mockOn", { n: number, date: day(m.finished_at, locale) })}
                  {m.mode === "practice" && <span className="ms-2 rounded-full border border-border px-2 py-0.5 text-xs font-normal text-muted-foreground">{t("trend.practiceMode")}</span>}
                </span>
                <span className="tabular-nums text-heading">{t("trend.right", { correct: m.correct, scored: m.scored })}{m.percent !== null ? ` (${m.percent}%)` : ""}</span>
              </span>
              <Bar value={m.correct} max={Math.max(m.scored, 1)} label={t("trend.barLabel", { n: number })} />
              <span className="flex flex-wrap justify-between gap-x-3 text-sm text-muted-foreground">
                <span>
                  {delta === null ? (note ? t(`trend.note.${note}`) : "") : `${delta > 0 ? "▲" : delta < 0 ? "▼" : "•"} ${t(`trend.delta.${deltaKey(delta).key}`, { n: deltaKey(delta).n })}`}
                  {m.route ? ` · ${t("trend.route", { route: m.route })}` : m.band != null ? ` · ${t("trend.band", { band: m.band })}` : ""}
                </span>
                <span className="font-semibold text-primary">{t("trend.seeReport")}</span>
              </span>
            </a>
          </li>
        ))}
      </ol>
      <p className="text-sm text-muted-foreground">
        {t("trend.footer", { name: SITE_NAME, short })}
      </p>
    </Card>
  );
}
