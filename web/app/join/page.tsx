"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ApiError, csrf, get, linkError, post, type Me } from "@/lib/api";
import { homeFor } from "@/lib/current-student";
import { Button, ErrorNote, PasswordField, Shell } from "@/components/ui";
import { GoogleButton } from "@/components/google-button";
import { useT } from "@/components/i18n-provider";
import { richT } from "@/components/rich-t";
import { SITE_NAME } from "@/lib/site";

// A child opens the invite their parent sent to their own email and chooses how to sign in:
// a password, or Continue with Google with that same email.

type Invite = { nickname: string; email: string; has_account: boolean };

function Inner() {
  const token = useSearchParams().get("token") ?? "";
  const t = useT();
  const [invite, setInvite] = useState<Invite | null>(null);
  const [bad, setBad] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [terms, setTerms] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token) {
      setBad(t("join.missing"));
      return;
    }
    post<Invite>("/invites/peek", { token })
      .then(setInvite)
      .catch((e) => setBad(linkError(e)));
  }, [token, t]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await post<{ csrf_token: string }>("/invites/accept", { token, password, accepted_terms: terms });
      csrf.set(r.csrf_token);
      window.location.href = homeFor(await get<Me>("/me").catch(() => null));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("join.failed"));
      setBusy(false);
    }
  }

  if (bad) {
    return (
      <Shell title={t("join.title", { site: SITE_NAME })}>
        <p role="alert">{bad}</p>
        <p className="text-sm text-muted-foreground">
          {t("join.once", { site: SITE_NAME })}
        </p>
        <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          {t("auth.signIn")}
        </a>
      </Shell>
    );
  }
  if (!invite) {
    return (
      <Shell title={t("join.title", { site: SITE_NAME })}>
        <p>{t("join.checking")}</p>
      </Shell>
    );
  }
  const existing = invite.has_account;
  return (
    <Shell title={t("join.hi", { name: invite.nickname })}>
      <p className="text-muted-foreground">
        {richT(t("join.intro", { site: SITE_NAME }), { email: <strong dir="ltr">{invite.email}</strong> })}
      </p>
      {!existing && (
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 size-5" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
          <span>
            {richT(t("signUp.acceptTerms"), {
              terms: <a href="/legal/terms" target="_blank" rel="noopener" className="font-semibold text-primary underline">{t("signUp.terms")}</a>,
              privacy: <a href="/legal/privacy" target="_blank" rel="noopener" className="font-semibold text-primary underline">{t("signUp.privacyPolicy")}</a>,
            })}
          </span>
        </label>
      )}
      <GoogleButton start={{ intent: "accept_invite", token, accepted_terms: terms }} disabled={!existing && !terms} />
      <form onSubmit={submit} className="flex flex-col gap-4">
        <PasswordField
          label={existing ? t("join.yourPassword", { site: SITE_NAME }) : t("join.choosePassword")}
          autoComplete={existing ? "current-password" : "new-password"}
          required
          minLength={existing ? undefined : 15}
          hint={existing ? t("join.haveAccount") : t("join.passwordHint")}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <ErrorNote message={error} />
        <Button disabled={busy || (!existing && !terms)}>{busy ? t("join.settingUp") : existing ? t("join.signInJoin") : t("join.create")}</Button>
        {existing && (
          <a href="/reset-password" className="inline-flex min-h-11 items-center text-sm font-semibold text-primary underline">
            {t("auth.forgotPassword")}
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
