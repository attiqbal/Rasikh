"use client";

import { useEffect, useRef, useState } from "react";

// Desmos graphing calculator panel (Math only). The API key is a public config value
// (NEXT_PUBLIC_DESMOS_API_KEY). Without it the panel says so instead of failing silently.
const KEY = process.env.NEXT_PUBLIC_DESMOS_API_KEY;

type DesmosCalc = { destroy: () => void };
type DesmosApi = { GraphingCalculator: (el: HTMLElement, opts?: object) => DesmosCalc };

export function Calculator({ onClose }: { onClose: () => void }) {
  const host = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!KEY) return;
    let calc: DesmosCalc | undefined;
    const make = () => {
      const d = (window as unknown as { Desmos?: DesmosApi }).Desmos;
      if (d && host.current) calc = d.GraphingCalculator(host.current, { keypad: true });
    };
    if ((window as unknown as { Desmos?: unknown }).Desmos) make();
    else {
      const s = document.createElement("script");
      s.src = `https://www.desmos.com/api/v1.11/calculator.js?apiKey=${encodeURIComponent(KEY)}`;
      s.onload = make;
      s.onerror = () => setFailed(true);
      document.head.appendChild(s);
    }
    return () => calc?.destroy();
  }, []);

  return (
    <section
      aria-label="Calculator"
      className="fixed inset-x-2 bottom-20 top-24 z-30 flex flex-col rounded-lg border border-border bg-card shadow-xl sm:inset-x-auto sm:right-4 sm:w-[420px]"
    >
      <div className="flex items-center justify-between border-b border-border px-4 py-2">
        <h2 className="font-semibold">Calculator</h2>
        <button onClick={onClose} className="min-h-11 px-3 font-semibold">Close</button>
      </div>
      {!KEY || failed ? (
        <p className="p-4 text-sm text-muted-foreground">
          The calculator is not available right now. You can bring an approved handheld calculator
          on test day, and use scratch paper here.
        </p>
      ) : (
        <div ref={host} className="min-h-0 flex-1" />
      )}
    </section>
  );
}
