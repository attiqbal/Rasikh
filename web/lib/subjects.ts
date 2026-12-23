// The subjects Rasikh runs checks, practice and reports in: the ones with official Qatar standards
// loaded (the API's LoopSubject). Names are in the messages under b7.subjects.
export const LOOP_SUBJECTS = ["arabic", "islamic", "english", "maths", "science", "computing"] as const;
export type LoopSubject = (typeof LOOP_SUBJECTS)[number];
export const isLoopSubject = (s: string | null): s is LoopSubject => (LOOP_SUBJECTS as readonly string[]).includes(s ?? "");

/** The subject with the most lessons in a week, among those Rasikh covers. */
export function mostTaught(codes: string[]): LoopSubject | null {
  const count = new Map<LoopSubject, number>();
  for (const c of codes) if (isLoopSubject(c)) count.set(c, (count.get(c) ?? 0) + 1);
  return [...count].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null;
}
