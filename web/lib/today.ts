// Today view (B12): each person sees only what matters now. Streams contribute items through
// sources (B1 lessons, B3 work due, B5 messages, B6 concerns for the welfare lead...). B12 owns
// the ordering, the cap and the calm rules:
// - few items: at most TODAY_LIMIT, the rest folded behind "later" (less screen time);
// - no streaks, points, rankings or comparison with other pupils, ever;
// - pupils see nothing in quiet hours except what is due before the next school day starts;
// - ordering is deterministic: "now" items, then by due time, then by kind, then title.

export type Audience = "pupil" | "staff" | "parent";

export type TodayItem = {
  id: string;
  /** Which stream produced it, for example "b3". */
  source: string;
  kind: "lesson" | "task" | "message" | "concern" | "check" | "notice";
  /** Message key and variables for the title; items never carry raw text from other pupils. */
  titleKey: string;
  titleVars?: Record<string, string | number>;
  /** Variables that are message keys themselves (a subject's name): the view translates them. */
  varKeys?: Record<string, string>;
  href: string;
  /** ISO start and end for things happening at a time (a lesson); due for things to finish. */
  startsAt?: string;
  endsAt?: string;
  dueAt?: string;
  /** Rough minutes it will take; the view shows a total so nobody is overloaded. */
  minutes?: number;
  /** Pen, keyboard, voice: what the task accepts. Shown as small icons. */
  inputs?: ("ink" | "keyboard" | "voice" | "photo")[];
};

/** Forbidden in Today on purpose: the guardrail from BUILD_2031.md "Features from the future". */
export const FORBIDDEN_KEYS = /streak|rank|leaderboard|points|xp|percentile|emotion|mood/i;

export type TodaySource = { id: string; audience: Audience[]; load(): Promise<TodayItem[]> };

const SOURCES: TodaySource[] = [];

export function registerTodaySource(s: TodaySource): void {
  const i = SOURCES.findIndex((x) => x.id === s.id);
  if (i >= 0) SOURCES[i] = s;
  else SOURCES.push(s);
}

export function todaySources(audience: Audience): TodaySource[] {
  return SOURCES.filter((s) => s.audience.includes(audience));
}

export const TODAY_LIMIT = 5;
const KIND_ORDER: TodayItem["kind"][] = ["concern", "lesson", "check", "task", "message", "notice"];

export function isNow(item: TodayItem, now: Date): boolean {
  if (!item.startsAt) return false;
  const start = Date.parse(item.startsAt);
  const end = item.endsAt ? Date.parse(item.endsAt) : start + 60 * 60 * 1000;
  return now.getTime() >= start - 10 * 60 * 1000 && now.getTime() < end;
}

const when = (i: TodayItem) => Date.parse(i.startsAt ?? i.dueAt ?? "9999-12-31T00:00:00Z");

export type QuietHours = { start: string; end: string } | null; // "20:00", "07:00" local time

export function inQuietHours(now: Date, quiet: QuietHours, minutesOffset = 180): boolean {
  if (!quiet) return false;
  const local = (now.getUTCHours() * 60 + now.getUTCMinutes() + minutesOffset + 1440) % 1440;
  const toMin = (s: string) => Number(s.slice(0, 2)) * 60 + Number(s.slice(3, 5));
  const a = toMin(quiet.start), b = toMin(quiet.end);
  return a <= b ? local >= a && local < b : local >= a || local < b;
}

export type TodayPlan = { now: TodayItem[]; next: TodayItem[]; later: TodayItem[]; minutes: number; quiet: boolean };

/**
 * Arrange items for the view. Qatar is UTC+3 all year, the default offset for quiet hours.
 * Items with forbidden keys (streaks, ranks...) are dropped, whoever sent them.
 */
export function planToday(items: TodayItem[], opts: { now: Date; audience: Audience; quiet?: QuietHours; offsetMinutes?: number; limit?: number }): TodayPlan {
  const limit = opts.limit ?? TODAY_LIMIT;
  const quiet = opts.audience !== "staff" && inQuietHours(opts.now, opts.quiet ?? null, opts.offsetMinutes);
  const seen = new Set<string>();
  const clean = items.filter((i) => {
    const key = `${i.source}:${i.id}`;
    if (seen.has(key) || FORBIDDEN_KEYS.test(i.titleKey)) return false;
    seen.add(key);
    // A finished lesson is gone; an overdue task stays (without nagging).
    if (i.endsAt && Date.parse(i.endsAt) <= opts.now.getTime()) return false;
    return true;
  });
  const visible = quiet ? clean.filter((i) => i.kind === "concern" || i.kind === "notice") : clean;
  const sorted = [...visible].sort((a, b) =>
    Number(isNow(b, opts.now)) - Number(isNow(a, opts.now)) ||
    when(a) - when(b) ||
    KIND_ORDER.indexOf(a.kind) - KIND_ORDER.indexOf(b.kind) ||
    (a.titleKey < b.titleKey ? -1 : a.titleKey > b.titleKey ? 1 : 0),
  );
  const now = sorted.filter((i) => isNow(i, opts.now));
  const rest = sorted.filter((i) => !isNow(i, opts.now));
  const room = Math.max(0, limit - now.length);
  const next = rest.slice(0, room);
  const later = rest.slice(room);
  const minutes = [...now, ...next].reduce((m, i) => m + (i.minutes ?? 0), 0);
  return { now, next, later, minutes, quiet };
}

/** Load every source for this audience; a failing source is skipped, never blocks the view. */
export async function loadToday(audience: Audience): Promise<{ items: TodayItem[]; failed: string[] }> {
  const sources = todaySources(audience);
  const results = await Promise.allSettled(sources.map((s) => s.load()));
  const items: TodayItem[] = [];
  const failed: string[] = [];
  results.forEach((r, i) => (r.status === "fulfilled" ? items.push(...r.value) : failed.push(sources[i].id)));
  return { items, failed };
}

/** Greeting by local (Doha) time of day. */
export function partOfDay(now: Date, offsetMinutes = 180): "morning" | "afternoon" | "evening" {
  const h = Math.floor(((now.getUTCHours() * 60 + now.getUTCMinutes() + offsetMinutes + 1440) % 1440) / 60);
  return h < 12 ? "morning" : h < 17 ? "afternoon" : "evening";
}
