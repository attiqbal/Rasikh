// LOCAL STUB of WS0's translation scaffolding (same exports). Replaced by WS0's file on rebase.
import en from "../messages/en.json";
import ar from "../messages/ar.json";

export type Locale = "ar" | "en";
export type T = (key: string, vars?: Record<string, string | number>) => string;
export const LOCALES: Locale[] = ["en", "ar"];
export const DEFAULT_LOCALE: Locale = "en";
export const LOCALE_COOKIE = "rasikh_locale";
export const isLocale = (x: unknown): x is Locale => x === "en" || x === "ar";
export const dirFor = (l: Locale) => (l === "ar" ? "rtl" : "ltr");
type Tree = { [k: string]: string | Tree };
const ALL: Record<Locale, Tree> = { en, ar };
export const getMessages = (l: Locale) => ALL[l];
function lookup(m: Tree, key: string): string | undefined {
  let cur: string | Tree | undefined = m;
  for (const p of key.split(".")) cur = typeof cur === "object" ? cur[p] : undefined;
  return typeof cur === "string" ? cur : undefined;
}
export function translate(m: Tree, key: string, vars?: Record<string, string | number>): string {
  const s = lookup(m, key) ?? lookup(en, key) ?? key;
  return vars ? s.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? `{${k}}`)) : s;
}
export const makeT = (l: Locale): T => (key, vars) => translate(ALL[l], key, vars);
