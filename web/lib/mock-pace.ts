// Words and numbers for the mock pacing breakdown and the trend across mocks. The server works
// out every figure (backend mock_pace.py, `mock-pace-v1`); this file only words them.
import type { MockTrendRow, Report } from "./api.ts";

export type SectionPace = Report["pacing"]["sections"][string];

/** 75 -> "1 min 15 s", 45 -> "45 s", 120 -> "2 min". */
export function span(seconds: number, units: { s: string; min: string } = { s: "s", min: "min" }): string {
  const s = Math.max(0, Math.round(seconds));
  const m = Math.floor(s / 60);
  const rest = s % 60;
  if (m === 0) return `${rest} ${units.s}`;
  return rest === 0 ? `${m} ${units.min}` : `${m} ${units.min} ${rest} ${units.s}`;
}

export const PACE_LABEL: Record<"rushed" | "steady" | "slow", string> = {
  rushed: "Rushed",
  steady: "On pace",
  slow: "Slow",
};

/** One plain sentence of advice for a section, from its counts. Null when nothing was timed. */
export function paceAdvice(p: SectionPace): string | null {
  if (!p.timed || p.median_seconds === null) return null;
  if (p.rushed_misses > 0 && p.rushed_misses >= p.slow_misses) {
    return `${count(p.rushed_misses, "miss", "misses")} came from answers given in a hurry. Slow down and read the whole question before choosing.`;
  }
  if (p.slow_misses > 0) {
    return `${count(p.slow_misses, "miss", "misses")} took far longer than the test allows. When a question drags, pick your best answer, mark it and move on.`;
  }
  if (p.slow_correct > 0) {
    return `${count(p.slow_correct, "right answer", "right answers")} cost a lot of time. A quicker method for those would buy time elsewhere.`;
  }
  if (p.target_seconds !== null && p.median_seconds > p.target_seconds) {
    return "Your usual time per question is above what the test allows. Practise this section against the clock.";
  }
  return "Your pace matched the test. Keep it.";
}

const count = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

/**
 * The same advice as paceAdvice, as a message key and its count, for the translated interface
 * (keys under report.advice in web/messages). Null when nothing was timed.
 */
export function paceAdviceKey(p: SectionPace): { key: string; n: number } | null {
  if (!p.timed || p.median_seconds === null) return null;
  if (p.rushed_misses > 0 && p.rushed_misses >= p.slow_misses) return { key: p.rushed_misses === 1 ? "rushedOne" : "rushed", n: p.rushed_misses };
  if (p.slow_misses > 0) return { key: p.slow_misses === 1 ? "slowOne" : "slow", n: p.slow_misses };
  if (p.slow_correct > 0) return { key: p.slow_correct === 1 ? "slowRightOne" : "slowRight", n: p.slow_correct };
  if (p.target_seconds !== null && p.median_seconds > p.target_seconds) return { key: "overPace", n: 0 };
  return { key: "onPace", n: 0 };
}

/**
 * Two mocks can be compared by their raw percent only when they were run the same way: both
 * complete, and either the same route (SAT, GRE: a student who improves is served the harder
 * second module, so the raw percent can fall while ability rises) or about the same band (GMAT).
 */
export function comparable(a: MockTrendRow, b: MockTrendRow): boolean {
  if (a.incomplete || b.incomplete) return false;
  if (a.route != null || b.route != null) return a.route === b.route;
  if (a.band != null && b.band != null) return Math.abs(a.band - b.band) <= 0.5;
  return true;
}

/** Change in percent correct from the mock before; null for the first mock, missing data, or a
 * mock that cannot fairly be compared with it (see `comparable`). */
export function trendDeltas(mocks: MockTrendRow[]): (number | null)[] {
  return mocks.map((m, i) => {
    const before = mocks[i - 1];
    if (i === 0 || m.percent === null || before.percent === null || !comparable(m, before)) return null;
    return m.percent - before.percent;
  });
}

/** Why a mock has no arrow, when it has none: a short note for the trend list. */
export function noArrowNote(m: MockTrendRow, before: MockTrendRow | undefined): string | null {
  if (m.incomplete) return "Not counted: a whole section was left empty";
  if (!before) return "Your starting point";
  if (before.incomplete || m.percent === null || before.percent === null) return null;
  if (!comparable(m, before)) return "A different route from the mock before, so not compared";
  return null;
}

export function deltaText(delta: number | null): string {
  if (delta === null) return "";
  if (delta === 0) return "same as the mock before";
  return `${delta > 0 ? "up" : "down"} ${Math.abs(delta)} percentage ${Math.abs(delta) === 1 ? "point" : "points"}`;
}

/** noArrowNote as a message key under trend.note.* (for translated pages). */
export function noArrowNoteKey(m: MockTrendRow, before: MockTrendRow | undefined): "notCounted" | "start" | "differentRoute" | null {
  if (m.incomplete) return "notCounted";
  if (!before) return "start";
  if (before.incomplete || m.percent === null || before.percent === null) return null;
  if (!comparable(m, before)) return "differentRoute";
  return null;
}

/** deltaText as a message key under trend.delta.* and its number (for translated pages). */
export function deltaKey(delta: number): { key: "same" | "up" | "upOne" | "down" | "downOne"; n: number } {
  const n = Math.abs(delta);
  if (delta === 0) return { key: "same", n };
  return { key: `${delta > 0 ? "up" : "down"}${n === 1 ? "One" : ""}` as "up" | "upOne" | "down" | "downOne", n };
}
