"use client";

import { useState } from "react";
import { ApiError, post } from "@/lib/api";
import { Button, ErrorNote, Field } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { SITE_NAME } from "@/lib/site";

/** "Send it again" for a sign-up confirmation; the answer is the same for any address. */
export function ResendConfirmation({ initialEmail = "" }: { initialEmail?: string }) {
  const [email, setEmail] = useState(initialEmail);
  const t = useT();
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function send(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await post("/auth/verify-email/resend", { email });
      setSent(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("resend.unreachable", { name: SITE_NAME }));
    }
  }
  if (sent) {
    return <p role="status" className="text-sm text-success">{t("resend.sent")}</p>;
  }
  return (
    <form onSubmit={send} className="flex flex-col gap-3">
      <Field label={t("resend.email")} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      <ErrorNote message={error} />
      <Button variant="ghost">{t("resend.again")}</Button>
    </form>
  );
}
