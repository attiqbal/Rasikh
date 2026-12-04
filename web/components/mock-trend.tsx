"use client";

import { useEffect, useState } from "react";
import { TrendingUp } from "lucide-react";
import { get, type MockTrend } from "@/lib/api";
import { deltaText, noArrowNote, trendDeltas } from "@/lib/mock-pace";
import { Card } from "@/components/ui";
import { Bar } from "@/components/progress";

const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

/**
 * Finished mocks for one course, newest first, each with its exact count, the change from the
 * mock before and a link back to its full report. Shows nothing until a mock has been finished.
 * Counts are the stored report's; no score is claimed (the label under the list says so).
 */
export function MockTrendCard({ studentId, exam, short }: { studentId: string; exam: string; short: string }) {
  const [trend, setTrend] = useState<MockTrend | null>(null);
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
  const rows = trend.mocks.map((m, i) => ({ m, delta: deltas[i], number: i + 1, note: noArrowNote(m, trend.mocks[i - 1]) })).reverse();
  return (
    <Card className="flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <span aria-hidden className="grid size-10 shrink-0 place-items-center rounded-full bg-primary/15 text-primary"><TrendingUp className="size-5" /></span>
        <h2 className="font-display text-2xl leading-[0.95]">Your mocks so far</h2>
      </div>
      <ol className="flex flex-col gap-3" reversed>
        {rows.map(({ m, delta, number, note }) => (
          <li key={m.id}>
            <a href={`/app/exam/${m.id}/report`} className="flex flex-col gap-2 rounded-md border border-border px-4 py-3 hover:border-primary">
              <span className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                <span className="font-semibold text-heading">
                  Mock {number} · {day(m.finished_at)}
                  {m.mode === "practice" && <span className="ml-2 rounded-full border border-border px-2 py-0.5 text-xs font-normal text-muted-foreground">Practice mode</span>}
                </span>
                <span className="tabular-nums text-heading">{m.correct} of {m.scored} right{m.percent !== null ? ` (${m.percent}%)` : ""}</span>
              </span>
              <Bar value={m.correct} max={Math.max(m.scored, 1)} label={`Mock ${number}: questions right`} />
              <span className="flex flex-wrap justify-between gap-x-3 text-sm text-muted-foreground">
                <span>{delta === null ? (note ?? "") : `${delta > 0 ? "▲" : delta < 0 ? "▼" : "•"} ${deltaText(delta)}`}{m.route ? ` · route: ${m.route}` : m.band != null ? ` · reached band ${m.band} of 7` : ""}</span>
                <span className="font-semibold text-primary">See the report →</span>
              </span>
            </a>
          </li>
        ))}
      </ol>
      <p className="text-sm text-muted-foreground">
        Exact counts of questions right in each finished mock. Examutor simulation; not an official {short} score. A test you ended early is not listed. Arrows compare only mocks that were run the same way.
      </p>
    </Card>
  );
}
