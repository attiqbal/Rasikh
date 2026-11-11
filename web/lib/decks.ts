// Study decks (content/<exam>/flashcards): types and small pure helpers shared by the deck pages.

export type Stage = "new" | "learning" | "mastered";
export type Rating = "again" | "hard" | "good" | "easy";
export type Counts = { new: number; learning: number; mastered: number; due: number };

export type DeckSummary = Counts & {
  id: string;
  exam: string;
  kind: "vocab" | "formula" | "rule" | "trap" | "strategy";
  kind_label: string;
  title: string;
  blurb: string;
  count: number;
  draft: boolean;
};

export type DeckList = {
  exam: string;
  exams: { id: string; short: string }[];
  decks: DeckSummary[];
  totals: Counts & { count: number };
};

export type StudyCard = {
  id: string;
  v: number;
  level: "easy" | "medium" | "hard";
  skill: string;
  front: string;
  back: string;
  example?: string;
  deck_id: string;
  deck_title: string;
  kind: DeckSummary["kind"];
  stage: Stage;
  changed: boolean;
  lesson_id: string | null;
  next: Record<Rating, string>;
};

export type DeckDetail = DeckSummary & { cards: StudyCard[] };
export type StudySession = { exam: string; deck_id: string | null; due: number; new_available: number; cards: StudyCard[] };

export type QuizQuestion = { position: number; direction: "forward" | "reverse"; prompt: string; options: { key: string; text: string }[] };
export type QuizAnswer = {
  position: number;
  choice: string;
  answer: string;
  correct: boolean;
  explanations: { key: string; why: string }[];
  card: { id: string; front: string; back: string; example?: string } | null;
  score: { correct: number; answered: number; total: number };
  finished: boolean;
};
export type Quiz = {
  id: string;
  exam: string;
  deck_id: string;
  deck_title: string;
  questions: QuizQuestion[];
  answered: QuizAnswer[];
  score: { correct: number; answered: number; total: number };
  finished: boolean;
};

export const RATINGS: { id: Rating; label: string; key: string }[] = [
  { id: "again", label: "Again", key: "1" },
  { id: "hard", label: "Hard", key: "2" },
  { id: "good", label: "Good", key: "3" },
  { id: "easy", label: "Easy", key: "4" },
];

/** Decks grouped by kind, in a fixed order, so every exam's hub reads the same way. */
const KIND_ORDER: DeckSummary["kind"][] = ["vocab", "formula", "rule", "strategy", "trap"];
export function byKind(decks: DeckSummary[]): { kind: string; label: string; decks: DeckSummary[] }[] {
  return KIND_ORDER.map((k) => ({ kind: k, label: decks.find((d) => d.kind === k)?.kind_label ?? k, decks: decks.filter((d) => d.kind === k) }))
    .filter((g) => g.decks.length > 0);
}

/** Share of a deck in each stage, as whole percentages that add up to 100. */
export function stageShares(c: Counts & { count: number }): { mastered: number; learning: number; new: number } {
  if (!c.count) return { mastered: 0, learning: 0, new: 100 };
  const mastered = Math.round((c.mastered / c.count) * 100);
  const learning = Math.round((c.learning / c.count) * 100);
  return { mastered, learning, new: Math.max(0, 100 - mastered - learning) };
}

/** Query string that carries the exam (and anything else) between deck pages. */
export function qs(params: Record<string, string | number | null | undefined>): string {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== null && v !== undefined && v !== "") p.set(k, String(v));
  const s = p.toString();
  return s ? `?${s}` : "";
}
