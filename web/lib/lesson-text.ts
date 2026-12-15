// Pure reading helpers for B2 lessons (no imports, so node --test runs them directly).

export type Bi = { ar?: string; en?: string };

/** The text in the reader's language, falling back to the other one. */
export function pick(text: Bi | null | undefined, locale: "ar" | "en"): { text: string; lang: "ar" | "en" } | null {
  if (!text) return null;
  const other = locale === "ar" ? "en" : "ar";
  if (text[locale]) return { text: text[locale] as string, lang: locale };
  if (text[other]) return { text: text[other] as string, lang: other };
  return null;
}

// Arabic short vowels and marks (tashkeel), the superscript alef and tatweel.
const TASHKEEL = /[ؐ-ًؚ-ٰٟۖ-ۭـ]/g;

/** Arabic text without diacritics, for the diacritics toggle. Letters are never changed. */
export function withoutDiacritics(text: string): string {
  return text.replace(TASHKEEL, "");
}

/** Only http(s) links open; anything else (javascript:, data:) is shown as plain text. */
export function safeHref(url: string): string | null {
  try {
    const u = new URL(url);
    return u.protocol === "https:" || u.protocol === "http:" ? u.toString() : null;
  } catch {
    return null;
  }
}
