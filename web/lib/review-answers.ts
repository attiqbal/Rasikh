import type { Question } from "./api";

const LETTERS = ["A", "B", "C", "D", "E", "F", "G", "H"];
const CHOICE_TYPES = ["multiple_choice", "quantitative_comparison", "data_sufficiency"];
const strip = (t: string) => t.replace(/^[A-F]\)\s*/, "");

export type ReviewOption = { code: string; text: string; yours: boolean; right: boolean };
export type ReviewPart = { label: string | null; options: ReviewOption[] };

/**
 * What to show under a reviewed question: one block per part, each option marked as the student's
 * pick and/or the right one. null when the question has no choices to show (typed answers).
 * Answer strings are the server's: "B", "A,D" (several), "B|A" (one per blank or column) and
 * "Y|N|N" (Yes or No per statement).
 */
export function reviewParts(q: Question, yours: string | null, correct: string): ReviewPart[] | null {
  const mine = (yours ?? "").split("|");
  const key = correct.split("|");
  if (CHOICE_TYPES.includes(q.answer_type) && q.options) {
    return [{
      label: null,
      options: q.options.map((t, i) => ({ code: LETTERS[i], text: strip(t), yours: yours === LETTERS[i], right: correct === LETTERS[i] })),
    }];
  }
  if (q.answer_type === "multi_select" && q.options) {
    const pickedSet = new Set((yours ?? "").split(",").filter(Boolean));
    const rightSet = new Set(correct.split(",").filter(Boolean));
    return [{
      label: q.select_count ? `Select ${q.select_count}` : "Select all that apply",
      options: q.options.map((t, i) => ({ code: LETTERS[i], text: strip(t), yours: pickedSet.has(LETTERS[i]), right: rightSet.has(LETTERS[i]) })),
    }];
  }
  if (q.answer_type === "table_analysis") {
    return (q.statements ?? []).map((st, pi) => ({
      label: st,
      options: (q.statement_options ?? ["Yes", "No"]).map((t, oi) => {
        const code = oi === 0 ? "Y" : "N";
        return { code, text: t, yours: mine[pi] === code, right: key[pi] === code };
      }),
    }));
  }
  const parts = q.blanks
    ? q.blanks.map((b, i) => ({ label: `Blank (${b.label ?? i + 1})`, options: b.options }))
    : q.columns
      ? q.columns.map((c) => ({ label: c, options: q.options ?? [] }))
      : null;
  if (parts === null) return null;
  return parts.map((p, pi) => ({
    label: p.label,
    options: p.options.map((t, oi) => ({ code: LETTERS[oi], text: strip(t), yours: mine[pi] === LETTERS[oi], right: key[pi] === LETTERS[oi] })),
  }));
}
