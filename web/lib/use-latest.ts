import { useMemo } from "react";

/** Keeps only the newest answer: when a person changes subject while the last one is still loading,
 *  the older reply is dropped, so one subject's results never appear under another's name. */
export function latestOnly(): <T>(p: Promise<T>) => Promise<T> {
  let newest = 0;
  return (p) => {
    const mine = ++newest;
    return new Promise((resolve, reject) => {
      p.then((v) => { if (mine === newest) resolve(v); }, (e) => { if (mine === newest) reject(e); });
    });
  };
}

export const useLatest = () => useMemo(latestOnly, []);
