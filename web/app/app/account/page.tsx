"use client";

import { useState } from "react";
import { ApiError, post } from "@/lib/api";
import { useMe } from "@/lib/session";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote, Field, PasswordField } from "@/components/ui";

// "Sign-in and security": change the password or the sign-in email. Both ask for the current
// password again, so a phone left unlocked cannot take the account over. A new email must be
// confirmed from that address before it replaces the old one.

export default function Account() {
  const { me } = useMe();
  const hasPassword = me.has_password ?? true;
  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow="Account" title="Sign-in and security">
        Change your password or the email you sign in with. Students and children are looked after from your family page.
      </PageTitle>
      {hasPassword ? (
        <>
          <ChangePassword />
          <ChangeEmail current={me.email} />
        </>
      ) : (
        <Card className="flex flex-col gap-2">
          <h2 className="text-xl font-semibold text-heading">You sign in with Google</h2>
          <p className="text-muted-foreground">
            There is no Examutor password to change, and your sign-in email is the one on your Google account. To set a
            password too, use <a href="/reset-password" className="font-semibold text-primary underline">Forgot your password</a> with {me.email}.
          </p>
        </Card>
      )}
    </div>
  );
}

function ChangePassword() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setDone(false);
    try {
      await post("/me/password", { current_password: current, new_password: next });
      setCurrent("");
      setNext("");
      setDone(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not change the password. Try again.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold text-heading">Change your password</h2>
        <PasswordField label="Current password" autoComplete="current-password" required value={current} onChange={(e) => setCurrent(e.target.value)} />
        <PasswordField label="New password" autoComplete="new-password" required minLength={15} hint="At least 15 characters. A few random words work well." value={next} onChange={(e) => setNext(e.target.value)} />
        <ErrorNote message={error} />
        {done && (
          <p role="status" className="text-sm text-success">
            Password changed. Your other devices are signed out and we sent you an email to confirm.
          </p>
        )}
        <Button disabled={busy} className="sm:w-fit">{busy ? "Saving…" : "Change password"}</Button>
      </form>
    </Card>
  );
}

function ChangeEmail({ current }: { current: string }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await post("/me/email", { new_email: email, password });
      setSent(email);
      setPassword("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not change the email. Try again.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold text-heading">Change your sign-in email</h2>
        <p className="break-all text-sm text-muted-foreground">Now: {current}</p>
        <Field label="New email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <PasswordField label="Your password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        <ErrorNote message={error} />
        {sent && (
          <p role="status" className="text-sm text-success">
            We sent a link to {sent}. Open it to confirm. Until you do, your old email keeps working. After you confirm you sign in again with the new one.
          </p>
        )}
        <Button disabled={busy} className="sm:w-fit">{busy ? "Sending…" : "Send confirmation link"}</Button>
      </form>
    </Card>
  );
}
