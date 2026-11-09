"use client";

import { useEffect, useState } from "react";
import { ApiError, get, post } from "@/lib/api";
import { ErrorNote } from "@/components/ui";

// "Continue with Google" (docs/product/AGE_AND_FAMILY_ACCESS.md). Hidden unless the server has
// Google set up. `start` is what this round trip is for; the server remembers it and the
// /auth/google page finishes it when Google sends the person back.

export type GoogleStart =
  | { intent: "sign_in" }
  | { intent: "sign_up"; account_type: "parent" | "learner"; accepted_terms: boolean; is_adult: boolean; nickname?: string; exam?: string }
  | { intent: "accept_invite"; token: string; accepted_terms: boolean };

export function useGoogleEnabled(): boolean {
  const [on, setOn] = useState(false);
  useEffect(() => {
    get<{ enabled: boolean }>("/auth/google")
      .then((r) => setOn(r.enabled))
      .catch(() => setOn(false));
  }, []);
  return on;
}

export function GoogleButton({ start, disabled, label = "Continue with Google" }: { start: GoogleStart; disabled?: boolean; label?: string }) {
  const enabled = useGoogleEnabled();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (!enabled) return null;
  async function go() {
    setBusy(true);
    setError(null);
    try {
      const r = await post<{ url: string }>("/auth/google/start", start);
      window.location.href = r.url;
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not reach Google. Try again.");
      setBusy(false);
    }
  }
  return (
    <div className="flex flex-col gap-2">
      <button
        type="button"
        onClick={go}
        disabled={disabled || busy}
        className="inline-flex min-h-11 items-center justify-center gap-3 rounded-full border border-border bg-background px-5 font-semibold text-heading disabled:opacity-50"
      >
        <GoogleMark />
        {busy ? "Opening Google…" : label}
      </button>
      <ErrorNote message={error} />
    </div>
  );
}

function GoogleMark() {
  return (
    <svg aria-hidden viewBox="0 0 48 48" className="size-5">
      <path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.6 5.4 2.6 13.3l7.9 6.1C12.4 13.7 17.7 9.5 24 9.5z" />
      <path fill="#4285F4" d="M46.1 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.4c-.5 2.9-2.2 5.3-4.6 6.9l7.3 5.7c4.3-4 7-9.9 7-17.1z" />
      <path fill="#FBBC05" d="M10.5 28.6c-.5-1.4-.8-3-.8-4.6s.3-3.2.8-4.6l-7.9-6.1C.9 16.6 0 20.2 0 24s.9 7.4 2.6 10.7l7.9-6.1z" />
      <path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.3-5.7c-2 1.4-4.7 2.3-8.6 2.3-6.3 0-11.6-4.2-13.5-10l-7.9 6.1C6.6 42.6 14.6 48 24 48z" />
    </svg>
  );
}
