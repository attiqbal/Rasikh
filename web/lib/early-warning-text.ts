// Early-warning flags in plain words and in roster order (B9). Pure, so it is tested alone.

export type Reason =
  | { code: "missed_work"; missed: number; due: number; days: number }
  | { code: "falling_checkins"; bands: number[] }
  | { code: "no_practice"; days: number };

/** A reason in plain words: the message key and its values. */
export function reasonText(r: Reason): { key: string; values: Record<string, string | number> } {
  switch (r.code) {
    case "missed_work": return { key: "b9.ew.reason.missedWork", values: { missed: r.missed, due: r.due, days: r.days } };
    case "falling_checkins": return { key: "b9.ew.reason.fallingCheckins", values: { bands: r.bands.join(" → ") } };
    case "no_practice": return { key: "b9.ew.reason.noPractice", values: { days: r.days } };
  }
}

/** Flags in roster order (the order the class page lists pupils), so no list reads as a rank:
 * never by how many reasons a pupil has. Pupils not on the roster come last. */
export function inRosterOrder<F extends { pupil_id: string; week_start: string }>(flags: F[], roster: string[]): F[] {
  const pos = new Map(roster.map((id, i) => [id, i]));
  return [...flags].sort((a, b) => (pos.get(a.pupil_id) ?? 1e9) - (pos.get(b.pupil_id) ?? 1e9)
    || b.week_start.localeCompare(a.week_start));
}
