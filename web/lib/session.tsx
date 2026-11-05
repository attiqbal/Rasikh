"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { ApiError, csrf, get, type Me } from "./api";

type Ctx = { me: Me; reload: () => Promise<void> };
const MeContext = createContext<Ctx | null>(null);

export function useMe(): Ctx {
  const c = useContext(MeContext);
  if (!c) throw new Error("useMe outside the signed-in area");
  return c;
}

/** Loads the signed-in guardian, or sends the visitor to sign in. */
export function SessionProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const reload = useCallback(async () => {
    try {
      setMe(await get<Me>("/me"));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        csrf.clear();
        const here = window.location.pathname + window.location.search;
        window.location.href = `/sign-in?next=${encodeURIComponent(here)}`;
      }
    }
  }, []);
  useEffect(() => {
    void reload();
  }, [reload]);
  if (!me) return <p className="p-6">Loading…</p>;
  return <MeContext.Provider value={{ me, reload }}>{children}</MeContext.Provider>;
}
