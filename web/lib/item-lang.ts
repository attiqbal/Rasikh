// The language and direction of one question (WS1). The server sends `lang` with each item: "ar"
// for an item written in Arabic, absent or "en" for English. The item keeps its own language
// whatever the interface language is, so an Arabic item reads right to left on an English page
// and an English item reads left to right on an Arabic page.

export type ItemLang = "en" | "ar";

export function itemLang(q: { lang?: string | null }): { lang: ItemLang; dir: "ltr" | "rtl" } {
  return q.lang === "ar" ? { lang: "ar", dir: "rtl" } : { lang: "en", dir: "ltr" };
}
