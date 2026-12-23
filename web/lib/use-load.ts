"use client";
// Load something for a page, with one plain message when it fails and a way to load it again.

import { useCallback, useEffect, useState } from "react";
import { useT } from "@/components/i18n-provider";
import { ApiError } from "@/lib/api";

export function useLoad<T>(load: () => Promise<T>, deps: unknown[]) {
  const t = useT();
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  // The caller lists what the loader depends on, as with useEffect.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const fn = useCallback(load, deps);
  const reload = useCallback(async () => {
    try { setData(await fn()); setError(null); }
    catch (e) { setError(e instanceof ApiError && e.status === 404 ? t("screens.notFound") : t("screens.loadFailed")); }
  }, [fn, t]);
  useEffect(() => { void reload(); }, [reload]);
  /** Run an action, then load again. The server's own words are shown when it refuses. */
  const act = useCallback(async (action: () => Promise<unknown>): Promise<boolean> => {
    setError(null);
    try { await action(); await reload(); return true; }
    catch (e) { setError(e instanceof ApiError ? e.message : t("screens.saveFailed")); return false; }
  }, [reload, t]);
  return { data, setData, error, setError, reload, act };
}
