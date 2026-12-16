// Pure helpers for the study space (no imports, so node --test can load them).

/** Splits `text` so the quoted words can be highlighted (diacritics and case kept as written). */
export function highlight(text: string, quote: string): { text: string; hit: boolean }[] {
  const q = quote.trim();
  const i = q ? text.indexOf(q) : -1;
  if (i < 0) return [{ text, hit: false }];
  return [
    ...(i > 0 ? [{ text: text.slice(0, i), hit: false }] : []),
    { text: text.slice(i, i + q.length), hit: true },
    ...(i + q.length < text.length ? [{ text: text.slice(i + q.length), hit: false }] : []),
  ];
}

type VoiceLike = { name: string; lang: string; localService?: boolean };

/**
 * Two different on-device voices for the listen script, guide first. Prefers voices for the
 * script's language that run on the device (nothing leaves it); falls back to any voice of
 * that language, and uses the same voice twice if only one exists. Null when none fits.
 */
export function pickVoices<V extends VoiceLike>(voices: V[], lang: "ar" | "en"): { guide: V; learner: V } | null {
  const fits = voices.filter((v) => v.lang.toLowerCase().startsWith(lang));
  const local = fits.filter((v) => v.localService !== false);
  const pool = local.length ? local : fits;
  if (!pool.length) return null;
  // Qatar first, then other Gulf voices, then the rest (stable within each group).
  const rank = (v: V) => (/-qa$/i.test(v.lang) ? 0 : /-(sa|ae|kw|bh|om)$/i.test(v.lang) ? 1 : 2);
  const ordered = [...pool].sort((a, b) => rank(a) - rank(b));
  return { guide: ordered[0], learner: ordered.find((v) => v.name !== ordered[0].name) ?? ordered[0] };
}

/** Every editable piece of text in a study tool, by path (citations, ids and voices are not). */
export function textFields(content: unknown, path: (string | number)[] = []): { path: (string | number)[]; value: string }[] {
  if (typeof content === "string") return [{ path, value: content }];
  if (Array.isArray(content)) return content.flatMap((v, i) => textFields(v, [...path, i]));
  if (content && typeof content === "object") {
    return Object.entries(content as Record<string, unknown>)
      .filter(([k]) => !["cites", "card_id", "voice"].includes(k))
      .flatMap(([k, v]) => textFields(v, [...path, k]));
  }
  return [];
}

/** A copy of `content` with the string at `path` replaced. */
export function setAt<T>(content: T, path: (string | number)[], value: string): T {
  if (!path.length) return value as unknown as T;
  const [head, ...rest] = path;
  if (Array.isArray(content)) {
    const out = [...content];
    out[head as number] = setAt(out[head as number], rest, value);
    return out as unknown as T;
  }
  const obj = content as Record<string, unknown>;
  return { ...obj, [head]: setAt(obj[head as string], rest, value) } as T;
}

/** A copy of `content` without the list item at `path` (e.g. ["cards", 2]). */
export function removeAt<T>(content: T, path: (string | number)[]): T {
  if (path.length === 1 && Array.isArray(content)) {
    return content.filter((_, i) => i !== path[0]) as unknown as T;
  }
  const [head, ...rest] = path;
  if (Array.isArray(content)) {
    const out = [...content];
    out[head as number] = removeAt(out[head as number], rest);
    return out as unknown as T;
  }
  const obj = content as Record<string, unknown>;
  return { ...obj, [head]: removeAt(obj[head as string], rest) } as T;
}

/** "under_min_grade" -> "underMinGrade", for message keys. */
export const camelKey = (s: string) => s.replace(/_([a-z])/g, (_, c: string) => c.toUpperCase());
