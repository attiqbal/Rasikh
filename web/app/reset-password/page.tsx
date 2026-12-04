"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, linkError, post } from "@/lib/api";
import { Button, ErrorNote, Field, PasswordField, Shell } from "@/components/ui";

function Inner() {
  const token = useSearchParams().get("token");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      if (token) await post("/auth/password-reset/confirm", { token, new_password: password });
      else await post("/auth/password-reset/request", { email });
      setDone(true);
    } catch (err) {
      setError(token ? linkError(err) : err instanceof ApiError ? err.message : "We could not reach Examutor. Check your connection and try again.");
    }
  }

  if (done) {
    return (
      <Shell title={token ? "Password changed" : "Check your email"}>
        <p>{token ? "You can sign in with your new password." : "If that address has an account, a reset link is on its way."}</p>
        <a href="/sign-in" className="font-semibold text-primary underline">
          Sign in
        </a>
      </Shell>
    );
  }
  return (
    <Shell title={token ? "Choose a new password" : "Reset your password"}>
      <form onSubmit={submit} className="flex flex-col gap-4">
        {token ? (
          <PasswordField label="New password" autoComplete="new-password" required minLength={15} hint="At least 15 characters." value={password} onChange={(e) => setPassword(e.target.value)} />
        ) : (
          <Field label="Email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        )}
        <ErrorNote message={error} />
        {token && error && (
          <p className="text-sm">
            <a href="/reset-password" className="inline-flex min-h-11 items-center font-semibold text-primary underline">Ask for a new reset link</a>
          </p>
        )}
        <Button>{token ? "Change password" : "Send reset link"}</Button>
      </form>
      <a href="/sign-in" className="inline-flex min-h-11 w-fit items-center text-sm font-semibold text-primary underline">
        Back to sign in
      </a>
    </Shell>
  );
}

export default function ResetPassword() {
  return (
    <Suspense>
      <Inner />
    </Suspense>
  );
}
