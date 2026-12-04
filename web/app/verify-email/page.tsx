"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { csrf, linkError, post } from "@/lib/api";
import { ResendConfirmation } from "@/components/resend-confirmation";
import { Button, Shell } from "@/components/ui";

// The link in the email opens this page; a button, not page load, uses it up, so a mail
// scanner that opens links cannot spend it. The same page confirms a changed sign-in email.

type Result = { status: "verified" | "email_changed" };

function Inner() {
  const token = useSearchParams().get("token");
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
      <Shell title={state === "verified" ? "Email confirmed" : "New email confirmed"}>
        <p>
          {state === "verified"
            ? "Your email is confirmed."
            : "Your sign-in email is changed. We signed you out everywhere, so sign in again with the new one."}
        </p>
        <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">
          Sign in
        </a>
      </Shell>
    );
  }
  if (typeof state === "object") {
    return (
      <Shell title="Confirm your email">
        <p role="alert">{state.error}</p>
        <p className="text-sm text-muted-foreground">
          Confirmation links work once and then expire. If you already confirmed, just sign in. If the link has expired, we can send a new one.
        </p>
        <ResendConfirmation />
        <p className="flex flex-col text-sm">
          <a href="/sign-in" className="inline-flex min-h-11 items-center font-semibold text-primary underline">Sign in</a>
          <a href="/reset-password" className="inline-flex min-h-11 items-center font-semibold text-primary underline">Reset my password</a>
        </p>
      </Shell>
    );
  }
  return (
    <Shell title="Confirm your email">
      <p>Press the button to finish.</p>
      <Button onClick={confirm} disabled={!token || state === "working"}>
        {state === "working" ? "Confirming…" : "Confirm my email"}
      </Button>
      {!token && <p role="alert">This link is missing its code. Open it again from the email.</p>}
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
