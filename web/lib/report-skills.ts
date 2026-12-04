/** A skill is ranked in a mock report once the mock asked at least this many questions on it. */
export const MIN_SKILL_QUESTIONS = 3;

type Row = { correct: number; scored: number };

/**
 * Splits a mock's skills into those with enough questions to rank and those with too few to tell.
 * Ranked skills are ordered by marks lost (most first), then by accuracy, so a skill missed once
 * in one question never outranks one missed four times in eight. `toWork` is the top three that
 * lost any marks.
 */
export function rankSkills(skills: Record<string, Row>) {
  const rows = Object.entries(skills);
  const lost = (v: Row) => v.scored - v.correct;
  const ranked = rows
    .filter(([, v]) => v.scored >= MIN_SKILL_QUESTIONS)
    .sort(([, a], [, b]) => lost(b) - lost(a) || a.correct / a.scored - b.correct / b.scored);
  const tooFew = rows.filter(([, v]) => v.scored < MIN_SKILL_QUESTIONS);
  return { ranked, tooFew, toWork: ranked.filter(([, v]) => lost(v) > 0).slice(0, 3) };
}
