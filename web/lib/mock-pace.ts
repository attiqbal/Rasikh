// Words and numbers for the mock pacing breakdown and the trend across mocks. The server works
// out every figure (backend mock_pace.py, `mock-pace-v1`); this file only words them.
import type { MockTrendRow, Report } from "./api.ts";

export type SectionPace = Report["pacing"]["sections"][string];

/** 75 -> "1 min 15 s", 45 -> "45 s", 120 -> "2 min". */
export function span(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  const m = Math.floor(s / 60);
  const rest = s % 60;
  if (m === 0) return `${rest} s`;
  return rest === 0 ? `${m} min` : `${m} min ${rest} s`;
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

/** Change in percent correct from the mock before; null for the first mock or missing data. */
export function trendDeltas(mocks: MockTrendRow[]): (number | null)[] {
  return mocks.map((m, i) => {
    const before = mocks[i - 1];
    return i === 0 || m.percent === null || before.percent === null ? null : m.percent - before.percent;
  });
}

export function deltaText(delta: number | null): string {
  if (delta === null) return "";
  if (delta === 0) return "same as the mock before";
  return `${delta > 0 ? "up" : "down"} ${Math.abs(delta)} percentage ${Math.abs(delta) === 1 ? "point" : "points"}`;
}
