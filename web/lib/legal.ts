// The public legal documents, generated from docs/legal by scripts/build-legal.mjs.
import data from "./legal.json" with { type: "json" };

export type Span = { text: string; b?: boolean; href?: string };
export type Block =
  | { t: "h2"; text: string }
  | { t: "p"; inl: Span[] }
  | { t: "ul" | "ol"; items: Span[][] }
  | { t: "table"; head: Span[][]; rows: Span[][][] };
export type LegalDoc = { slug: string; title: string; summary: string; blocks: Block[] };

export const legalDocs = (data as { docs: LegalDoc[] }).docs;
export const legalDoc = (slug: string) => legalDocs.find((d) => d.slug === slug);
export const legalHref = (slug: string) => `/legal/${slug}`;
