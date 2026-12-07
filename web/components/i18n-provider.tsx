"use client";
// Client-component side of the translation scaffolding. The root layout passes the locale in;
// client components call useT() and useLocale().
import { type ReactNode, createContext, useContext, useMemo } from "react";
import { DEFAULT_LOCALE, type Locale, type T, makeT } from "@/lib/i18n";

const LocaleContext = createContext<Locale>(DEFAULT_LOCALE);

export function I18nProvider({ locale, children }: { locale: Locale; children: ReactNode }) {
  return <LocaleContext.Provider value={locale}>{children}</LocaleContext.Provider>;
}

export function useLocale(): Locale {
  return useContext(LocaleContext);
}

export function useT(): T {
  const locale = useLocale();
  return useMemo(() => makeT(locale), [locale]);
}
