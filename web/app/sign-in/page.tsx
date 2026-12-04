"use client";

import { useEffect, useState } from "react";
import { ApiError, csrf, get, post, type Me } from "@/lib/api";
import { afterFreshSignIn, afterSignIn } from "@/lib/landing";
import { Button, ErrorNote, Field, PasswordField, Shell } from "@/components/ui";
import { GoogleButton } from "@/components/google-button";
import { ResendConfirmation } from "@/components/resend-confirmation";

export default function SignIn() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [unconfirmed, setUnconfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [fails, setFails] = useState(0);

  // Already signed in (the sign-in lasts 30 days): skip the form and carry on. Only when this
  // browser still has its CSRF token, since without it the app could read but not save.
  useEffect(() => {
    if (!csrf.get()) return;
    get<Me>("/me")
      .then((me) => window.location.replace(afterSignIn(new URLSearchParams(window.location.search).get("next"), me)))
      .catch(() => undefined);
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await post<{ csrf_token: string }>("/auth/login", { email, password });
      csrf.set(r.csrf_token);
      // Back to the page that sent you here (only pages inside the app), else your home.
      const next = new URLSearchParams(window.location.search).get("next");
      window.location.href = afterFreshSignIn(next, await get<Me>("/me").catch(() => null));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not sign in. Check your connection and try again.");
      setUnconfirmed(err instanceof ApiError && err.status === 403);
      setFails((n) => n + 1);
      setBusy(false);
      // The button was disabled while busy, so focus fell to the page: bring it back.
      requestAnimationFrame(() => document.querySelector<HTMLInputElement>("input[autocomplete=current-password]")?.focus());
    }
  }

  return (
    <Shell title="Sign in">
      <GoogleButton start={{ intent: "sign_in" }} />
      <form onSubmit={submit} className="flex flex-col gap-4">
        <Field label="Email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <PasswordField label="Password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        <ErrorNote message={error} />
        {unconfirmed && (
          <div className="flex flex-col gap-3">
            <p className="text-sm text-muted-foreground">
              The confirmation email can take a minute and may be in your spam folder. If it never came or the link has expired,
              we can send a new one.
            </p>
            <ResendConfirmation initialEmail={email} />
          </div>
        )}
        {!unconfirmed && fails >= 2 && (
          <p className="text-sm text-muted-foreground">
            Still stuck? <a href="/reset-password" className="font-semibold text-primary underline">Reset your password</a>. If you closed your
            account in the last 14 days, write to support@examutor.com from that email and we can reopen it.
          </p>
        )}
        <Button disabled={busy}>{busy ? "Signing in…" : "Sign in"}</Button>
      </form>
      <p className="flex flex-col text-sm">
        <a href="/reset-password" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          Forgot your password?
        </a>
        <a href="/sign-up" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          Create an account
        </a>
      </p>
    </Shell>
  );
}
