"use client";

// Pupil sign-in (Rasikh WS3): a school-issued username and secret, no email. The school gives
// these out; a pupil who has lost theirs asks their teacher for a new one.

import { useState, type FormEvent } from "react";
import { ApiError, csrf, post } from "@/lib/api";
import { Button, ErrorNote, Field, PasswordField, Shell } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

export default function PupilSignIn() {
  const t = useT();
  const [username, setUsername] = useState("");
  const [secret, setSecret] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await post<{ csrf_token: string }>("/schools/pupil-sign-in", { username: username.trim(), secret: secret.trim() });
      csrf.set(r.csrf_token);
      window.location.href = "/app/pupil";
    } catch (err) {
      // 403 carries the school's own words (for example, waiting for a parent's consent).
      setError(err instanceof ApiError && err.status === 429 ? t("rasikh.pupil.tooMany")
        : err instanceof ApiError && err.status === 403 ? err.message : t("rasikh.pupil.signInFailed"));
      setBusy(false);
    }
  }

  return (
    <Shell title={t("rasikh.pupil.signInTitle")}>
      <p className="text-muted-foreground">{t("rasikh.pupil.signInIntro")}</p>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <Field label={t("rasikh.pupil.username")} dir="ltr" autoComplete="username" autoCapitalize="none" required value={username} onChange={(e) => setUsername(e.target.value)} />
        <PasswordField label={t("rasikh.pupil.secret")} autoComplete="current-password" required value={secret} onChange={(e) => setSecret(e.target.value)} />
        <ErrorNote message={error} />
        <Button disabled={busy}>{busy ? t("auth.signingIn") : t("auth.signIn")}</Button>
      </form>
      <p className="text-sm text-muted-foreground">{t("rasikh.pupil.lostSecret")}</p>
      <a href="/class-code" className="inline-flex min-h-11 w-fit items-center text-sm font-semibold text-primary underline">{t("classCode.link")}</a>
    </Shell>
  );
}
