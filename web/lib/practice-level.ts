// The set builder's levels. The server decides which difficulty bands each one means
// (backend practice.LEVELS, `practice-level-v1`); this file only words them. Bands are estimates
// until real answers calibrate them, so the words are "easier" and "harder", never a score.
export type Level = "easy" | "medium" | "hard";

export const LEVEL_OPTIONS: { value: Level | ""; label: string }[] = [
  { value: "", label: "Any level" },
  { value: "easy", label: "Easier" },
  { value: "medium", label: "Medium" },
  { value: "hard", label: "Harder" },
];

const WORD: Record<Level, string> = { easy: "easier", medium: "medium", hard: "harder" };

export const isLevel = (v: unknown): v is Level => v === "easy" || v === "medium" || v === "hard";

/** "Harder", for the title of a set made at one level; empty when no level was asked for. */
export function levelTag(selection: Record<string, unknown> | undefined): string {
  const level = selection?.level;
  return isLevel(level) ? WORD[level][0].toUpperCase() + WORD[level].slice(1) : "";
}

/**
 * Shown on a set when the level asked for ran short and the server topped the set up from the
 * other levels. Null when every question is at the level, or no level was asked for.
 */
export function levelNote(selection: Record<string, unknown> | undefined, total: number): string | null {
  const level = selection?.level;
  const inLevel = selection?.in_level;
  if (!isLevel(level) || typeof inLevel !== "number" || inLevel >= total) return null;
  const word = WORD[level];
  if (inLevel <= 0) return `There are no ${word} questions left for this choice, so this set uses the other levels.`;
  return `Only ${inLevel} ${word} ${inLevel === 1 ? "question was" : "questions were"} left for this choice. The rest of this set comes from the other levels.`;
}

/** levelNote as a message (practice.levelNote.*): which case, the level and how many were left. */
export function levelNoteKey(selection: Record<string, unknown> | undefined, total: number): { key: "none" | "one" | "some"; level: Level; n: number } | null {
  const level = selection?.level;
  const inLevel = selection?.in_level;
  if (!isLevel(level) || typeof inLevel !== "number" || inLevel >= total) return null;
  return { key: inLevel <= 0 ? "none" : inLevel === 1 ? "one" : "some", level, n: inLevel };
}
