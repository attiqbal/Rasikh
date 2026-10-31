"use client";

import { useState } from "react";
import { ApiError, csrf, post } from "@/lib/api";
import { Button, ErrorNote, Field, Shell } from "@/components/ui";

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
      window.location.href = "/app";
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not sign in. Try again.");
      setBusy(false);
    }
  }

  return (
    <Shell title="Sign in">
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
