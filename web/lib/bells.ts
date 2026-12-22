// Bell schedules per day (item 29). Many Qatar schools run a shorter Thursday, so each school day
// can have its own periods. Pure helpers, tested alone; the editor is in the school timetable page.

export type BellRow = { label: string; starts_at: string; ends_at: string; kind: "lesson" | "break" };
type PeriodLike = BellRow & { weekday: number; seq: number };

const DEFAULT: BellRow[] = [{ label: "1", starts_at: "07:30", ends_at: "08:15", kind: "lesson" }];

/** Each school day's rows in period order. A day with none takes the first day's rows. */
export function bellsByDay(periods: PeriodLike[], days: number[]): Record<number, BellRow[]> {
  const out: Record<number, BellRow[]> = {};
  for (const d of days) {
    out[d] = periods.filter((p) => p.weekday === d).sort((a, b) => a.seq - b.seq)
      .map(({ label, starts_at, ends_at, kind }) => ({ label, starts_at, ends_at, kind }));
  }
  const first = days.map((d) => out[d]).find((r) => r.length > 0) ?? DEFAULT;
  for (const d of days) if (out[d].length === 0) out[d] = first.map((r) => ({ ...r }));
  return out;
}

/** Whether every school day has the same bells (then the editor shows one list). */
export function sameEveryDay(byDay: Record<number, BellRow[]>, days: number[]): boolean {
  const key = (rows: BellRow[]) => JSON.stringify(rows);
  return days.every((d) => key(byDay[d] ?? []) === key(byDay[days[0]] ?? []));
}

/** The whole week to save: one list for every day, or each day's own. */
export function weekPeriods(byDay: Record<number, BellRow[]>, days: number[], same: boolean): PeriodLike[] {
  return days.flatMap((weekday) => (same ? byDay[days[0]] : byDay[weekday]).map((r, i) => ({ weekday, seq: i + 1, ...r })));
}

/** A lesson dropped on a cell: where it goes, or null if it stays (same place or a break). */
export function dropTarget(periods: (PeriodLike & { id: string })[], lessonPeriod: string, weekday: number, seq: number): string | null {
  const p = periods.find((x) => x.weekday === weekday && x.seq === seq);
  if (!p || p.kind !== "lesson" || p.id === lessonPeriod) return null;
  return p.id;
}
