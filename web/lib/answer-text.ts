// Turns the stored right answer into words a student can read. The server keeps a code ("A|C|B" for
// a three-blank sentence, "B,C" for sentence equivalence, "Y|N|Y" for yes/no statements); showing the
// code on screen told students nothing. Pure functions, tested in answer-text.test.ts.
import type { Question } from "./api.ts";

const LETTERS = "ABCDEF";
const strip = (s: string) => s.replace(/^[A-F]\)\s*/, "").trim();

/** Which choice letters (or Y/N codes) are right, one entry per part; one entry for a single choice. */
export function correctParts(q: Pick<Question, "answer_type">, code: string): string[] {
  if (code.includes("|")) return code.split("|");
  if (q.answer_type === "multi_select" || code.includes(",")) return code.split(",").map((s) => s.trim());
  return [code];
}

/** The right answer in words. Plain single choices keep their letter. */
export function correctAnswerText(q: Question, code: string | undefined): string {
  if (!code) return "";
  const parts = correctParts(q, code);
  const opts = q.options ?? [];
  const pick = (list: string[], c: string) => {
    const i = LETTERS.indexOf(c);
    return i >= 0 && list[i] !== undefined ? strip(list[i]) : c;
  };
  if (q.answer_type === "table_analysis") {
    const yn = q.statement_options ?? ["Yes", "No"];
    return parts.map((c) => (c === "Y" ? yn[0] : c === "N" ? yn[1] : c)).join(", ");
  }
  if (q.blanks && parts.length === q.blanks.length && (parts.length > 1 || code.includes("|"))) {
    return parts.map((c, i) => pick(q.blanks![i].options, c)).join(", ");
  }
  if (q.columns && parts.length === q.columns.length) {
    return parts.map((c) => pick(opts, c)).join(", ");
  }
  if (q.answer_type === "multi_select" || parts.length > 1) {
    return parts.map((c) => pick(opts, c)).join(", ");
  }
  return code;
}
