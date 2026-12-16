// Pure helpers for B1's Today source (no app imports, so node --test can load them).
import type { TodayItem } from "./today.ts";
import type { Lesson } from "./timetable.ts";

const DOHA_OFFSET_MIN = 180;

/** ISO weekday (1 Monday .. 7 Sunday) of a moment in Doha. */
export function dohaWeekday(now: Date): number {
  const d = new Date(now.getTime() + DOHA_OFFSET_MIN * 60_000);
  return d.getUTCDay() === 0 ? 7 : d.getUTCDay();
}

/** "08:15" in Doha on the same Doha day as `now`, as an ISO instant. */
export function dohaTime(now: Date, hhmm: string): string {
  const d = new Date(now.getTime() + DOHA_OFFSET_MIN * 60_000);
  const [h, m] = hhmm.split(":").map(Number);
  return new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), h, m) - DOHA_OFFSET_MIN * 60_000).toISOString();
}

export function lessonsToday(lessons: Lesson[], now: Date, lang: string, href: string): TodayItem[] {
  const day = dohaWeekday(now);
  return lessons
    .filter((l) => l.weekday === day)
    .sort((a, b) => a.seq - b.seq)
    .map((l) => ({
      id: `b1.${l.id}`,
      source: "b1",
      kind: "lesson" as const,
      titleKey: l.week === "all" ? "b1.today.lesson" : "b1.today.lessonWeek",
      titleVars: {
        subject: (lang === "ar" && l.subject.name_ar) || l.subject.name,
        class: l.class_name ?? "",
        week: l.week,
      },
      href,
      startsAt: dohaTime(now, l.starts_at.slice(0, 5)),
      endsAt: dohaTime(now, l.ends_at.slice(0, 5)),
    }));
}
