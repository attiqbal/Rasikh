export const DOCS: { slug: string; file: string; summary: string }[];
export function parse(md: string, file?: string): { title: string; blocks: unknown[] };
export function buildLegal(): { docs: unknown[] };
