"use client";

import { useEffect, useRef, useState } from "react";
import { LocalCalculator } from "./local-calculator";
import { useT } from "@/components/i18n-provider";

// The calculator panel (Math only). Examutor's own calculator (local-calculator.tsx) is the default
// and always works. When a Desmos key is configured (NEXT_PUBLIC_DESMOS_API_KEY, a public config
// value) a "Try Desmos" button offers the Desmos graphing calculator as an extra. If Desmos cannot be
// used (script blocked or slow to load, no internet, or an error while starting) the panel goes
// straight back to the built-in calculator.
const KEY = process.env.NEXT_PUBLIC_DESMOS_API_KEY;
const LOAD_TIMEOUT_MS = 8000;

type DesmosCalc = { destroy: () => void; getState: () => unknown; setState: (s: unknown) => void };
type DesmosApi = { GraphingCalculator: (el: HTMLElement, opts?: object) => DesmosCalc };

// Kept between opening and closing the panel so a student does not lose their work.
let savedState: unknown = null;

export type Mode = "desmos" | "local";
export const desmosConfigured = Boolean(KEY);

export function Calculator({ onClose, desmosAllowed }: { onClose: () => void; desmosAllowed: boolean }) {
  const t = useT();
  const [mode, setMode] = useState<Mode>("local");
  const [why, setWhy] = useState<string | undefined>(undefined);
  const [upsell, setUpsell] = useState(false);

  const fallBack = (reason: string) => { setWhy(reason); setMode("local"); };

  return (
    <section
      aria-label={t("calc.title")}
      data-mode={mode}
      className="fixed inset-x-2 bottom-[calc(5rem+env(safe-area-inset-bottom))] top-24 z-30 flex flex-col rounded-lg border border-border bg-card sm:inset-x-auto sm:end-4 sm:w-[420px]"
    >
      <div className="flex items-center justify-between border-b border-border px-4 py-2">
        <h2 className="font-semibold">{t("calc.title")}</h2>
        <div className="flex items-center">
          {/* Desmos is a paid extra (the server decides, via desmosAllowed); the built-in one is free. */}
          {KEY && desmosAllowed && (
            <button
              onClick={() => { setWhy(undefined); setMode(mode === "desmos" ? "local" : "desmos"); }}
              className="min-h-11 px-3 text-sm font-semibold text-muted-foreground"
            >
              {mode === "desmos" ? t("calc.builtIn") : t("calc.tryDesmos")}
            </button>
          )}
          {KEY && !desmosAllowed && (
            <button
              onClick={() => setUpsell(!upsell)} aria-expanded={upsell}
              className="min-h-11 px-3 text-sm font-semibold text-muted-foreground"
            >
              {t("calc.desmosPaid")}
            </button>
          )}
          <button onClick={onClose} className="min-h-11 px-3 font-semibold">{t("calc.close")}</button>
        </div>
      </div>
      {upsell && !desmosAllowed && (
        <p role="status" className="border-b border-border bg-muted px-3 py-2 text-sm">
          {t("calc.upsell")}{" "}
          <a href="/packages" target="_blank" rel="noopener" className="font-semibold underline">{t("calc.packages")}</a>
        </p>
      )}
      {mode === "desmos" && desmosAllowed ? (
        <DesmosPanel onFail={fallBack} />
      ) : (
        <LocalCalculator note={why} />
      )}
    </section>
  );
}

function DesmosPanel({ onFail }: { onFail: (reason: string) => void }) {
  const t = useT();
  const host = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!KEY) { onFail(t("calc.why.default")); return; }
    if (typeof navigator !== "undefined" && navigator.onLine === false) {
      onFail(t("calc.why.offline"));
      return;
    }
    let calc: DesmosCalc | undefined;
    let done = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const fail = (why: string) => { if (!done) { done = true; onFail(why); } };
    const make = () => {
      if (done) return;
      const d = (window as unknown as { Desmos?: DesmosApi }).Desmos;
      if (!d || !host.current) return fail(t("calc.why.noLoad"));
      try {
        calc = d.GraphingCalculator(host.current, { keypad: true });
        if (savedState) calc.setState(savedState);
        done = true;
        clearTimeout(timer);
      } catch {
        fail(t("calc.why.noStart"));
      }
    };
    if ((window as unknown as { Desmos?: unknown }).Desmos) make();
    else {
      timer = setTimeout(() => fail(t("calc.why.slow")), LOAD_TIMEOUT_MS);
      const s = document.createElement("script");
      s.src = `https://www.desmos.com/api/v1.11/calculator.js?apiKey=${encodeURIComponent(KEY)}`;
      s.onload = make;
      s.onerror = () => { s.remove(); fail(t("calc.why.unreachable")); };
      document.head.appendChild(s);
    }
    return () => {
      clearTimeout(timer);
      done = true;
      if (calc) { try { savedState = calc.getState(); calc.destroy(); } catch { /* already gone */ } }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return <div ref={host} className="min-h-0 flex-1" data-testid="desmos-host" />;
}
