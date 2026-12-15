"use client";

import { useEffect, useState } from "react";
import { ApiError, csrf, get, post, type Me } from "@/lib/api";
import { afterFreshSignIn, afterSignIn } from "@/lib/landing";
import { Button, ErrorNote, Field, PasswordField, Shell } from "@/components/ui";
import { GoogleButton } from "@/components/google-button";
import { ResendConfirmation } from "@/components/resend-confirmation";
import { useT } from "@/components/i18n-provider";
import { type Challenge, isChallenge, SecondStep } from "@/components/b4/second-step";
import { SchoolSignIn } from "@/components/b4/school-sign-in";
import { PasskeySignIn } from "@/components/b4/passkeys";

function focusPassword() {
  (document.querySelector("input[autocomplete=current-password]") as HTMLInputElement | null)?.focus();
}

export default function SignIn() {
  const t = useT();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [unconfirmed, setUnconfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [fails, setFails] = useState(0);
  const [challenge, setChallenge] = useState<Challenge | null>(null);

  async function signedIn(token: string) {
    csrf.set(token);
    // Back to the page that sent you here (only pages inside the app), else your home.
    const next = new URLSearchParams(window.location.search).get("next");
    window.location.href = afterFreshSignIn(next, await get<Me>("/me").catch(() => null));
  }

  // Already signed in (the sign-in lasts 30 days): skip the form and carry on. Only when this
  // browser still has its CSRF token, since without it the app could read but not save.
  useEffect(() => {
    if (!csrf.get()) return;
    get<Me>("/me")
      .then((me) => window.location.replace(afterSignIn(new URLSearchParams(window.location.search).get("next"), me)))
      .catch(() => undefined);
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await post<{ csrf_token: string } | Challenge>("/auth/login", { email, password });
      // B4: staff may need a second step before they are signed in.
      if (isChallenge(r)) {
        setChallenge(r);
        setBusy(false);
        return;
      }
      await signedIn(r.csrf_token);
    } catch (err) {
      const schoolOnly = err instanceof ApiError && err.code === "use_school_account";
      setError(schoolOnly ? t("b4.useSchoolAccount") : err instanceof ApiError ? err.message : t("auth.signInFailed"));
      setUnconfirmed(err instanceof ApiError && err.status === 403 && !schoolOnly);
      setFails((n) => n + 1);
      setBusy(false);
      // The button was disabled while busy, so focus fell to the page: bring it back.
      requestAnimationFrame(focusPassword);
    }
  }

  if (challenge) {
    return (
      <Shell title={t("auth.signIn")}>
        <SecondStep challenge={challenge} onSignedIn={signedIn} />
      </Shell>
    );
  }

  return (
    <Shell title={t("auth.signIn")}>
      <SchoolSignIn />
      <GoogleButton start={{ intent: "sign_in" }} />
      <form onSubmit={submit} className="flex flex-col gap-4">
        <Field label={t("auth.email")} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <PasswordField label={t("auth.password")} autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        <ErrorNote message={error} />
        {unconfirmed && (
          <div className="flex flex-col gap-3">
            <p className="text-sm text-muted-foreground">
              {t("auth.confirmationSlow")}
            </p>
            <ResendConfirmation initialEmail={email} />
          </div>
        )}
        {!unconfirmed && fails >= 2 && (
          <p className="text-sm text-muted-foreground">
            {t("auth.stillStuck")} <a href="/reset-password" className="font-semibold text-primary underline">{t("auth.resetYourPassword")}</a>.{" "}
            {t("auth.reopenClosed", { email: "support@examutor.com" })}
          </p>
        )}
        <Button disabled={busy}>{busy ? t("auth.signingIn") : t("auth.signIn")}</Button>
      </form>
      {/* b2031/B4: after the form, so "Sign in" stays the first button */}
      <PasskeySignIn onSignedIn={signedIn} />
      <p className="flex flex-col text-sm">
        <a href="/reset-password" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          {t("auth.forgotPassword")}
        </a>
        <a href="/sign-up" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          {t("auth.createAccount")}
        </a>
      </p>
    </Shell>
  );
}
