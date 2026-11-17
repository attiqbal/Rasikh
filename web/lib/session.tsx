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
  const [failed, setFailed] = useState(false);
  const reload = useCallback(async () => {
    try {
      setMe(await get<Me>("/me"));
      setFailed(false);
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        csrf.clear();
        const here = window.location.pathname + window.location.search;
        window.location.href = `/sign-in?next=${encodeURIComponent(here)}`;
        return;
      }
      // Offline or a server fault: say so and offer a retry, instead of "Loading…" forever.
      setFailed(true);
    }
  }, []);
  useEffect(() => {
    void reload();
  }, [reload]);
  if (!me && failed) {
    return (
      <div role="alert" className="mx-auto flex max-w-md flex-col gap-4 p-6 pt-16 text-center">
        <h1 className="font-display text-4xl uppercase leading-[0.9] text-heading">We can&apos;t reach Examutor</h1>
        <p className="text-muted-foreground">
          Check your connection and try again. Your progress is saved on our side, so nothing is lost.
        </p>
        <button
          type="button"
          onClick={() => { setFailed(false); void reload(); }}
          className="inline-flex min-h-12 items-center justify-center rounded-full bg-primary px-6 font-semibold text-primary-foreground"
        >
          Try again
        </button>
      </div>
    );
  }
  if (!me) return <p className="p-6" role="status">Loading…</p>;
  return <MeContext.Provider value={{ me, reload }}>{children}</MeContext.Provider>;
}
