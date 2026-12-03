// Time a mock question has been on screen, added up over every visit to it. The exam page sends
// it with each change (`dwell_ms`) and the report turns it into the pacing breakdown. A study
// aid only: the server clock alone decides when a module ends, and time never changes a mark.
export type Dwell = { spent: Record<number, number>; since: number };

export const startDwell = (now: number): Dwell => ({ spent: {}, since: now });

/** Leaving a question: bank the time of this visit and start the clock for the next one. */
export function leave(d: Dwell, position: number, now: number): void {
  d.spent[position] = (d.spent[position] ?? 0) + Math.max(0, now - d.since);
  d.since = now;
}

/** Time on a question so far, this visit included. */
export function total(d: Dwell, position: number, now: number): number {
  return (d.spent[position] ?? 0) + Math.max(0, now - d.since);
}
