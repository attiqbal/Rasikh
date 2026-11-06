"use client";

import { useState } from "react";
import { ApiError, csrf, get, post, type Me } from "@/lib/api";
import { homeFor } from "@/lib/current-student";
import { Button, ErrorNote, Field, Shell } from "@/components/ui";
import { GoogleButton } from "@/components/google-button";

export default function SignIn() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await post<{ csrf_token: string }>("/auth/login", { email, password });
      csrf.set(r.csrf_token);
      // Back to the page that sent you here (only pages inside the app), else your home.
      const next = new URLSearchParams(window.location.search).get("next");
      window.location.href = next && /^\/app(\/|\?|$)/.test(next) ? next : homeFor(await get<Me>("/me").catch(() => null));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not sign in. Try again.");
      setBusy(false);
    }
  }

  return (
    <Shell title="Sign in">
      <GoogleButton start={{ intent: "sign_in" }} />
      <form onSubmit={submit} className="flex flex-col gap-4">
        <Field label="Email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <Field label="Password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        <ErrorNote message={error} />
        <Button disabled={busy}>{busy ? "Signing in…" : "Sign in"}</Button>
      </form>
      <p className="flex flex-col gap-1 text-sm">
        <a href="/reset-password" className="font-semibold text-primary underline">
          Forgot your password?
        </a>
        <a href="/sign-up" className="font-semibold text-primary underline">
          Create an account
        </a>
      </p>
    </Shell>
  );
}
