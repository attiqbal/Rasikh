"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, csrf, get, linkError, post, type Me } from "@/lib/api";
import { homeFor } from "@/lib/current-student";
import { Button, ErrorNote, PasswordField, Shell } from "@/components/ui";
import { GoogleButton } from "@/components/google-button";

// A child opens the invite their parent sent to their own email and chooses how to sign in:
// a password, or Continue with Google with that same email.

type Invite = { nickname: string; email: string; has_account: boolean };

function Inner() {
  const token = useSearchParams().get("token") ?? "";
  const [invite, setInvite] = useState<Invite | null>(null);
  const [bad, setBad] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [terms, setTerms] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token) {
      setBad("This link is missing its code.");
      return;
    }
    post<Invite>("/invites/peek", { token })
      .then(setInvite)
      .catch((e) => setBad(linkError(e)));
  }, [token]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await post<{ csrf_token: string }>("/invites/accept", { token, password, accepted_terms: terms });
      csrf.set(r.csrf_token);
      window.location.href = homeFor(await get<Me>("/me").catch(() => null));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not finish. Try again.");
      setBusy(false);
    }
  }

  if (bad) {
    return (
      <Shell title="Join Examutor">
        <p role="alert">{bad}</p>
        <p className="text-sm text-muted-foreground">
          Invites work once. Ask your parent or guardian to send a new one from their Examutor account, or sign in if you
          have already joined.
        </p>
        <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          Sign in
        </a>
      </Shell>
    );
  }
  if (!invite) {
    return (
      <Shell title="Join Examutor">
        <p>Checking your link…</p>
      </Shell>
    );
  }
  const existing = invite.has_account;
  return (
    <Shell title={`Hi ${invite.nickname}`}>
      <p className="text-muted-foreground">
        Your parent or guardian set up Examutor for you. Choose how you sign in with <strong>{invite.email}</strong>. They can
        still see your progress and settings.
      </p>
      {!existing && (
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 size-5" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
          <span>
            I accept the{" "}
            <a href="/legal/terms" target="_blank" rel="noopener" className="font-semibold text-primary underline">terms of service</a>{" "}
            and have read the{" "}
            <a href="/legal/privacy" target="_blank" rel="noopener" className="font-semibold text-primary underline">privacy policy</a>.
          </span>
        </label>
      )}
      <GoogleButton start={{ intent: "accept_invite", token, accepted_terms: terms }} disabled={!existing && !terms} />
      <form onSubmit={submit} className="flex flex-col gap-4">
        <PasswordField
          label={existing ? "Your Examutor password" : "Or choose a password"}
          autoComplete={existing ? "current-password" : "new-password"}
          required
          minLength={existing ? undefined : 15}
          hint={existing ? "You already have an account with this email." : "At least 15 characters. A few random words work well."}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <ErrorNote message={error} />
        <Button disabled={busy || (!existing && !terms)}>{busy ? "Setting up…" : existing ? "Sign in and join" : "Create my sign-in"}</Button>
        {existing && (
          <a href="/reset-password" className="inline-flex min-h-11 items-center text-sm font-semibold text-primary underline">
            Forgot your password?
          </a>
        )}
      </form>
    </Shell>
  );
}

export default function Join() {
  return (
    <Suspense>
      <Inner />
    </Suspense>
  );
}
