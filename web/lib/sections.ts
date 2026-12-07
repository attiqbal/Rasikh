/** Display names of exam sections, for every exam the engine runs. */
export const SECTION_NAMES: Record<string, string> = {
  reading_writing: "Reading and Writing",
  math: "Math",
  analytical_writing: "Analytical Writing",
  verbal_reasoning: "Verbal Reasoning",
  quantitative_reasoning: "Quantitative Reasoning",
  data_insights: "Data Insights",
  // CFA exams are timed sessions, not sections.
  session_1: "Session 1",
  session_2: "Session 2",
};
const camel = (s: string) => s.replace(/_(\w)/g, (_, c: string) => c.toUpperCase());

/** The section's name; pass the page's `t` to get it in the reader's language (messages: section.*). */
export const sectionName = (s: string, t?: (key: string) => string) =>
  s in SECTION_NAMES ? (t ? t(`section.${camel(s)}`) : SECTION_NAMES[s]) : s;

