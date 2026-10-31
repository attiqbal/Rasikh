"use client";

import { useState } from "react";
import { ApiError, post } from "@/lib/api";
import { Button, ErrorNote, Field, Shell } from "@/components/ui";

export default function SignUp() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [terms, setTerms] = useState(false);
  const [adult, setAdult] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await post("/auth/register", {
        email,
        password,
        accepted_terms: terms,
        is_adult: adult,
      });
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not sign up. Try again.");
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <Shell title="Check your email">
        <p>
          We sent a link to <strong>{email}</strong>. Open it to confirm your address, then sign in.
        </p>
        <a href="/sign-in" className="font-semibold text-primary underline">
          Go to sign in
        </a>
      </Shell>
    );
  }
  return (
    <Shell title="Create a parent or guardian account">
      <p className="text-muted-foreground">
        A parent or guardian creates the account and adds the student. Students are 13 or older.
      </p>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <Field label="Your email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <Field
          label="Password"
          type="password"
          autoComplete="new-password"
          required
          minLength={15}
          hint="At least 15 characters. A few random words work well."
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 size-5" checked={adult} onChange={(e) => setAdult(e.target.checked)} />
          <span>I am 18 or older.</span>
        </label>
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 size-5" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
          <span>I accept the terms of service and have read the privacy policy.</span>
        </label>
        <ErrorNote message={error} />
        <Button disabled={busy || !terms || !adult}>{busy ? "Creating…" : "Create account"}</Button>
      </form>
      <p className="text-sm">
        Already have an account?{" "}
        <a href="/sign-in" className="font-semibold text-primary underline">
          Sign in
        </a>
      </p>
    </Shell>
  );
}
