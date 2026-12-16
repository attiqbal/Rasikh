"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { csrf, linkError, post } from "@/lib/api";
import { ResendConfirmation } from "@/components/resend-confirmation";
import { Button, Shell } from "@/components/ui";
import { useT } from "@/components/i18n-provider";

// The link in the email opens this page; a button, not page load, uses it up, so a mail
// scanner that opens links cannot spend it. The same page confirms a changed sign-in email.

type Result = { status: "verified" | "email_changed" };

function Inner() {
  const token = useSearchParams().get("token");
  const t = useT();
  const [state, setState] = useState<"ready" | "working" | Result["status"] | { error: string }>("ready");

  async function confirm() {
    setState("working");
    try {
      const r = await post<Result>("/auth/verify-email", { token });
      if (r.status === "email_changed") csrf.clear();
      setState(r.status);
    } catch (e) {
      setState({ error: linkError(e) });
    }
  }

  if (state === "verified" || state === "email_changed") {
    return (
      <Shell title={state === "verified" ? t("verify.confirmed") : t("verify.newConfirmed")}>
        <p>
          {state === "verified" ? t("verify.confirmedBody") : t("verify.changedBody")}
        </p>
        <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          {t("auth.signIn")}
        </a>
      </Shell>
    );
  }
  if (typeof state === "object") {
    return (
      <Shell title={t("verify.title")}>
        <p role="alert">{state.error}</p>
        <p className="text-sm text-muted-foreground">
          {t("verify.once")}
        </p>
        <ResendConfirmation />
        <p className="flex flex-col text-sm">
          <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("auth.signIn")}</a>
          <a href="/reset-password" className="inline-flex min-h-11 items-center font-semibold text-primary underline">{t("verify.resetMine")}</a>
        </p>
      </Shell>
    );
  }
  return (
    <Shell title={t("verify.title")}>
      <p>{t("verify.press")}</p>
      <Button onClick={confirm} disabled={!token || state === "working"}>
        {state === "working" ? t("verify.confirming") : t("verify.confirmMine")}
      </Button>
      {!token && <p role="alert">{t("verify.missing")}</p>}
    </Shell>
  );
}

export default function VerifyEmail() {
  return (
    <Suspense>
      <Inner />
    </Suspense>
  );
}
