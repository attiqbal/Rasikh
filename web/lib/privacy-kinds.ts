// Pure helpers for the privacy view (B0); no imports so `node --test` can load them.

// Group the stored tables into the few kinds of record a parent recognises.
const KINDS: [string, string][] = [
  ["schools_", "school"], ["learning_loop_", "learning"], ["learner_intelligence_", "learning"],
  ["reports_", "reports"], ["readiness_", "reports"], ["reading_fluency_", "reading"],
  ["thinking_skills_", "learning"], ["feedback_", "writing"], ["files_", "files"],
];

export function heldByKind(held: Record<string, number>): Record<string, number> {
  const out: Record<string, number> = {};
  for (const [table, n] of Object.entries(held)) {
    const kind = KINDS.find(([p]) => table.startsWith(p))?.[1] ?? "other";
    out[kind] = (out[kind] ?? 0) + n;
  }
  return out;
}

// API values are snake_case; catalogue keys are camelCase.
export function camelKey(s: string): string {
  return s.replace(/_([a-z0-9])/g, (_, c: string) => c.toUpperCase());
}
