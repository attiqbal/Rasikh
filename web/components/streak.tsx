"use client";

import { useEffect, useState } from "react";
import { Flame } from "lucide-react";
import { ApiError, get, post, type PracticeSet } from "@/lib/api";
import { Ring } from "./progress";
import { Button, Card, ErrorNote } from "./ui";
import { useLocale, useT } from "./i18n-provider";

export type Progress = {
  streak: { current: number; best: number; active_today: boolean };
  today: { answered: number; goal: number };
  week: { date: string; active: boolean }[];
};

const tz = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

export function useProgress(studentId: string) {
  const [p, setP] = useState<Progress | null>(null);
  useEffect(() => {
    get<Progress>(`/students/${studentId}/progress?tz=${encodeURIComponent(tz())}`)
      .then(setP)
      .catch(() => setP(null));
  }, [studentId]);
  return p;
}

export function StreakChip({ n }: { n: number }) {
  const t = useT();
  return (
    <span className="eyebrow inline-flex w-fit items-center gap-1.5 rounded-xs border border-energy px-2.5 py-1.5 text-energy">
      <Flame aria-hidden className="size-4" strokeWidth={1.5} />
      {t(n === 1 ? "streak.oneDay" : "streak.days", { n })}
    </span>
  );
}

/** One-letter weekday in the interface language ("M", "ن"). */
const weekday = (date: string, locale: string) =>
  new Intl.DateTimeFormat(locale, { weekday: "narrow" }).format(new Date(`${date}T12:00:00`));

// Streak, this week and the daily goal, plus one tap into today's "Daily 10".
export function DailyCard({ studentId, exam = "sat" }: { studentId: string; exam?: string }) {
  const p = useProgress(studentId);
  const t = useT();
  const locale = useLocale();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (!p) return null;
  const done = p.today.answered >= p.today.goal;

  async function daily() {
    setBusy(true);
    setError(null);
    try {
      const set = await post<PracticeSet>(`/students/${studentId}/daily-set?tz=${encodeURIComponent(tz())}${exam === "sat" ? "" : `&exam=${exam}`}`);
      window.location.href = `/app/practice/${set.id}`;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : t("streak.startFailed"));
      setBusy(false);
    }
  }

  return (
    <Card className="flex flex-col gap-4">
      <div className="flex items-center justify-between gap-4">
        <div className="flex flex-col gap-2">
          <StreakChip n={p.streak.current} />
          <p className="text-sm text-muted-foreground">
            {p.streak.current === 0
              ? t("streak.start")
              : p.streak.active_today
                ? t("streak.todayCounts")
                : t("streak.keepGoing")}
          </p>
          {p.streak.best > p.streak.current && <p className="text-xs text-muted-foreground">{t("streak.best", { n: p.streak.best })}</p>}
        </div>
        <Ring value={p.today.answered} max={p.today.goal} size={96}>
          <p className="font-display text-2xl leading-[0.95] tabular-nums">{Math.min(p.today.answered, p.today.goal)}/{p.today.goal}</p>
          <p className="text-[11px] text-muted-foreground">{t("streak.today")}</p>
        </Ring>
      </div>
      <ul className="flex justify-between" aria-label={t("streak.thisWeek")}>
        {p.week.map((d) => (
          <li key={d.date} className="flex flex-col items-center gap-1 text-xs text-muted-foreground">
            <span
              role="img"
              className={`grid size-8 place-items-center rounded-full border ${d.active ? "border-primary bg-primary text-primary-foreground" : "border-dashed border-border"}`}
              aria-label={t(d.active ? "streak.practised" : "streak.noPractice", { date: d.date })}
            >
              {d.active ? "✓" : ""}
            </span>
            {weekday(d.date, locale)}
          </li>
        ))}
      </ul>
      <ErrorNote message={error} />
      <Button onClick={daily} disabled={busy} variant={done ? "ghost" : "primary"}>
        {done ? t("streak.again") : t("streak.startDaily")}
      </Button>
    </Card>
  );
}
