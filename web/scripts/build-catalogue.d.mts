// Types for the checked-in catalogue builder, so tests can import it.
export function buildExamOutline(examId: string): {
  exam: string;
  sections: Array<{ id: string; name: string; minutes: number | null; questions: number | null;
    weight?: string | null; pathway?: boolean; domains: Array<{ name: string; skills: Array<{ id: string }> }> }>;
  totals: { skills: number; lessons: number };
};
export function buildCatalogue(): unknown;
