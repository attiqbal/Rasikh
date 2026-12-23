"use client";

import { useState } from "react";
import { ApiError, post } from "@/lib/api";
import { useMe } from "@/lib/session";
import { PageTitle } from "@/components/app-nav";
import { Button, Card, ErrorNote, Field, PasswordField } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";
import { StaffSecurity } from "@/components/b4/staff-security";

// "Sign-in and security": change the password or the sign-in email. Both ask for the current
// password again, so a phone left unlocked cannot take the account over. A new email must be
// confirmed from that address before it replaces the old one.

export default function Account() {
  const { me } = useMe();
  const t = useT();
  const hasPassword = me.has_password ?? true;
  if (me.school_pupil) {
    return (
      <div className="flex flex-col gap-5">
        <PageTitle eyebrow={t("nav.account")} title={t("nav.security")}>{t("account.schoolIntro")}</PageTitle>
        <Card>{t("account.schoolBody")}</Card>
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-5">
      <PageTitle eyebrow={t("nav.account")} title={t("nav.security")}>
        {t("account.intro")}
      </PageTitle>
      {hasPassword ? (
        <>
          <ChangePassword />
          <ChangeEmail current={me.email} />
        </>
      ) : (
        <Card className="flex flex-col gap-2">
          <h2 className="text-xl font-semibold text-heading">{t("account.google")}</h2>
          <p className="text-muted-foreground">
            {richT(t("account.googleBody", { name: t("common.brand") }), {
              forgot: <a href="/reset-password" className="font-semibold text-primary underline">{t("account.forgot")}</a>,
              email: <span dir="ltr">{me.email}</span>,
            })}
          </p>
        </Card>
      )}
      <StaffSecurity />
    </div>
  );
}

function ChangePassword() {
  const [current, setCurrent] = useState("");
  const t = useT();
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
      setError(err instanceof ApiError ? err.message : t("account.passwordFailed"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold text-heading">{t("account.changePassword")}</h2>
        <PasswordField label={t("account.currentPassword")} autoComplete="current-password" required value={current} onChange={(e) => setCurrent(e.target.value)} />
        <PasswordField label={t("account.newPassword")} autoComplete="new-password" required minLength={15} hint={t("account.passwordHint")} value={next} onChange={(e) => setNext(e.target.value)} />
        <ErrorNote message={error} />
        {done && (
          <p role="status" className="text-sm text-success">
            {t("account.passwordChanged")}
          </p>
        )}
        <Button disabled={busy} className="sm:w-fit">{busy ? t("account.saving") : t("account.changePasswordButton")}</Button>
      </form>
    </Card>
  );
}

function ChangeEmail({ current }: { current: string }) {
  const [email, setEmail] = useState("");
  const t = useT();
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
      setError(err instanceof ApiError ? err.message : t("account.emailFailed"));
    } finally {
      setBusy(false);
    }
  }
  return (
    <Card>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold text-heading">{t("account.changeEmail")}</h2>
        <p className="break-all text-sm text-muted-foreground">{t("account.now")} <span dir="ltr">{current}</span></p>
        <Field label={t("account.newEmail")} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <PasswordField label={t("account.yourPassword")} autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        <ErrorNote message={error} />
        {sent && (
          <p role="status" className="text-sm text-success">
            {richT(t("account.emailSent"), { email: <span dir="ltr">{sent}</span> })}
          </p>
        )}
        <Button disabled={busy} className="sm:w-fit">{busy ? t("examiner.sending") : t("account.sendLink")}</Button>
      </form>
    </Card>
  );
}
