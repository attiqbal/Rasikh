"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, linkError, post } from "@/lib/api";
import { Button, ErrorNote, Field, PasswordField, Shell } from "@/components/ui";
import { useT } from "@/components/i18n-provider";
import { SITE_NAME } from "@/lib/site";

function Inner() {
  const token = useSearchParams().get("token");
  const t = useT();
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
      setError(token ? linkError(err) : err instanceof ApiError ? err.message : t("reset.unreachable", { name: SITE_NAME }));
    }
  }

  if (done) {
    return (
      <Shell title={token ? t("reset.changed") : t("reset.checkEmail")}>
        <p>{token ? t("reset.changedBody") : t("reset.sentBody")}</p>
        <a href="/sign-in" className="font-semibold text-primary underline">
          {t("auth.signIn")}
        </a>
      </Shell>
    );
  }
  return (
    <Shell title={token ? t("reset.choose") : t("auth.resetYourPassword")}>
      <form onSubmit={submit} className="flex flex-col gap-4">
        {token ? (
          <PasswordField label={t("account.newPassword")} autoComplete="new-password" required minLength={15} hint={t("reset.hint")} value={password} onChange={(e) => setPassword(e.target.value)} />
        ) : (
          <Field label={t("auth.email")} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        )}
        <ErrorNote message={error} />
        {token && error && (
          <p className="text-sm">
            <a href="/reset-password" className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("reset.askNew")}</a>
          </p>
        )}
        <Button>{token ? t("account.changePasswordButton") : t("reset.send")}</Button>
      </form>
      <a href="/sign-in" className="inline-flex min-h-11 w-fit items-center text-sm font-semibold text-primary underline">
        {t("reset.back")}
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
