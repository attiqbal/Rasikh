// Translation scaffolding (Rasikh WS0). A small in-house helper, no library: messages live in
// web/messages/<locale>.json as nested objects, and keys are dotted paths ("common.skipToContent").
// The locale comes from the rasikh_locale cookie (see i18n-server.ts), never from the URL.
// Missing keys fall back to English, then to the key itself, so a gap is visible but never fatal.
import ar from "../messages/ar.json" with { type: "json" };
import en from "../messages/en.json" with { type: "json" };

export const LOCALES = ["ar", "en"] as const;
export type Locale = (typeof LOCALES)[number];
// Pages are still English, so the default stays "en" until WS1 has moved their strings.
export const DEFAULT_LOCALE: Locale = "en";
export const LOCALE_COOKIE = "rasikh_locale";

export type Messages = { [key: string]: string | Messages };
export type Vars = Record<string, string | number>;

const CATALOGUES: Record<Locale, Messages> = { ar, en };

export function isLocale(value: unknown): value is Locale {
  return typeof value === "string" && (LOCALES as readonly string[]).includes(value);
}

export function dirFor(locale: Locale): "rtl" | "ltr" {
  return locale === "ar" ? "rtl" : "ltr";
}

export function getMessages(locale: Locale): Messages {
  return CATALOGUES[locale];
}

function lookup(messages: Messages, key: string): string | undefined {
  let node: string | Messages | undefined = messages;
  for (const part of key.split(".")) {
    if (node === undefined || typeof node === "string") return undefined;
    node = node[part];
  }
  return typeof node === "string" ? node : undefined;
}

const ARABIC = /[\u0590-\u08FF]/;
const LATIN = /[A-Za-z]/;
/** A name in one script inside a sentence in the other: isolated, so its full stop and the words
 * around it stay where they belong (Unicode first-strong isolate). */
function isolated(template: string, value: string | number): string {
  const v = String(value);
  const mixed = ARABIC.test(template) ? LATIN.test(v) && !ARABIC.test(v.match(/\p{L}/u)?.[0] ?? "") : ARABIC.test(v);
  return mixed ? `\u2068${v}\u2069` : v;
}

function fill(template: string, vars?: Vars): string {
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (whole, name: string) => (name in vars ? isolated(template, vars[name]!) : whole));
}

export function translate(messages: Messages, key: string, vars?: Vars): string {
  const found = lookup(messages, key) ?? lookup(CATALOGUES.en, key);
  return found === undefined ? key : fill(found, vars);
}

export type T = (key: string, vars?: Vars) => string;

export function makeT(locale: Locale): T {
  const messages = getMessages(locale);
  return (key, vars) => translate(messages, key, vars);
}

/** Every leaf key in a catalogue, as dotted paths. Used by the parity test. */
export function flatKeys(messages: Messages, prefix = ""): string[] {
  return Object.entries(messages).flatMap(([k, v]) =>
    typeof v === "string" ? [`${prefix}${k}`] : flatKeys(v, `${prefix}${k}.`),
  );
}
