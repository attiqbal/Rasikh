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
export const sectionName = (s: string) => SECTION_NAMES[s] ?? s;

/** Sections where the exam gives an on-screen calculator (SAT Math; GMAT Data Insights). */
export const CALCULATOR_SECTIONS = ["math", "data_insights"];
