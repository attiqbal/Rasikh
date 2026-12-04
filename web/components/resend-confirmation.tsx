"use client";

import { useState } from "react";
import { ApiError, post } from "@/lib/api";
import { Button, ErrorNote, Field } from "@/components/ui";

/** "Send it again" for a sign-up confirmation; the answer is the same for any address. */
export function ResendConfirmation({ initialEmail = "" }: { initialEmail?: string }) {
  const [email, setEmail] = useState(initialEmail);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function send(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await post("/auth/verify-email/resend", { email });
      setSent(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "We could not reach Examutor. Try again.");
    }
  }
  if (sent) {
    return <p role="status" className="text-sm text-success">If that address has an account waiting to be confirmed, a new link is on its way. Check your spam folder too.</p>;
  }
  return (
    <form onSubmit={send} className="flex flex-col gap-3">
      <Field label="Your email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      <ErrorNote message={error} />
      <Button variant="ghost">Send the email again</Button>
    </form>
  );
}
