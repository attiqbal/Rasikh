// The Examutor blog: original study guides and explainers. Posts are typed data (lib/blog-posts/),
// so they are server-rendered, built into the sitemap and llms.txt, and checked by blog.test.ts.
//
// Rules (CLAUDE.md invariant 9; docs/product/SEO_BLOG.md): no score promises, no invented
// statistics, no ratings or reviews, no copied exam content, no rival named. Every exam fact must
// come from the exam owner's public page listed in `sources`, or from our own arithmetic on it.
// This file must not import site.ts (site.ts imports this one).

export type BlogExam = "sat" | "gre" | "gmat" | "cfa" | "general" | "parents";

/** Inline text may hold [link text](/path) and **bold**. */
export type BlogBlock =
  | { t: "p"; text: string }
  | { t: "h2"; text: string }
  | { t: "h3"; text: string }
  | { t: "ul"; items: string[] }
  | { t: "ol"; items: string[] }
  | { t: "note"; text: string }
  | { t: "table"; head: string[]; rows: string[][] };

export type BlogPost = {
  slug: string;
  /** The H1. */
  title: string;
  /** Short title tag; the layout adds " | Examutor". Keep it under about 52 characters. */
  metaTitle: string;
  /** Meta description, 70 to 160 characters. */
  description: string;
  exam: BlogExam;
  /** Who it is for, shown above the post. */
  audience: string;
  /** ISO dates. `updated` changes only when the content does. */
  published: string;
  updated: string;
  /** Three or four lines that answer the post up front (also what AI assistants quote). */
  keyPoints: string[];
  blocks: BlogBlock[];
  /** Official pages the exam facts come from. */
  sources: { label: string; url: string }[];
  related: string[];
  /** Where the closing call to action points. */
  cta: { label: string; href: string };
};

export const EXAM_LABEL: Record<BlogExam, string> = {
  sat: "Digital SAT",
  gre: "GRE",
  gmat: "GMAT",
  cfa: "CFA",
  general: "Study skills",
  parents: "For parents",
};

export const wordCount = (p: BlogPost): number => {
  const text = [
    ...p.keyPoints,
    ...p.blocks.flatMap((b) =>
      b.t === "ul" || b.t === "ol" ? b.items : b.t === "table" ? [...b.head, ...b.rows.flat()] : [b.text],
    ),
  ].join(" ");
  return text.split(/\s+/).filter(Boolean).length;
};

/** Reading time, rounded up, at 200 words a minute. */
export const readMinutes = (p: BlogPost): number => Math.max(1, Math.ceil(wordCount(p) / 200));

/** Plain text of inline markup, for descriptions, llms.txt and tests. */
export const plain = (s: string): string => s.replace(/\[([^\]]+)\]\([^)]+\)/g, "$1").replace(/\*\*([^*]+)\*\*/g, "$1");

/** Internal and external targets of every [text](url) in a string. */
export const linksIn = (s: string): string[] => [...s.matchAll(/\[[^\]]+\]\(([^)]+)\)/g)].map((m) => m[1]);

export type Span = { text: string; href?: string; b?: boolean };
export function spans(s: string): Span[] {
  const out: Span[] = [];
  const re = /\[([^\]]+)\]\(([^)]+)\)|\*\*([^*]+)\*\*/g;
  let at = 0;
  for (const m of s.matchAll(re)) {
    if (m.index > at) out.push({ text: s.slice(at, m.index) });
    if (m[1]) out.push({ text: m[1], href: m[2] });
    else out.push({ text: m[3], b: true });
    at = m.index + m[0].length;
  }
  if (at < s.length) out.push({ text: s.slice(at) });
  return out;
}
