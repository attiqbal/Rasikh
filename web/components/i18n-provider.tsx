"use client";
// LOCAL STUB of WS0's file. Replaced on rebase.
import { createContext, useContext, useMemo, type ReactNode } from "react";
import { makeT, type Locale, type T } from "@/lib/i18n";
const Ctx = createContext<Locale>("en");
export function I18nProvider({ locale, children }: { locale: Locale; children: ReactNode }) {
  return <Ctx.Provider value={locale}>{children}</Ctx.Provider>;
}
export const useLocale = () => useContext(Ctx);
export function useT(): T { const l = useLocale(); return useMemo(() => makeT(l), [l]); }
